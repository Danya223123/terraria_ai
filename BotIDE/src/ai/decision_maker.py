#!/usr/bin/env python3
"""
Decision Making System for Terraria AI Bot
Система принятия решений для ИИ-бота
"""

import random
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


class ActionType(Enum):
    """Типы действий бота"""
    CHAT_RESPONSE = "chat_response"
    HELP_PLAYER = "help_player"
    EXPLORE_AREA = "explore_area"
    BUILD_STRUCTURE = "build_structure"
    GATHER_RESOURCES = "gather_resources"
    FIGHT_ENEMY = "fight_enemy"
    IDLE = "idle"


@dataclass
class BotAction:
    """Действие бота"""
    action_type: ActionType
    priority: int  # 1-10, где 10 - высший приоритет
    description: str
    parameters: Dict[str, Any]
    cooldown: float = 0.0  # Секунд до следующего выполнения


class DecisionMaker:
    """Система принятия решений для бота"""
    
    def __init__(self, config: Config):
        self.config = config
        self.current_activity = ActionType.IDLE
        self.action_history: List[BotAction] = []
        self.cooldowns: Dict[ActionType, float] = {}
        
        # Веса для принятия решений
        self.behavior_weights = {
            'helpfulness': self.config.get('behavior.help_players', True),
            'exploration': self.config.get('behavior.explore_world', True),
            'building': self.config.get('behavior.build_structures', False),
            'combat': self.config.get('behavior.combat_enabled', False)
        }
    
    def decide_next_action(self, context: Dict[str, Any]) -> BotAction:
        """Принятие решения о следующем действии"""
        return BotAction(
            ActionType.IDLE,
            1,
            "Ожидание событий",
            {}
        )