#!/usr/bin/env python3
"""
Terraria AI Bot - Main Entry Point
Умный бот для Terraria с ИИ интеграцией
"""

import asyncio
import logging
from pathlib import Path

from gui.main_window import MainWindow
from utils.logger import setup_logger
from utils.config import Config


def main():
    """Главная функция запуска бота"""
    # Настройка логирования
    setup_logger()
    logger = logging.getLogger(__name__)
    
    logger.info("Запуск Terraria AI Bot...")
    
    # Загрузка конфигурации
    config = Config()
    
    try:
        # Запуск GUI
        app = MainWindow(config)
        app.run()
        
    except Exception as e:
        logger.error(f"Критическая ошибка при запуске: {e}")
        return 1
    
    logger.info("Terraria AI Bot завершен")
    return 0


if __name__ == "__main__":
    exit(main())