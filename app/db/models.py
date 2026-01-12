from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum as PyEnum
import json


class GameStatus(str, PyEnum):
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    ENDED = "ended"


class GamePhase(str, PyEnum):
    WAITING = "waiting"
    NIGHT = "night"
    DAY = "day"
    ENDED = "ended"


class Role(str, PyEnum):
    WOLF = "wolf"
    SEER = "seer"
    WITCH = "witch"
    VILLAGER = "villager"


class PlayerStatus(str, PyEnum):
    ALIVE = "alive"
    DEAD = "dead"


class Game(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    status: GameStatus = Field(default=GameStatus.CREATED)
    phase: GamePhase = Field(default=GamePhase.WAITING)
    round: int = Field(default=0)
    config_json: str = Field(default="{}")
    winner: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    players: List["Player"] = Relationship(back_populates="game")
    events: List["GameEvent"] = Relationship(back_populates="game")


class Player(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    game_id: int = Field(foreign_key="game.id")
    seat: int = Field(index=True)
    role: Optional[Role] = None
    status: PlayerStatus = Field(default=PlayerStatus.ALIVE)
    persona: str
    private_memory_json: str = Field(default="{}")
    votes_received: int = Field(default=0)
    last_vote_target: Optional[int] = None
    game: Optional[Game] = Relationship(back_populates="players")


class GameEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    game_id: int = Field(foreign_key="game.id")
    event_type: str
    timestamp: datetime = Field(default_factory=datetime.now)
    data_json: str = Field(default="{}")
    game: Optional[Game] = Relationship(back_populates="events")
