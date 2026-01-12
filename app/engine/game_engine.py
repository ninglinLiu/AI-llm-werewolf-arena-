import random
import json
import logging
from typing import List, Dict, Optional, Set, Tuple
from datetime import datetime
from enum import Enum

from ..db.models import Game, Player, GameEvent, GameStatus, GamePhase, Role, PlayerStatus
from ..schemas.game import EventType
from ..schemas.player import ActionType, PlayerAction

logger = logging.getLogger(__name__)


class GameEngine:
    """游戏引擎：管理游戏状态、规则判定、胜负判定"""
    
    def __init__(self, game: Game, players: List[Player]):
        self.game = game
        self.players = sorted(players, key=lambda p: p.seat)
        self.votes: Dict[int, int] = {}  # seat -> target_seat
        self.night_actions: Dict[str, Dict] = {}  # 夜晚行动记录
        
    def get_alive_players(self) -> List[Player]:
        return [p for p in self.players if p.status == PlayerStatus.ALIVE]
    
    def get_wolves(self) -> List[Player]:
        return [p for p in self.players if p.role == Role.WOLF and p.status == PlayerStatus.ALIVE]
    
    def get_seer(self) -> Optional[Player]:
        for p in self.players:
            if p.role == Role.SEER and p.status == PlayerStatus.ALIVE:
                return p
        return None
    
    def get_witch(self) -> Optional[Player]:
        for p in self.players:
            if p.role == Role.WITCH and p.status == PlayerStatus.ALIVE:
                return p
        return None
    
    def check_game_over(self) -> Optional[str]:
        """检查游戏是否结束，返回获胜方或 None"""
        alive = self.get_alive_players()
        wolves = self.get_wolves()
        good_guys = [p for p in alive if p.role != Role.WOLF]
        
        if len(wolves) == 0:
            return "good"
        if len(wolves) >= len(good_guys):
            return "evil"
        return None
    
    def validate_action(self, player: Player, action: PlayerAction, phase: GamePhase) -> bool:
        """验证行动是否合法"""
        if action.type == ActionType.ABSTAIN:
            return True
        
        if phase == GamePhase.DAY:
            if action.type not in [ActionType.SPEAK, ActionType.VOTE]:
                return False
            if action.type == ActionType.VOTE and action.target:
                target = self.get_player_by_seat(action.target)
                if not target or target.status != PlayerStatus.ALIVE or target.seat == player.seat:
                    return False
        
        elif phase == GamePhase.NIGHT:
            if player.role == Role.WOLF:
                if action.type not in [ActionType.KILL, ActionType.ABSTAIN]:
                    return False
                if action.type == ActionType.KILL and action.target:
                    target = self.get_player_by_seat(action.target)
                    if not target or target.status != PlayerStatus.ALIVE:
                        return False
            
            elif player.role == Role.SEER:
                if action.type not in [ActionType.CHECK, ActionType.ABSTAIN]:
                    return False
                if action.type == ActionType.CHECK and action.target:
                    target = self.get_player_by_seat(action.target)
                    if not target or target.status != PlayerStatus.ALIVE or target.seat == player.seat:
                        return False
            
            elif player.role == Role.WITCH:
                if action.type not in [ActionType.WITCH_SAVE, ActionType.WITCH_POISON, ActionType.ABSTAIN]:
                    return False
        
        return True
    
    def get_player_by_seat(self, seat: int) -> Optional[Player]:
        for p in self.players:
            if p.seat == seat:
                return p
        return None
    
    def process_vote(self, voter_seat: int, target_seat: Optional[int]):
        """记录投票"""
        if target_seat:
            self.votes[voter_seat] = target_seat
        else:
            self.votes[voter_seat] = -1  # 弃权
    
    def get_vote_result(self) -> Tuple[Optional[int], Dict[int, int]]:
        """计算投票结果，返回被投票最多的玩家 seat 和投票统计"""
        vote_counts: Dict[int, int] = {}
        for target in self.votes.values():
            if target > 0:
                vote_counts[target] = vote_counts.get(target, 0) + 1
        
        if not vote_counts:
            return None, {}
        
        max_votes = max(vote_counts.values())
        candidates = [seat for seat, count in vote_counts.items() if count == max_votes]
        
        if len(candidates) > 1:
            # 平票，MVP 简化：无人出局
            return None, vote_counts
        
        return candidates[0], vote_counts
    
    def kill_player(self, seat: int):
        """杀死玩家"""
        player = self.get_player_by_seat(seat)
        if player:
            player.status = PlayerStatus.DEAD
            logger.info(f"Player {seat} ({player.role}) is dead")
    
    def get_player_private_memory(self, player: Player) -> Dict:
        """获取玩家私密记忆"""
        try:
            return json.loads(player.private_memory_json)
        except:
            return {}
    
    def update_player_private_memory(self, player: Player, memory: Dict):
        """更新玩家私密记忆"""
        player.private_memory_json = json.dumps(memory, ensure_ascii=False)
    
    def reset_votes(self):
        """重置投票"""
        self.votes = {}
        for p in self.players:
            p.last_vote_target = None
            p.votes_received = 0
