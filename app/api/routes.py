from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends
from sqlmodel import Session, select
from typing import List, Dict, Any
import json
import asyncio
import logging

from ..db.database import get_session, engine
from ..db.models import Game, Player, GameEvent, GameStatus, GamePhase, Role, PlayerStatus
from ..schemas.game import GameCreate, GameResponse, GameConfig, GameMode, EventType
from ..schemas.player import PlayerResponse
from ..orchestrator.orchestrator import GameOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["games"])

# 存储活跃游戏的编排器
active_orchestrators: Dict[int, GameOrchestrator] = {}
# 存储 WebSocket 连接
active_connections: Dict[int, List[WebSocket]] = {}


@router.post("/games", response_model=GameResponse)
async def create_game(game_create: GameCreate, db: Session = Depends(get_session)):
    """创建新游戏"""
    
    # 创建游戏
    game = Game(
        status=GameStatus.CREATED,
        phase=GamePhase.WAITING,
        round=0,
        config_json=game_create.config.model_dump_json(),
    )
    db.add(game)
    db.commit()
    db.refresh(game)
    
    # 创建玩家（7人经典局）
    if game_create.config.mode == GameMode.CLASSIC7:
        roles = [Role.WOLF, Role.WOLF, Role.SEER, Role.WITCH, Role.VILLAGER, Role.VILLAGER, Role.VILLAGER]
        import random
        if game_create.config.seed:
            random.seed(game_create.config.seed)
        random.shuffle(roles)
        
        personas = GameOrchestrator.PERSONAS.copy()
        random.shuffle(personas)
        
        for seat in range(1, 8):
            player = Player(
                game_id=game.id,
                seat=seat,
                role=roles[seat - 1],
                status=PlayerStatus.ALIVE,
                persona=personas[seat - 1],
                private_memory_json="{}",
            )
            db.add(player)
        
        db.commit()
    
    return GameResponse(
        id=game.id,
        status=game.status,
        phase=game.phase,
        round=game.round,
        config=game_create.config,
        created_at=game.created_at,
        updated_at=game.updated_at,
    )


@router.get("/games/{game_id}", response_model=GameResponse)
async def get_game(game_id: int, db: Session = Depends(get_session)):
    """获取游戏信息"""
    try:
        logger.info(f"Getting game {game_id}")
        game = db.get(Game, game_id)
        if not game:
            logger.warning(f"Game {game_id} not found")
            raise HTTPException(status_code=404, detail="Game not found")
        
        config = json.loads(game.config_json)
        response = GameResponse(
            id=game.id,
            status=game.status,
            phase=game.phase,
            round=game.round,
            config=GameConfig(**config),
            winner=game.winner,
            created_at=game.created_at,
            updated_at=game.updated_at,
        )
        logger.info(f"Game {game_id} retrieved successfully")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting game {game_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/games/{game_id}/players", response_model=List[PlayerResponse])
async def get_players(game_id: int, db: Session = Depends(get_session)):
    """获取玩家列表"""
    try:
        logger.info(f"Getting players for game {game_id}")
        game = db.get(Game, game_id)
        if not game:
            logger.warning(f"Game {game_id} not found")
            raise HTTPException(status_code=404, detail="Game not found")
        
        players = db.exec(select(Player).where(Player.game_id == game_id)).all()
        logger.info(f"Found {len(players)} players for game {game_id}")
        
        # 游戏结束前不暴露角色
        result = []
        for p in players:
            role = p.role if game.status == GameStatus.ENDED else None
            result.append(PlayerResponse(
                id=p.id,
                seat=p.seat,
                role=role,
                status=p.status,
                persona=p.persona,
                votes_received=p.votes_received or 0,
                last_vote_target=p.last_vote_target,
            ))
        
        logger.info(f"Returning {len(result)} players for game {game_id}")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting players for game {game_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


async def broadcast_event(game_id: int, event: Dict[str, Any]):
    """向所有连接的 WebSocket 广播事件"""
    if game_id in active_connections:
        message = json.dumps(event)
        disconnected = []
        for ws in active_connections[game_id]:
            try:
                await ws.send_text(message)
            except:
                disconnected.append(ws)
        
        # 移除断开的连接
        for ws in disconnected:
            active_connections[game_id].remove(ws)


@router.post("/games/{game_id}/start")
async def start_game(game_id: int, db: Session = Depends(get_session)):
    """开始游戏"""
    try:
        game = db.get(Game, game_id)
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        
        if game.status == GameStatus.RUNNING:
            raise HTTPException(status_code=400, detail="Game already running")
        
        if game.status == GameStatus.ENDED:
            raise HTTPException(status_code=400, detail="Game already ended")
        
        # 获取玩家
        players = db.exec(select(Player).where(Player.game_id == game_id)).all()
        if len(players) == 0:
            raise HTTPException(status_code=400, detail="No players in game")
        
        # 创建事件回调函数
        async def event_callback(event: Dict[str, Any]):
            await broadcast_event(game_id, event)
            # 同时保存到数据库（使用新的 session，添加重试机制避免数据库锁定）
            max_retries = 3
            retry_delay = 0.1
            
            for attempt in range(max_retries):
                db_session = Session(engine)
                try:
                    event_db = GameEvent(
                        game_id=game_id,
                        event_type=event.get("type", "unknown"),
                        data_json=json.dumps(event.get("data", {})),
                    )
                    db_session.add(event_db)
                    db_session.commit()
                    break  # 成功，退出重试循环
                except Exception as e:
                    db_session.rollback()
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay * (attempt + 1))
                        logger.warning(f"Failed to save event (attempt {attempt + 1}/{max_retries}), retrying: {e}")
                    else:
                        logger.error(f"Failed to save event to database after {max_retries} attempts: {e}")
                finally:
                    db_session.close()
        
        # 创建编排器
        try:
            orchestrator = GameOrchestrator(
                game=game,
                players=list(players),
                event_callback=event_callback,
            )
        except Exception as e:
            logger.error(f"Failed to create orchestrator: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to create orchestrator: {str(e)}")
        
        active_orchestrators[game_id] = orchestrator
        
        # 更新游戏状态
        try:
            game.status = GameStatus.RUNNING
            db.add(game)
            db.commit()
        except Exception as e:
            logger.error(f"Failed to update game status: {e}", exc_info=True)
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to update game status: {str(e)}")
        
        # 启动游戏（在后台运行）
        try:
            asyncio.create_task(orchestrator.run_game())
        except Exception as e:
            logger.error(f"Failed to start game task: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to start game task: {str(e)}")
        
        return {"message": "Game started"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in start_game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/games/{game_id}/pause")
async def pause_game(game_id: int):
    """暂停游戏"""
    if game_id not in active_orchestrators:
        raise HTTPException(status_code=404, detail="Game not running")
    
    active_orchestrators[game_id].pause()
    return {"message": "Game paused"}


@router.post("/games/{game_id}/resume")
async def resume_game(game_id: int):
    """继续游戏"""
    if game_id not in active_orchestrators:
        raise HTTPException(status_code=404, detail="Game not running")
    
    active_orchestrators[game_id].resume()
    return {"message": "Game resumed"}


@router.post("/games/{game_id}/step")
async def step_game(game_id: int):
    """单步执行（暂不支持，返回提示）"""
    return {"message": "Step mode not implemented yet"}


@router.get("/games/{game_id}/replay")
async def get_replay(game_id: int, db: Session = Depends(get_session)):
    """获取回放数据"""
    game = db.get(Game, game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    
    events = db.exec(
        select(GameEvent)
        .where(GameEvent.game_id == game_id)
        .order_by(GameEvent.timestamp)
    ).all()
    
    replay = []
    for event in events:
        replay.append({
            "type": event.event_type,
            "timestamp": event.timestamp.isoformat(),
            "data": json.loads(event.data_json),
        })
    
    return {"events": replay}


@router.websocket("/ws/games/{game_id}")
async def websocket_endpoint(websocket: WebSocket, game_id: int):
    """WebSocket 连接，接收游戏事件"""
    logger.info(f"WebSocket connection attempt for game {game_id}")
    try:
        # 先记录连接尝试
        logger.info(f"Accepting WebSocket connection for game {game_id}...")
        await websocket.accept()
        logger.info(f"✅ WebSocket connected successfully for game {game_id}")
        
        if game_id not in active_connections:
            active_connections[game_id] = []
        active_connections[game_id].append(websocket)
        
        try:
            while True:
                # 接收客户端消息（可选，使用超时避免阻塞）
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                    # 可以处理客户端控制消息
                except asyncio.TimeoutError:
                    # 超时是正常的，继续循环等待
                    continue
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected for game {game_id}")
        except Exception as e:
            logger.error(f"WebSocket error for game {game_id}: {e}", exc_info=True)
        finally:
            if game_id in active_connections:
                if websocket in active_connections[game_id]:
                    active_connections[game_id].remove(websocket)
                if not active_connections[game_id]:
                    del active_connections[game_id]
    except Exception as e:
        logger.error(f"Failed to accept WebSocket connection for game {game_id}: {e}", exc_info=True)
        try:
            await websocket.close(code=1011, reason="Internal server error")
        except:
            pass
