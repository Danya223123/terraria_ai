#!/usr/bin/env python3
"""
Logging Setup for Terraria AI Bot
Настройка логирования для бота
"""

import logging
import logging.handlers
from pathlib import Path
from datetime import datetime


def setup_logger(log_level=logging.INFO):
    """Настраивает систему логирования"""
    
    # Создаем директорию для логов
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Файл лога с датой
    log_filename = log_dir / f"terraria_bot_{datetime.now().strftime('%Y%m%d')}.log"
    
    # Настройка форматирования
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)-8s %(name)-20s %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Корневой логгер
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Очищаем существующие обработчики
    root_logger.handlers.clear()
    
    # Консольный обработчик
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Файловый обработчик с ротацией
    file_handler = logging.handlers.RotatingFileHandler(
        log_filename,
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # Отдельный обработчик для критических ошибок
    error_handler = logging.FileHandler(
        log_dir / "errors.log",
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    root_logger.addHandler(error_handler)
    
    logging.info("Система логирования инициализирована")


class BotLogger:
    """Специализированный логгер для бота с категориями"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
    
    def connection(self, message: str):
        """Логирование подключения"""
        self.logger.info(f"[CONNECTION] {message}")
    
    def protocol(self, message: str):
        """Логирование протокола"""
        self.logger.debug(f"[PROTOCOL] {message}")
    
    def ai_response(self, message: str):
        """Логирование ответов ИИ"""
        self.logger.info(f"[AI] {message}")
    
    def voice(self, message: str):
        """Логирование голосового взаимодействия"""
        self.logger.info(f"[VOICE] {message}")
    
    def memory(self, message: str):
        """Логирование операций с памятью"""
        self.logger.debug(f"[MEMORY] {message}")
    
    def player_action(self, message: str):
        """Логирование действий игрока"""
        self.logger.info(f"[PLAYER] {message}")
    
    def error(self, message: str):
        """Логирование ошибок"""
        self.logger.error(f"[ERROR] {message}")
    
    def warning(self, message: str):
        """Логирование предупреждений"""
        self.logger.warning(f"[WARNING] {message}")


def get_logger(name: str) -> BotLogger:
    """Создает специализированный логгер для модуля"""
    return BotLogger(name)