#!/usr/bin/env python3
"""
Terraria AI Bot Client
Основной клиент для подключения к Terraria серверу
"""

import asyncio
import threading
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass

from .protocol import TerrariaProtocol, PacketType, TerrariaPacket
from utils.logger import get_logger
from utils.config import Config

logger = get_logger(__name__)


@dataclass
class PlayerState:
    """Состояние игрока в игре"""
    player_id: int = -1
    name: str = ""
    x: float = 0.0
    y: float = 0.0
    hp: int = 100
    max_hp: int = 100
    mana: int = 200
    max_mana: int = 200
    connected: bool = False
    in_world: bool = False


class TerrariaClient:
    """Основной клиент для взаимодействия с Terraria сервером"""
    
    def __init__(self, config: Config):
        self.config = config
        self.protocol = TerrariaProtocol()
        self.player_state = PlayerState()
        self.world_info: Dict[str, Any] = {}
        
        # Флаги состояния
        self.running = False
        self.connection_established = False
        
        # Потоки
        self.network_thread: Optional[threading.Thread] = None
        self.message_handlers: Dict[PacketType, Callable] = {}
        
        # События
        self.on_connected: Optional[Callable] = None
        self.on_disconnected: Optional[Callable] = None
        self.on_chat_message: Optional[Callable[[str, str], None]] = None
        self.on_player_joined: Optional[Callable[[str], None]] = None
        self.on_world_info: Optional[Callable[[Dict], None]] = None
        
        self._setup_message_handlers()
    
    def _setup_message_handlers(self):
        """Настройка обработчиков сообщений"""
        self.message_handlers = {
            PacketType.CHAT_MESSAGE: self._handle_chat_message,
            PacketType.WORLD_INFO: self._handle_world_info,
            PacketType.PLAYER_SLOT: self._handle_player_slot,
            PacketType.COMPLETE_CONNECTION: self._handle_connection_complete,
            PacketType.DISCONNECT: self._handle_disconnect,
            PacketType.REQUEST_PASSWORD: self._handle_password_request,
        }
    
    async def connect_async(self) -> bool:
        """Асинхронное подключение к серверу"""
        try:
            server_ip = self.config.server_ip
            server_port = self.config.server_port
            player_name = self.config.player_name
            
            logger.connection(f"Подключение к {server_ip}:{server_port} как {player_name}")
            
            # Подключаемся к серверу
            if not self.protocol.connect(server_ip, server_port):
                return False
            
            # Запускаем поток для обработки сообщений
            self.running = True
            self.network_thread = threading.Thread(target=self._network_loop, daemon=True)
            self.network_thread.start()
            
            # Отправляем запрос на подключение
            if not self.protocol.send_connect_request():
                logger.error("Не удалось отправить запрос на подключение")
                return False
            
            # Ждем установления соединения
            timeout = 30  # 30 секунд
            for _ in range(timeout * 10):  # Проверяем каждые 100мс
                if self.connection_established:
                    break
                await asyncio.sleep(0.1)
            else:
                logger.error("Таймаут подключения")
                return False
            
            logger.connection("Успешно подключен к серверу")
            
            if self.on_connected:
                self.on_connected()
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка подключения: {e}")
            return False
    
    def connect(self) -> bool:
        """Синхронное подключение к серверу"""
        return asyncio.run(self.connect_async())
    
    def disconnect(self):
        """Отключение от сервера"""
        logger.connection("Отключение от сервера...")
        
        self.running = False
        
        if self.protocol.connected:
            self.protocol.disconnect()
        
        if self.network_thread and self.network_thread.is_alive():
            self.network_thread.join(timeout=5)
        
        self.connection_established = False
        self.player_state.connected = False
        
        if self.on_disconnected:
            self.on_disconnected()
        
        logger.connection("Отключен от сервера")
    
    def _network_loop(self):
        """Основной цикл обработки сетевых сообщений"""
        logger.connection("Запуск сетевого цикла")
        
        while self.running and self.protocol.connected:
            try:
                packet = self.protocol.receive_packet()
                if packet:
                    self._handle_packet(packet)
                else:
                    # Нет данных, небольшая пауза
                    threading.Event().wait(0.01)
                    
            except Exception as e:
                logger.error(f"Ошибка в сетевом цикле: {e}")
                break
        
        logger.connection("Сетевой цикл завершен")
    
    def _handle_packet(self, packet: TerrariaPacket):
        """Обработка входящего пакета"""
        try:
            if packet.packet_type in self.message_handlers:
                self.message_handlers[packet.packet_type](packet)
            else:
                logger.protocol(f"Необработанный пакет: {packet.packet_type.name}")
                
        except Exception as e:
            logger.error(f"Ошибка обработки пакета {packet.packet_type.name}: {e}")
    
    def _handle_chat_message(self, packet: TerrariaPacket):
        """Обработка сообщения чата"""
        chat_data = self.protocol.parse_chat_message(packet)
        if chat_data:
            player_id = chat_data['player_id']
            message = chat_data['message']
            
            logger.ai_response(f"Чат [ID:{player_id}]: {message}")
            
            if self.on_chat_message:
                # Определяем имя игрока (пока используем ID)
                player_name = f"Player_{player_id}"
                self.on_chat_message(player_name, message)
    
    def _handle_world_info(self, packet: TerrariaPacket):
        """Обработка информации о мире"""
        world_data = self.protocol.parse_world_info(packet)
        if world_data:
            self.world_info = world_data
            logger.connection(f"Получена информация о мире: {world_data['world_width']}x{world_data['world_height']}")
            
            if self.on_world_info:
                self.on_world_info(world_data)
    
    def _handle_player_slot(self, packet: TerrariaPacket):
        """Обработка назначения слота игрока"""
        if len(packet.data) >= 1:
            self.player_state.player_id = packet.data[0]
            self.protocol.player_id = self.player_state.player_id
            
            logger.connection(f"Назначен ID игрока: {self.player_state.player_id}")
            
            # Отправляем информацию о игроке
            player_name = self.config.player_name
            self.protocol.send_player_info(player_name)
            self.player_state.name = player_name
    
    def _handle_connection_complete(self, packet: TerrariaPacket):
        """Обработка завершения подключения"""
        self.connection_established = True
        self.player_state.connected = True
        logger.connection("Подключение к серверу завершено")
    
    def _handle_disconnect(self, packet: TerrariaPacket):
        """Обработка отключения"""
        logger.connection("Получен пакет отключения от сервера")
        self.running = False
    
    def _handle_password_request(self, packet: TerrariaPacket):
        """Обработка запроса пароля"""
        password = self.config.get('terraria.password', '')
        logger.connection("Сервер запросил пароль")
        
        if password:
            # Отправляем пароль (требует реализации соответствующего метода в протоколе)
            logger.connection("Отправка пароля серверу")
        else:
            logger.error("Сервер требует пароль, но он не настроен")
    
    def send_chat_message(self, message: str) -> bool:
        """Отправка сообщения в чат"""
        if not self.protocol.connected:
            logger.error("Попытка отправки сообщения без подключения")
            return False
        
        success = self.protocol.send_chat_message(message)
        if success:
            logger.ai_response(f"Отправлено в чат: {message}")
        
        return success
    
    def get_player_state(self) -> PlayerState:
        """Получение текущего состояния игрока"""
        return self.player_state
    
    def get_world_info(self) -> Dict[str, Any]:
        """Получение информации о мире"""
        return self.world_info.copy()
    
    def is_connected(self) -> bool:
        """Проверка подключения"""
        return self.protocol.connected and self.connection_established
    
    def set_event_handler(self, event_name: str, handler: Callable):
        """Установка обработчика событий"""
        if hasattr(self, event_name):
            setattr(self, event_name, handler)
        else:
            logger.warning(f"Неизвестное событие: {event_name}")
    
    def __del__(self):
        """Деструктор"""
        if self.running:
            self.disconnect()