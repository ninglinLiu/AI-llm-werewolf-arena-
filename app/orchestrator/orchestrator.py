import asyncio
import json
import logging
import random
from collections import Counter
from typing import List, Dict, Optional, Callable, Any
from datetime import datetime

from ..db.models import Game, Player, GameEvent, GameStatus, GamePhase, Role, PlayerStatus
from ..db.database import get_session
from ..engine.game_engine import GameEngine
from ..llm.client import get_llm_client
from ..schemas.game import EventType
from ..schemas.player import ActionType, PlayerAction, LLMResponse

logger = logging.getLogger(__name__)


class GameOrchestrator:
    """游戏编排器：控制游戏流程，调用 LLM，推送事件"""
    
    PERSONAS = [
        "理性分析型：逻辑清晰，善于推理",
        "嘴硬型：坚持己见，不容易被说服",
        "阴谋家：善于引导舆论，隐藏真实意图",
        "社恐型：发言简短，容易紧张",
        "喷子型：言辞激烈，喜欢攻击他人",
        "老干部型：稳重谨慎，发言有条理",
        "活跃型：积极发言，带动气氛",
    ]
    
    def __init__(self, game: Game, players: List[Player], event_callback: Optional[Callable] = None):
        self.game = game
        self.players = sorted(players, key=lambda p: p.seat)
        self.engine = GameEngine(game, players)
        self.llm_client = get_llm_client()
        self.event_callback = event_callback
        self.running = False
        self.paused = False
        self.speed = 1.0
    
    async def emit_event(self, event_type: EventType, data: Dict[str, Any]):
        """发送事件"""
        event = {
            "type": event_type.value,
            "timestamp": datetime.now().isoformat(),
            "data": data,
        }
        if self.event_callback:
            await self.event_callback(event)
        logger.info(f"Event: {event_type.value} - {data}")
    
    def build_system_prompt(self, player: Player, phase: GamePhase) -> str:
        """构建系统提示词"""
        role_desc = {
            Role.WOLF: "你是狼人。你的目标是消灭所有好人。你知道其他狼人的身份。",
            Role.SEER: "你是预言家。每晚可以查验一名玩家的身份（狼人或非狼人）。",
            Role.WITCH: "你拥有解药和毒药各一瓶。解药可以救活被狼人杀死的玩家，毒药可以毒死一名玩家。每种药只能用一次。",
            Role.VILLAGER: "你是村民。你没有特殊能力，需要通过发言和投票找出狼人。",
        }
        
        persona = player.persona
        role = player.role
        role_text = role_desc.get(role, "")
        
        prompt = f"""你是一个狼人杀游戏中的玩家。

你的身份：{role_text}
你的性格：{persona}

游戏规则：
- 狼人阵营：消灭所有好人
- 好人阵营：找出并投票处决所有狼人
- 白天：所有玩家发言，然后投票处决一人
- 夜晚：不同角色有不同的行动

当前阶段：{phase.value}
当前回合：第 {self.game.round} 轮

你必须根据当前情况做出合理的决策。"""
        
        # 添加私密信息
        memory = self.engine.get_player_private_memory(player)
        if memory:
            prompt += f"\n\n你的私密记忆：{json.dumps(memory, ensure_ascii=False)}"
        
        return prompt
    
    def build_user_prompt(self, player: Player, phase: GamePhase, context: str) -> str:
        """构建用户提示词"""
        alive_players = self.engine.get_alive_players()
        alive_seats = [p.seat for p in alive_players]
        
        prompt = f"""当前游戏状态：
- 存活玩家：{alive_seats}
- 阶段：{phase.value}
- 回合：第 {self.game.round} 轮

{context}

请做出你的行动。"""
        
        if phase == GamePhase.DAY:
            prompt += "\n你可以：1) 公开发言（public_message） 2) 投票（action.type='vote', action.target=目标玩家编号）"
        elif phase == GamePhase.NIGHT:
            if player.role == Role.WOLF:
                prompt += "\n你可以：选择击杀目标（action.type='kill', action.target=目标玩家编号）"
            elif player.role == Role.SEER:
                prompt += "\n你可以：查验一名玩家（action.type='check', action.target=目标玩家编号）"
            elif player.role == Role.WITCH:
                prompt += "\n你可以：使用解药（action.type='witch_save'）或毒药（action.type='witch_poison', action.target=目标玩家编号）"
        
        return prompt
    
    async def get_player_action(self, player: Player, phase: GamePhase, context: str) -> LLMResponse:
        """获取玩家行动"""
        system_prompt = self.build_system_prompt(player, phase)
        user_prompt = self.build_user_prompt(player, phase, context)
        
        response = await self.llm_client.get_player_action(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=500,
        )
        
        # 验证行动合法性
        if not self.engine.validate_action(player, response.action, phase):
            logger.warning(f"Invalid action from player {player.seat}, forcing abstain")
            response.action = PlayerAction(type=ActionType.ABSTAIN)
        
        return response
    
    async def run_night_phase(self):
        """执行夜晚阶段"""
        self.game.phase = GamePhase.NIGHT
        self.game.round += 1
        
        await self.emit_event(EventType.PHASE_CHANGE, {
            "phase": "night",
            "round": self.game.round,
        })
        
        await asyncio.sleep(1.0 / self.speed)
        
        # 1. 狼人共识击杀
        wolves = self.engine.get_wolves()
        if wolves:
            kill_targets = []
            for wolf in wolves:
                context = "夜晚阶段：狼人需要选择击杀目标。"
                response = await self.get_player_action(wolf, GamePhase.NIGHT, context)
                if response.action.type == ActionType.KILL and response.action.target:
                    kill_targets.append(response.action.target)
                await asyncio.sleep(0.5 / self.speed)
            
            # 简单规则：如果一致则执行，不一致则选择出现次数最多的
            if kill_targets:
                counter = Counter(kill_targets)
                kill_target = counter.most_common(1)[0][0]
            else:
                # 随机选择
                alive = self.engine.get_alive_players()
                good_guys = [p for p in alive if p.role != Role.WOLF]
                if good_guys:
                    kill_target = random.choice(good_guys).seat
                else:
                    kill_target = None
            
            if kill_target:
                self.engine.night_actions["kill"] = {"target": kill_target}
        
        await asyncio.sleep(1.0 / self.speed)
        
        # 2. 预言家查验
        seer = self.engine.get_seer()
        if seer:
            context = "夜晚阶段：预言家可以查验一名玩家的身份。"
            response = await self.get_player_action(seer, GamePhase.NIGHT, context)
            if response.action.type == ActionType.CHECK and response.action.target:
                target = self.engine.get_player_by_seat(response.action.target)
                if target:
                    is_wolf = target.role == Role.WOLF
                    memory = self.engine.get_player_private_memory(seer)
                    memory["checks"] = memory.get("checks", [])
                    memory["checks"].append({
                        "round": self.game.round,
                        "target": response.action.target,
                        "result": "狼人" if is_wolf else "非狼人",
                    })
                    self.engine.update_player_private_memory(seer, memory)
            await asyncio.sleep(0.5 / self.speed)
        
        # 3. 女巫行动
        witch = self.engine.get_witch()
        if witch:
            memory = self.engine.get_player_private_memory(witch)
            saved_used = memory.get("saved_used", False)
            poisoned_used = memory.get("poisoned_used", False)
            
            kill_target = self.engine.night_actions.get("kill", {}).get("target")
            context = f"夜晚阶段：女巫可以救人或毒人。"
            if kill_target:
                context += f" 狼人选择了击杀玩家 {kill_target}。"
            
            response = await self.get_player_action(witch, GamePhase.NIGHT, context)
            
            if response.action.type == ActionType.WITCH_SAVE and not saved_used and kill_target:
                memory["saved_used"] = True
                memory["saved_target"] = kill_target
                self.engine.update_player_private_memory(witch, memory)
                self.engine.night_actions["saved"] = {"target": kill_target}
            
            if response.action.type == ActionType.WITCH_POISON and not poisoned_used and response.action.target:
                memory["poisoned_used"] = True
                memory["poisoned_target"] = response.action.target
                self.engine.update_player_private_memory(witch, memory)
                self.engine.night_actions["poison"] = {"target": response.action.target}
            
            await asyncio.sleep(0.5 / self.speed)
        
        # 4. 处理夜晚结果
        kill_target = self.engine.night_actions.get("kill", {}).get("target")
        saved = self.engine.night_actions.get("saved", {}).get("target")
        poison_target = self.engine.night_actions.get("poison", {}).get("target")
        
        deaths = []
        if kill_target and saved != kill_target:
            self.engine.kill_player(kill_target)
            deaths.append(kill_target)
            await self.emit_event(EventType.DEATH, {
                "player": kill_target,
                "cause": "killed_by_wolves",
            })
        
        if poison_target:
            self.engine.kill_player(poison_target)
            deaths.append(poison_target)
            await self.emit_event(EventType.DEATH, {
                "player": poison_target,
                "cause": "poisoned",
            })
        
        if saved == kill_target:
            await self.emit_event(EventType.PUBLIC_MESSAGE, {
                "player": 0,
                "message": f"玩家 {kill_target} 被救活了！",
            })
    
    async def run_day_phase(self):
        """执行白天阶段"""
        self.game.phase = GamePhase.DAY
        
        await self.emit_event(EventType.PHASE_CHANGE, {
            "phase": "day",
            "round": self.game.round,
        })
        
        await asyncio.sleep(1.0 / self.speed)
        
        # 1. 发言阶段
        alive_players = self.engine.get_alive_players()
        for player in alive_players:
            context = f"白天阶段：轮到你发言。当前存活玩家：{[p.seat for p in alive_players]}"
            response = await self.get_player_action(player, GamePhase.DAY, context)
            
            if response.public_message:
                await self.emit_event(EventType.PUBLIC_MESSAGE, {
                    "player": player.seat,
                    "message": response.public_message,
                })
            
            await asyncio.sleep(1.0 / self.speed)
        
        await asyncio.sleep(1.0 / self.speed)
        
        # 2. 投票阶段
        self.engine.reset_votes()
        alive_players = self.engine.get_alive_players()
        
        for player in alive_players:
            context = "投票阶段：请选择你要投票处决的玩家（或弃权）。"
            response = await self.get_player_action(player, GamePhase.DAY, context)
            
            if response.action.type == ActionType.VOTE:
                target = response.action.target
                self.engine.process_vote(player.seat, target)
                player.last_vote_target = target
                
                await self.emit_event(EventType.VOTE_CAST, {
                    "voter": player.seat,
                    "target": target,
                })
            
            await asyncio.sleep(0.5 / self.speed)
        
        # 3. 计算投票结果
        target_seat, vote_counts = self.engine.get_vote_result()
        
        await self.emit_event(EventType.VOTE_RESULT, {
            "target": target_seat,
            "votes": vote_counts,
        })
        
        if target_seat:
            self.engine.kill_player(target_seat)
            await self.emit_event(EventType.DEATH, {
                "player": target_seat,
                "cause": "voted_out",
            })
        else:
            await self.emit_event(EventType.PUBLIC_MESSAGE, {
                "player": 0,
                "message": "投票平票，无人出局。",
            })
        
        await asyncio.sleep(1.0 / self.speed)
    
    async def run_game(self):
        """运行游戏主循环"""
        self.running = True
        self.paused = False
        
        try:
            while self.running:
                if self.paused:
                    await asyncio.sleep(0.5)
                    continue
                
                # 检查游戏结束
                winner = self.engine.check_game_over()
                if winner:
                    self.game.status = GameStatus.ENDED
                    self.game.phase = GamePhase.ENDED
                    self.game.winner = winner
                    
                    # 揭示所有身份
                    reveals = []
                    for player in self.players:
                        reveals.append({
                            "seat": player.seat,
                            "role": player.role.value if player.role else None,
                        })
                    
                    await self.emit_event(EventType.REVEAL, {
                        "reveals": reveals,
                    })
                    
                    await self.emit_event(EventType.GAME_END, {
                        "winner": winner,
                        "message": "好人获胜" if winner == "good" else "狼人获胜",
                    })
                    
                    self.running = False
                    break
                
                # 执行夜晚
                await self.run_night_phase()
                
                # 检查游戏结束
                winner = self.engine.check_game_over()
                if winner:
                    continue
                
                # 执行白天
                await self.run_day_phase()
        
        except Exception as e:
            logger.error(f"Game error: {e}", exc_info=True)
            await self.emit_event(EventType.ERROR, {
                "error": str(e),
            })
            self.running = False
    
    def pause(self):
        """暂停游戏"""
        self.paused = True
    
    def resume(self):
        """继续游戏"""
        self.paused = False
    
    def stop(self):
        """停止游戏"""
        self.running = False
