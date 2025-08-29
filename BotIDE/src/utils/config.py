#!/usr/bin/env python3
"""
Configuration Manager for Terraria AI Bot
Управление конфигурацией бота
"""

import json
import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv


class Config:
    """Менеджер конфигурации бота"""
    
    def __init__(self):
        self.config_dir = Path("config")
        self.config_file = self.config_dir / "bot_config.json"
        self.env_file = self.config_dir / ".env"
        
        # Загружаем переменные окружения
        if self.env_file.exists():
            load_dotenv(self.env_file)
        
        # Загружаем основную конфигурацию
        self._load_config()
    
    def _load_config(self):
        """Загружает конфигурацию из JSON файла"""
        if self.config_file.exists():
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
        else:
            # Создаем конфигурацию по умолчанию
            self.config = self._get_default_config()
            self.save_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Возвращает конфигурацию по умолчанию"""
        return {
            "terraria": {
                "server_ip": "127.0.0.1",
                "server_port": 7777,
                "player_name": "TerrAI_Bot",
                "password": "",
                "auto_connect": False
            },
            "ai": {
                "provider": "openai",  # openai, anthropic
                "model": "gpt-3.5-turbo",
                "max_tokens": 150,
                "temperature": 0.7,
                "system_prompt": "Ты дружелюбный и полезный ИИ-бот в игре Terraria. Помогай игрокам, отвечай на вопросы и веди себя как настоящий игрок."
            },
            "voice": {
                "enabled": True,
                "language": "ru-RU",
                "energy_threshold": 4000,
                "dynamic_energy_threshold": True
            },
            "memory": {
                "database_path": "data/bot_memory.db",
                "remember_players": True,
                "learn_from_interactions": True,
                "max_memory_entries": 10000
            },
            "behavior": {
                "chat_response_chance": 0.7,
                "help_players": True,
                "explore_world": True,
                "build_structures": False,
                "combat_enabled": False
            },
            "gui": {
                "theme": "dark",
                "window_size": [1200, 800],
                "save_window_position": True
            }
        }
    
    def get(self, key: str, default=None):
        """Получает значение из конфигурации по ключу через точку"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """Устанавливает значение в конфигурации по ключу через точку"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def get_env(self, key: str, default=None) -> str:
        """Получает переменную окружения"""
        return os.getenv(key, default)
    
    def save_config(self):
        """Сохраняет конфигурацию в файл"""
        self.config_dir.mkdir(exist_ok=True)
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
    
    # Удобные геттеры для основных настроек
    @property
    def server_ip(self) -> str:
        return self.get('terraria.server_ip')
    
    @property
    def server_port(self) -> int:
        return self.get('terraria.server_port')
    
    @property
    def player_name(self) -> str:
        return self.get('terraria.player_name')
    
    @property
    def openai_api_key(self) -> str:
        return self.get_env('OPENAI_API_KEY')
    
    @property
    def anthropic_api_key(self) -> str:
        return self.get_env('ANTHROPIC_API_KEY')
    
    @property
    def ai_provider(self) -> str:
        return self.get('ai.provider')
    
    @property
    def ai_model(self) -> str:
        return self.get('ai.model')
    
    def __str__(self) -> str:
        return f"Config(server={self.server_ip}:{self.server_port}, player={self.player_name})"