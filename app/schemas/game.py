from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class GameMode(str, Enum):
    CLASSIC7 = "classic7"
    CUSTOM = "custom"


class GamePhase(str, Enum):
    WAITING = "waiting"
    NIGHT = "night"
    DAY = "day"
    ENDED = "ended"


class GameStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    ENDED = "ended"


class GameConfig(BaseModel):
    mode: GameMode
    seed: Optional[int] = None
    speed: float = 1.0  # 事件间隔倍数


class GameCreate(BaseModel):
    config: GameConfig


class GameResponse(BaseModel):
    id: int
    status: GameStatus
    phase: GamePhase
    round: int
    config: GameConfig
    winner: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class EventType(str, Enum):
    PHASE_CHANGE = "phase_change"
    PUBLIC_MESSAGE = "public_message"
    VOTE_CAST = "vote_cast"
    VOTE_RESULT = "vote_result"
    DEATH = "death"
    REVEAL = "reveal"
    GAME_END = "game_end"
    ERROR = "error"


class GameEvent(BaseModel):
    type: EventType
    timestamp: datetime
    data: Dict[str, Any]

