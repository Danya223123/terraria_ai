#!/usr/bin/env python3
"""
Voice Recognition for Terraria AI Bot
Модуль распознавания речи для бота
"""

import speech_recognition as sr
import threading
import queue
import time
from typing import Optional, Callable
from dataclasses import dataclass
from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


@dataclass
class VoiceConfig:
    """Конфигурация голосового распознавания"""
    language: str = "ru-RU"
    energy_threshold: int = 4000
    dynamic_energy_threshold: bool = True
    phrase_timeout: float = 1.0
    non_speaking_duration: float = 0.5


class VoiceRecognition:
    """Система распознавания речи"""
    
    def __init__(self, config: Config):
        self.config = config
        self.voice_config = VoiceConfig()
        
        # Speech Recognition
        self.recognizer = sr.Recognizer()
        self.microphone: Optional[sr.Microphone] = None
        
        # Состояние
        self.listening = False
        self.recognition_thread: Optional[threading.Thread] = None
        
        # Очередь для обработки аудио
        self.audio_queue = queue.Queue()
        self.processing_thread: Optional[threading.Thread] = None
        
        # Коллбэки
        self.on_speech_recognized: Optional[Callable[[str], None]] = None
        self.on_listening_start: Optional[Callable] = None
        self.on_listening_stop: Optional[Callable] = None
        
        self._setup_voice_config()
    
    def _setup_voice_config(self):
        """Настройка параметров голосового распознавания"""
        self.voice_config.language = self.config.get('voice.language', 'ru-RU')
        self.voice_config.energy_threshold = self.config.get('voice.energy_threshold', 4000)
        self.voice_config.dynamic_energy_threshold = self.config.get('voice.dynamic_energy_threshold', True)
    
    def initialize_microphone(self) -> bool:
        """Инициализация микрофона"""
        try:
            # Получаем список доступных микрофонов
            mic_list = sr.Microphone.list_microphone_names()
            logger.voice(f"Найдено микрофонов: {len(mic_list)}")
            
            for i, name in enumerate(mic_list):
                logger.voice(f"  {i}: {name}")
            
            # Используем дефолтный микрофон
            self.microphone = sr.Microphone()
            
            # Настройка распознавателя
            self.recognizer.energy_threshold = self.voice_config.energy_threshold
            self.recognizer.dynamic_energy_threshold = self.voice_config.dynamic_energy_threshold
            self.recognizer.phrase_threshold = self.voice_config.phrase_timeout
            self.recognizer.non_speaking_duration = self.voice_config.non_speaking_duration
            
            # Калибровка шума
            logger.voice("Калибровка уровня шума...")
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
            
            logger.voice(f"Энергетический порог установлен: {self.recognizer.energy_threshold}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка инициализации микрофона: {e}")
            return False
    
    def start_listening(self) -> bool:
        """Запуск распознавания речи"""
        if self.listening:
            logger.warning("Распознавание речи уже запущено")
            return True
        
        if not self.microphone:
            if not self.initialize_microphone():
                return False
        
        try:
            self.listening = True
            
            # Запускаем поток обработки аудио
            self.processing_thread = threading.Thread(
                target=self._audio_processing_loop, 
                daemon=True
            )
            self.processing_thread.start()
            
            # Запускаем поток прослушивания
            self.recognition_thread = threading.Thread(
                target=self._listening_loop, 
                daemon=True
            )
            self.recognition_thread.start()
            
            logger.voice("Распознавание речи запущено")
            
            if self.on_listening_start:
                self.on_listening_start()
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка запуска распознавания речи: {e}")
            self.listening = False
            return False
    
    def stop_listening(self):
        """Остановка распознавания речи"""
        if not self.listening:
            return
        
        logger.voice("Остановка распознавания речи...")
        self.listening = False
        
        # Ждем завершения потоков
        if self.recognition_thread and self.recognition_thread.is_alive():
            self.recognition_thread.join(timeout=5)
        
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=5)
        
        # Очищаем очередь
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
        
        if self.on_listening_stop:
            self.on_listening_stop()
        
        logger.voice("Распознавание речи остановлено")
    
    def _listening_loop(self):
        """Основной цикл прослушивания"""
        logger.voice("Начато прослушивание микрофона")
        
        while self.listening:
            try:
                with self.microphone as source:
                    # Прослушиваем аудио
                    audio = self.recognizer.listen(
                        source, 
                        timeout=1.0, 
                        phrase_time_limit=10.0
                    )
                    
                    # Добавляем в очередь для обработки
                    self.audio_queue.put(audio)
                    
            except sr.WaitTimeoutError:
                # Таймаут - это нормально, продолжаем слушать
                pass
            except Exception as e:
                logger.error(f"Ошибка в цикле прослушивания: {e}")
                time.sleep(0.5)
        
        logger.voice("Цикл прослушивания завершен")
    
    def _audio_processing_loop(self):
        """Цикл обработки аудио данных"""
        logger.voice("Начата обработка аудио")
        
        while self.listening:
            try:
                # Получаем аудио из очереди
                audio = self.audio_queue.get(timeout=1.0)
                
                # Распознаем речь
                text = self._recognize_speech(audio)
                
                if text:
                    logger.voice(f"Распознана речь: {text}")
                    
                    if self.on_speech_recognized:
                        self.on_speech_recognized(text)
                
            except queue.Empty:
                # Пустая очередь - продолжаем
                continue
            except Exception as e:
                logger.error(f"Ошибка обработки аудио: {e}")
        
        logger.voice("Цикл обработки аудио завершен")
    
    def _recognize_speech(self, audio) -> Optional[str]:
        """Распознавание речи из аудио данных"""
        try:
            # Используем Google Speech Recognition
            text = self.recognizer.recognize_google(
                audio, 
                language=self.voice_config.language
            )
            return text.strip()
            
        except sr.UnknownValueError:
            # Речь не распознана - не ошибка
            return None
        except sr.RequestError as e:
            logger.error(f"Ошибка сервиса распознавания речи: {e}")
            return None
        except Exception as e:
            logger.error(f"Неожиданная ошибка распознавания: {e}")
            return None
    
    def test_microphone(self) -> bool:
        """Тест микрофона"""
        try:
            if not self.microphone:
                if not self.initialize_microphone():
                    return False
            
            logger.voice("Тест микрофона - говорите что-нибудь...")
            
            with self.microphone as source:
                audio = self.recognizer.listen(source, timeout=5.0, phrase_time_limit=5.0)
            
            text = self._recognize_speech(audio)
            
            if text:
                logger.voice(f"Тест успешен, распознано: {text}")
                return True
            else:
                logger.warning("Речь не распознана, но микрофон работает")
                return True
                
        except sr.WaitTimeoutError:
            logger.warning("Таймаут теста микрофона - ничего не сказано")
            return True
        except Exception as e:
            logger.error(f"Ошибка теста микрофона: {e}")
            return False
    
    def get_microphone_info(self) -> dict:
        """Получение информации о микрофоне"""
        try:
            mic_list = sr.Microphone.list_microphone_names()
            
            return {
                "available_microphones": mic_list,
                "current_microphone": "Default" if self.microphone else "None",
                "energy_threshold": self.recognizer.energy_threshold if hasattr(self, 'recognizer') else 0,
                "listening": self.listening
            }
            
        except Exception as e:
            logger.error(f"Ошибка получения информации о микрофоне: {e}")
            return {"error": str(e)}
    
    def set_energy_threshold(self, threshold: int):
        """Установка порога энергии"""
        if hasattr(self, 'recognizer'):
            self.recognizer.energy_threshold = threshold
            self.voice_config.energy_threshold = threshold
            logger.voice(f"Установлен порог энергии: {threshold}")
    
    def calibrate_noise(self):
        """Калибровка уровня шума"""
        if not self.microphone:
            logger.error("Микрофон не инициализирован")
            return False
        
        try:
            logger.voice("Калибровка шума - соблюдайте тишину...")
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
            
            logger.voice(f"Калибровка завершена, новый порог: {self.recognizer.energy_threshold}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка калибровки: {e}")
            return False
    
    def __del__(self):
        """Деструктор"""
        if self.listening:
            self.stop_listening()