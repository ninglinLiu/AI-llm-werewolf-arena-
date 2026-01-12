from pydantic import BaseModel
from typing import Optional, Dict, Any
from enum import Enum


class Role(str, Enum):
    WOLF = "wolf"
    SEER = "seer"
    WITCH = "witch"
    VILLAGER = "villager"


class ActionType(str, Enum):
    SPEAK = "speak"
    VOTE = "vote"
    KILL = "kill"
    CHECK = "check"
    WITCH_SAVE = "witch_save"
    WITCH_POISON = "witch_poison"
    ABSTAIN = "abstain"


class PlayerAction(BaseModel):
    type: ActionType
    target: Optional[int] = None
    meta: Optional[Dict[str, Any]] = None


class LLMResponse(BaseModel):
    public_message: str = ""
    action: PlayerAction


class PlayerStatus(str, Enum):
    ALIVE = "alive"
    DEAD = "dead"


class PlayerResponse(BaseModel):
    id: int
    seat: int
    role: Optional[Role] = None  # 游戏结束前不暴露
    status: PlayerStatus
    persona: str
    votes_received: int = 0
    last_vote_target: Optional[int] = None

