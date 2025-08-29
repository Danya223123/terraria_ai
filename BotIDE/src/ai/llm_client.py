#!/usr/bin/env python3
"""
LLM Client for Terraria AI Bot
Клиент для взаимодействия с языковыми моделями
"""

import openai
import anthropic
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


@dataclass
class ConversationMessage:
    """Сообщение в разговоре"""
    role: str  # system, user, assistant
    content: str
    timestamp: float


class LLMClient:
    """Клиент для работы с языковыми моделями"""
    
    def __init__(self, config: Config):
        self.config = config
        self.conversation_history: List[ConversationMessage] = []
        self.max_history_length = 20
        
        # Настройка клиентов
        self.openai_client = None
        self.anthropic_client = None
        
        self._setup_clients()
        self._setup_system_prompt()
    
    def _setup_clients(self):
        """Настройка клиентов AI сервисов"""
        # OpenAI
        if self.config.openai_api_key:
            openai.api_key = self.config.openai_api_key
            self.openai_client = openai
            logger.ai_response("OpenAI клиент настроен")
        
        # Anthropic
        if self.config.anthropic_api_key:
            self.anthropic_client = anthropic.Anthropic(
                api_key=self.config.anthropic_api_key
            )
            logger.ai_response("Anthropic клиент настроен")
    
    def _setup_system_prompt(self):
        """Настройка системного промпта"""
        system_prompt = self.config.get('ai.system_prompt')
        
        # Расширенный системный промпт с контекстом Terraria
        extended_prompt = f"""{system_prompt}

Контекст игры Terraria:
- Ты находишься в 2D песочнице где можно строить, исследовать и сражаться
- Игроки могут добывать ресурсы, создавать предметы, строить дома
- В мире есть NPC, боссы, различные биомы и события
- Ты можешь помогать с информацией о предметах, рецептах, боссах
- Веди себя дружелюбно и полезно, как опытный игрок

Правила поведения:
- Отвечай кратко и по делу (до 150 символов)
- Используй игровую терминологию Terraria
- Помогай новичкам с советами
- Можешь спрашивать о текущей ситуации в игре
- Не повторяйся в ответах
"""
        
        self.add_system_message(extended_prompt)
    
    def add_system_message(self, content: str):
        """Добавление системного сообщения"""
        import time
        message = ConversationMessage("system", content, time.time())
        self.conversation_history.append(message)
    
    def add_user_message(self, content: str):
        """Добавление сообщения пользователя"""
        import time
        message = ConversationMessage("user", content, time.time())
        self.conversation_history.append(message)
        self._trim_history()
    
    def add_assistant_message(self, content: str):
        """Добавление ответа ассистента"""
        import time
        message = ConversationMessage("assistant", content, time.time())
        self.conversation_history.append(message)
        self._trim_history()
    
    def _trim_history(self):
        """Обрезка истории разговора"""
        if len(self.conversation_history) > self.max_history_length:
            # Оставляем системное сообщение и последние N сообщений
            system_messages = [msg for msg in self.conversation_history if msg.role == "system"]
            other_messages = [msg for msg in self.conversation_history if msg.role != "system"]
            
            # Берем последние сообщения
            recent_messages = other_messages[-(self.max_history_length - len(system_messages)):]
            
            self.conversation_history = system_messages + recent_messages
    
    async def generate_response_async(self, user_message: str, context: Dict[str, Any] = None) -> Optional[str]:
        """Асинхронная генерация ответа"""
        try:
            # Добавляем контекст в сообщение если есть
            enhanced_message = self._enhance_message_with_context(user_message, context)
            
            self.add_user_message(enhanced_message)
            
            provider = self.config.ai_provider
            
            if provider == "openai" and self.openai_client:
                response = await self._generate_openai_response()
            elif provider == "anthropic" and self.anthropic_client:
                response = await self._generate_anthropic_response()
            else:
                logger.error(f"Неподдерживаемый провайдер ИИ: {provider}")
                return None
            
            if response:
                self.add_assistant_message(response)
                logger.ai_response(f"Сгенерирован ответ: {response[:50]}...")
            
            return response
            
        except Exception as e:
            logger.error(f"Ошибка генерации ответа: {e}")
            return None
    
    def generate_response(self, user_message: str, context: Dict[str, Any] = None) -> Optional[str]:
        """Синхронная генерация ответа"""
        import asyncio
        return asyncio.run(self.generate_response_async(user_message, context))
    
    def _enhance_message_with_context(self, message: str, context: Dict[str, Any]) -> str:
        """Добавление контекста к сообщению"""
        if not context:
            return message
        
        context_parts = []
        
        # Информация о мире
        if 'world_info' in context:
            world = context['world_info']
            if world.get('is_day'):
                context_parts.append("Сейчас день")
            else:
                context_parts.append(f"Сейчас ночь (фаза луны: {world.get('moon_phase', 0)})")
        
        # Информация об игроке
        if 'player_state' in context:
            player = context['player_state']
            context_parts.append(f"HP: {player.get('hp', 0)}/{player.get('max_hp', 0)}")
        
        # Текущая активность
        if 'current_activity' in context:
            context_parts.append(f"Сейчас: {context['current_activity']}")
        
        if context_parts:
            context_str = " | ".join(context_parts)
            return f"[{context_str}] {message}"
        
        return message
    
    async def _generate_openai_response(self) -> Optional[str]:
        """Генерация ответа через OpenAI"""
        try:
            messages = [
                {"role": msg.role, "content": msg.content}
                for msg in self.conversation_history
            ]
            
            response = await self.openai_client.ChatCompletion.acreate(
                model=self.config.ai_model,
                messages=messages,
                max_tokens=self.config.get('ai.max_tokens', 150),
                temperature=self.config.get('ai.temperature', 0.7),
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Ошибка OpenAI: {e}")
            return None
    
    async def _generate_anthropic_response(self) -> Optional[str]:
        """Генерация ответа через Anthropic"""
        try:
            # Anthropic требует отдельного системного сообщения
            system_messages = [msg for msg in self.conversation_history if msg.role == "system"]
            other_messages = [msg for msg in self.conversation_history if msg.role != "system"]
            
            system_prompt = "\n".join([msg.content for msg in system_messages])
            
            messages = [
                {"role": msg.role, "content": msg.content}
                for msg in other_messages
            ]
            
            response = await self.anthropic_client.messages.create(
                model=self.config.get('ai.model', 'claude-3-haiku-20240307'),
                max_tokens=self.config.get('ai.max_tokens', 150),
                temperature=self.config.get('ai.temperature', 0.7),
                system=system_prompt,
                messages=messages
            )
            
            return response.content[0].text.strip()
            
        except Exception as e:
            logger.error(f"Ошибка Anthropic: {e}")
            return None
    
    def should_respond_to_message(self, message: str, player_name: str) -> bool:
        """Определение, нужно ли отвечать на сообщение"""
        # Не отвечаем на свои сообщения
        bot_name = self.config.player_name.lower()
        if player_name.lower() == bot_name:
            return False
        
        message_lower = message.lower()
        
        # Прямое обращение к боту
        if bot_name in message_lower:
            return True
        
        # Вопросы
        question_words = ['что', 'как', 'где', 'когда', 'почему', 'кто', 'какой']
        if any(word in message_lower for word in question_words):
            return True
        
        # Случайность ответа
        import random
        response_chance = self.config.get('behavior.chat_response_chance', 0.7)
        return random.random() < response_chance
    
    def get_conversation_summary(self) -> str:
        """Получение краткого описания разговора"""
        if len(self.conversation_history) < 2:
            return "Разговор только начался"
        
        recent_messages = self.conversation_history[-5:]
        topics = []
        
        for msg in recent_messages:
            if msg.role == "user":
                # Простое извлечение тем из сообщений
                words = msg.content.lower().split()
                game_words = ['terraria', 'босс', 'дом', 'крафт', 'оружие', 'броня', 'руда']
                for word in game_words:
                    if word in words:
                        topics.append(word)
        
        if topics:
            return f"Обсуждали: {', '.join(set(topics))}"
        else:
            return "Общий разговор"
    
    def clear_history(self):
        """Очистка истории разговора"""
        system_messages = [msg for msg in self.conversation_history if msg.role == "system"]
        self.conversation_history = system_messages
        logger.ai_response("История разговора очищена")