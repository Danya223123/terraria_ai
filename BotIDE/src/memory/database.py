#!/usr/bin/env python3
"""
Database Manager for Terraria AI Bot Memory
Менеджер базы данных для памяти бота
"""

import sqlite3
import aiosqlite
import json
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PlayerMemory:
    """Память о игроке"""
    player_name: str
    first_seen: str
    last_seen: str
    interactions_count: int = 0
    friendship_level: int = 0  # 0-100
    preferred_topics: str = ""  # JSON строка
    notes: str = ""
    is_helpful: bool = True
    speaks_language: str = "unknown"


@dataclass
class ConversationMemory:
    """Память о разговоре"""
    id: int
    player_name: str
    message: str
    response: str
    timestamp: str
    context: str = ""  # JSON строка с контекстом
    sentiment: str = "neutral"  # positive, neutral, negative


@dataclass
class GameEvent:
    """Игровое событие"""
    id: int
    event_type: str  # boss_fight, player_death, achievement, etc.
    description: str
    timestamp: str
    players_involved: str = ""  # JSON список игроков
    location: str = ""
    outcome: str = ""


class BotMemoryDatabase:
    """База данных памяти бота"""
    
    def __init__(self, db_path: str = "data/bot_memory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        
        # Создаем таблицы синхронно при инициализации
        self._create_tables_sync()
        
        logger.memory(f"База данных памяти инициализирована: {db_path}")
    
    def _create_tables_sync(self):
        """Создание таблиц (синхронно)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Таблица игроков
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS players (
                        player_name TEXT PRIMARY KEY,
                        first_seen TEXT NOT NULL,
                        last_seen TEXT NOT NULL,
                        interactions_count INTEGER DEFAULT 0,
                        friendship_level INTEGER DEFAULT 0,
                        preferred_topics TEXT DEFAULT '',
                        notes TEXT DEFAULT '',
                        is_helpful BOOLEAN DEFAULT 1,
                        speaks_language TEXT DEFAULT 'unknown'
                    )
                """)
                
                # Таблица разговоров
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        player_name TEXT NOT NULL,
                        message TEXT NOT NULL,
                        response TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        context TEXT DEFAULT '',
                        sentiment TEXT DEFAULT 'neutral',
                        FOREIGN KEY (player_name) REFERENCES players (player_name)
                    )
                """)
                
                # Таблица игровых событий
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS game_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_type TEXT NOT NULL,
                        description TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        players_involved TEXT DEFAULT '',
                        location TEXT DEFAULT '',
                        outcome TEXT DEFAULT ''
                    )
                """)
                
                # Таблица настроек и статистики
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS bot_stats (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        updated TEXT NOT NULL
                    )
                """)
                
                # Создаем индексы
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_player ON conversations(player_name)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_timestamp ON conversations(timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_type ON game_events(event_type)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_events_timestamp ON game_events(timestamp)")
                
                conn.commit()
                logger.memory("Таблицы базы данных созданы")
                
        except Exception as e:
            logger.error(f"Ошибка создания таблиц: {e}")
    
    async def add_or_update_player(self, player_name: str, **kwargs) -> bool:
        """Добавление или обновление информации об игроке"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                # Проверяем, существует ли игрок
                cursor = await conn.execute(
                    "SELECT player_name FROM players WHERE player_name = ?",
                    (player_name,)
                )
                exists = await cursor.fetchone()
                
                now = datetime.now().isoformat()
                
                if exists:
                    # Обновляем существующего игрока
                    update_fields = []
                    values = []
                    
                    for field, value in kwargs.items():
                        if field in ['interactions_count', 'friendship_level', 'preferred_topics', 
                                   'notes', 'is_helpful', 'speaks_language']:
                            update_fields.append(f"{field} = ?")
                            values.append(value)
                    
                    if update_fields:
                        update_fields.append("last_seen = ?")
                        values.append(now)
                        values.append(player_name)
                        
                        query = f"UPDATE players SET {', '.join(update_fields)} WHERE player_name = ?"
                        await conn.execute(query, values)
                else:
                    # Добавляем нового игрока
                    player_memory = PlayerMemory(
                        player_name=player_name,
                        first_seen=now,
                        last_seen=now,
                        **kwargs
                    )
                    
                    await conn.execute("""
                        INSERT INTO players VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        player_memory.player_name,
                        player_memory.first_seen,
                        player_memory.last_seen,
                        player_memory.interactions_count,
                        player_memory.friendship_level,
                        player_memory.preferred_topics,
                        player_memory.notes,
                        player_memory.is_helpful,
                        player_memory.speaks_language
                    ))
                
                await conn.commit()
                logger.memory(f"Обновлена информация об игроке: {player_name}")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка обновления игрока {player_name}: {e}")
            return False
    
    async def get_player_memory(self, player_name: str) -> Optional[PlayerMemory]:
        """Получение памяти об игроке"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute(
                    "SELECT * FROM players WHERE player_name = ?",
                    (player_name,)
                )
                row = await cursor.fetchone()
                
                if row:
                    return PlayerMemory(
                        player_name=row[0],
                        first_seen=row[1],
                        last_seen=row[2],
                        interactions_count=row[3],
                        friendship_level=row[4],
                        preferred_topics=row[5],
                        notes=row[6],
                        is_helpful=bool(row[7]),
                        speaks_language=row[8]
                    )
                
                return None
                
        except Exception as e:
            logger.error(f"Ошибка получения памяти об игроке {player_name}: {e}")
            return None
    
    async def add_conversation(self, player_name: str, message: str, response: str, 
                             context: Dict[str, Any] = None, sentiment: str = "neutral") -> bool:
        """Добавление записи о разговоре"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                now = datetime.now().isoformat()
                context_json = json.dumps(context) if context else ""
                
                await conn.execute("""
                    INSERT INTO conversations (player_name, message, response, timestamp, context, sentiment)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (player_name, message, response, now, context_json, sentiment))
                
                await conn.commit()
                
                # Увеличиваем счетчик взаимодействий с игроком
                await self.increment_player_interactions(player_name)
                
                logger.memory(f"Добавлен разговор с игроком {player_name}")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка добавления разговора: {e}")
            return False
    
    async def get_recent_conversations(self, player_name: str, limit: int = 10) -> List[ConversationMemory]:
        """Получение последних разговоров с игроком"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute("""
                    SELECT * FROM conversations 
                    WHERE player_name = ?
                    ORDER BY timestamp DESC 
                    LIMIT ?
                """, (player_name, limit))
                
                rows = await cursor.fetchall()
                conversations = []
                
                for row in rows:
                    conversations.append(ConversationMemory(
                        id=row[0],
                        player_name=row[1],
                        message=row[2],
                        response=row[3],
                        timestamp=row[4],
                        context=row[5],
                        sentiment=row[6]
                    ))
                
                return conversations
                
        except Exception as e:
            logger.error(f"Ошибка получения разговоров с {player_name}: {e}")
            return []
    
    async def add_game_event(self, event_type: str, description: str, 
                           players_involved: List[str] = None, location: str = "", 
                           outcome: str = "") -> bool:
        """Добавление игрового события"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                now = datetime.now().isoformat()
                players_json = json.dumps(players_involved) if players_involved else ""
                
                await conn.execute("""
                    INSERT INTO game_events (event_type, description, timestamp, players_involved, location, outcome)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (event_type, description, now, players_json, location, outcome))
                
                await conn.commit()
                logger.memory(f"Добавлено игровое событие: {event_type}")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка добавления игрового события: {e}")
            return False
    
    async def increment_player_interactions(self, player_name: str) -> bool:
        """Увеличение счетчика взаимодействий с игроком"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                now = datetime.now().isoformat()
                
                await conn.execute("""
                    UPDATE players 
                    SET interactions_count = interactions_count + 1, last_seen = ?
                    WHERE player_name = ?
                """, (now, player_name))
                
                await conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Ошибка обновления взаимодействий с {player_name}: {e}")
            return False
    
    async def update_player_friendship(self, player_name: str, delta: int) -> bool:
        """Обновление уровня дружбы с игроком"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute("""
                    UPDATE players 
                    SET friendship_level = CASE 
                        WHEN friendship_level + ? > 100 THEN 100
                        WHEN friendship_level + ? < 0 THEN 0
                        ELSE friendship_level + ?
                    END
                    WHERE player_name = ?
                """, (delta, delta, delta, player_name))
                
                await conn.commit()
                logger.memory(f"Обновлен уровень дружбы с {player_name}: {delta:+d}")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка обновления дружбы с {player_name}: {e}")
            return False
    
    async def get_player_stats(self) -> Dict[str, Any]:
        """Получение статистики по игрокам"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                # Общая статистика игроков
                cursor = await conn.execute("""
                    SELECT 
                        COUNT(*) as total_players,
                        AVG(friendship_level) as avg_friendship,
                        SUM(interactions_count) as total_interactions
                    FROM players
                """)
                stats = await cursor.fetchone()
                
                # Топ игроков по взаимодействиям
                cursor = await conn.execute("""
                    SELECT player_name, interactions_count, friendship_level
                    FROM players 
                    ORDER BY interactions_count DESC 
                    LIMIT 10
                """)
                top_players = await cursor.fetchall()
                
                # Активность за последние дни
                week_ago = (datetime.now() - timedelta(days=7)).isoformat()
                cursor = await conn.execute("""
                    SELECT COUNT(*) FROM conversations 
                    WHERE timestamp > ?
                """, (week_ago,))
                recent_conversations = await cursor.fetchone()
                
                return {
                    "total_players": stats[0],
                    "average_friendship": round(stats[1] or 0, 2),
                    "total_interactions": stats[2],
                    "top_players": [
                        {"name": row[0], "interactions": row[1], "friendship": row[2]}
                        for row in top_players
                    ],
                    "conversations_last_week": recent_conversations[0]
                }
                
        except Exception as e:
            logger.error(f"Ошибка получения статистики игроков: {e}")
            return {}
    
    async def cleanup_old_data(self, days_to_keep: int = 30) -> bool:
        """Очистка старых данных"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).isoformat()
                
                # Удаляем старые разговоры
                cursor = await conn.execute("""
                    DELETE FROM conversations WHERE timestamp < ?
                """, (cutoff_date,))
                conversations_deleted = cursor.rowcount
                
                # Удаляем старые игровые события
                cursor = await conn.execute("""
                    DELETE FROM game_events WHERE timestamp < ?
                """, (cutoff_date,))
                events_deleted = cursor.rowcount
                
                await conn.commit()
                
                logger.memory(f"Очистка завершена: удалено {conversations_deleted} разговоров, {events_deleted} событий")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка очистки данных: {e}")
            return False
    
    async def backup_database(self, backup_path: str) -> bool:
        """Создание резервной копии базы данных"""
        try:
            import shutil
            shutil.copy2(self.db_path, backup_path)
            logger.memory(f"Создана резервная копия: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка создания резервной копии: {e}")
            return False