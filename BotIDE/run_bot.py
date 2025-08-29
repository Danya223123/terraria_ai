#!/usr/bin/env python3
"""
Quick Start Script for Terraria AI Bot
Скрипт быстрого запуска бота
"""

import os
import sys
import asyncio
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from main import main
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("📁 Убедитесь что файл src/main.py существует")
    sys.exit(1)


if __name__ == "__main__":
    print("🚀 Террария ИИ Бот - Быстрый запуск")
    print("=" * 50)
    
    # Проверяем необходимые директории
    directories = ['logs', 'data', 'config']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"📁 Проверена папка: {directory}")
    
    # Проверяем конфигурацию
    config_file = Path('config/bot_config.json')
    env_file = Path('config/.env')
    
    if not config_file.exists():
        print("⚠️  Файл конфигурации не найден. Убедитесь что config/bot_config.json существует.")
    else:
        print("✅ Конфигурация найдена")
    
    if not env_file.exists():
        print("⚠️  Файл .env не найден. Убедитесь что config/.env существует и содержит API ключи.")
    else:
        print("✅ Файл .env найден")
        
        # Проверяем API ключи
        from dotenv import load_dotenv
        load_dotenv(env_file)
        
        openai_key = os.getenv('OPENAI_API_KEY')
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        
        if openai_key and openai_key != 'your_openai_api_key_here':
            print("✅ OpenAI API ключ настроен")
        elif anthropic_key and anthropic_key != 'your_anthropic_api_key_here':
            print("✅ Anthropic API ключ настроен") 
        else:
            print("⚠️  API ключи не настроены! Отредактируйте config/.env")
    
    print("\n🎮 Запуск бота...")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 До свидания!")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)