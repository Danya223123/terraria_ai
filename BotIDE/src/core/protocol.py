#!/usr/bin/env python3
"""
Terraria Network Protocol Implementation
Реализация сетевого протокола Terraria
"""

import struct
import socket
from enum import IntEnum
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
from utils.logger import get_logger

logger = get_logger(__name__)


class PacketType(IntEnum):
    """Типы пакетов Terraria протокола"""
    CONNECT_REQUEST = 1
    DISCONNECT = 2
    CONTINUE_CONNECTING = 3
    PLAYER_INFO = 4
    PLAYER_SLOT = 5
    CONTINUE_CONNECTING2 = 6
    WORLD_INFO = 7
    GET_SECTION = 8
    STATUS = 9
    SEND_SECTION = 10
    SECTION_TILE_FRAME = 11
    SPAWN_PLAYER = 12
    PLAYER_UPDATE = 13
    PLAYER_ACTIVE = 14
    SYNC_PLAYER = 16
    PLAYER_HP = 17
    MODIFY_TILE = 18
    TIME = 19
    DOOR_TOGGLE = 20
    SEND_TILE_SQUARE = 21
    ITEM_DROP = 22
    ITEM_OWNER = 23
    NPC_UPDATE = 24
    STRIKE_NPC = 25
    CHAT_MESSAGE = 26
    PLAYER_DAMAGE = 27
    PROJECTILE_UPDATE = 28
    NPC_STRIKE = 29
    PROJECTILE_DESTROY = 30
    TOGGLE_PVP = 31
    GET_CHEST = 32
    CHEST_ITEM = 33
    CHEST_OPEN = 34
    CHEST_NAME = 35
    HEAL_OTHER = 36
    PLAYER_ZONE = 37
    REQUEST_PASSWORD = 38
    RUB_SIGN = 39
    LIQUID_SET = 48
    COMPLETE_CONNECTION = 49
    PLAYER_MANA = 50
    MANA_EFFECT = 51
    PLAYER_TEAM = 52
    SIGN_READ = 53
    LIQUID_UPDATE = 54
    PLAYER_ANIMATION = 55
    PLAYER_BUFF_LIST = 56
    NPC_NAME = 57
    UPDATE_GOOD_EVIL = 58
    PLAY_HARP = 59
    HIT_SWITCH = 60
    NPC_HOME_UPDATE = 61


@dataclass
class TerrariaPacket:
    """Структура пакета Terraria"""
    packet_type: PacketType
    length: int
    data: bytes
    
    @classmethod
    def create(cls, packet_type: PacketType, data: bytes = b'') -> 'TerrariaPacket':
        """Создает новый пакет"""
        length = len(data) + 3  # 2 байта длины + 1 байт типа + данные
        return cls(packet_type, length, data)
    
    def to_bytes(self) -> bytes:
        """Конвертирует пакет в байты для отправки"""
        header = struct.pack('<HB', self.length, self.packet_type.value)
        return header + self.data
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'TerrariaPacket':
        """Создает пакет из полученных байтов"""
        if len(data) < 3:
            raise ValueError("Недостаточно данных для создания пакета")
        
        length, packet_type = struct.unpack('<HB', data[:3])
        packet_data = data[3:length]
        
        return cls(PacketType(packet_type), length, packet_data)


class TerrariaProtocol:
    """Реализация протокола Terraria"""
    
    def __init__(self):
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.player_id = -1
        self.server_ip = ""
        self.server_port = 0
        
    def connect(self, ip: str, port: int, timeout: int = 10) -> bool:
        """Подключение к серверу Terraria"""
        try:
            logger.connection(f"Подключение к {ip}:{port}")
            
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(timeout)
            self.socket.connect((ip, port))
            
            self.server_ip = ip
            self.server_port = port
            self.connected = True
            
            logger.connection("Успешное подключение к серверу")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка подключения: {e}")
            self.connected = False
            return False
    
    def disconnect(self):
        """Отключение от сервера"""
        if self.socket and self.connected:
            try:
                # Отправляем пакет отключения
                disconnect_packet = TerrariaPacket.create(PacketType.DISCONNECT)
                self.send_packet(disconnect_packet)
                
                self.socket.close()
                logger.connection("Отключение от сервера")
            except Exception as e:
                logger.error(f"Ошибка при отключении: {e}")
        
        self.connected = False
        self.socket = None
    
    def send_packet(self, packet: TerrariaPacket) -> bool:
        """Отправка пакета серверу"""
        if not self.connected or not self.socket:
            logger.error("Попытка отправки пакета без подключения")
            return False
        
        try:
            data = packet.to_bytes()
            self.socket.send(data)
            logger.protocol(f"Отправлен пакет {packet.packet_type.name} ({len(data)} байт)")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка отправки пакета: {e}")
            self.connected = False
            return False
    
    def receive_packet(self) -> Optional[TerrariaPacket]:
        """Получение пакета от сервера"""
        if not self.connected or not self.socket:
            return None
        
        try:
            # Читаем заголовок (длина + тип)
            header_data = self._receive_exact(3)
            if not header_data:
                return None
            
            length, packet_type = struct.unpack('<HB', header_data)
            
            # Читаем данные пакета
            packet_data = b''
            if length > 3:  # Есть данные кроме заголовка
                packet_data = self._receive_exact(length - 3)
                if packet_data is None:
                    return None
            
            packet = TerrariaPacket(PacketType(packet_type), length, packet_data)
            logger.protocol(f"Получен пакет {packet.packet_type.name} ({length} байт)")
            
            return packet
            
        except Exception as e:
            logger.error(f"Ошибка получения пакета: {e}")
            self.connected = False
            return None
    
    def _receive_exact(self, size: int) -> Optional[bytes]:
        """Получает точно указанное количество байт"""
        data = b''
        while len(data) < size:
            try:
                chunk = self.socket.recv(size - len(data))
                if not chunk:
                    return None
                data += chunk
            except socket.timeout:
                return None
        return data
    
    def send_connect_request(self, version: str = "Terraria279") -> bool:
        """Отправка запроса на подключение"""
        version_bytes = version.encode('ascii')
        data = struct.pack('<I', len(version_bytes)) + version_bytes
        
        packet = TerrariaPacket.create(PacketType.CONNECT_REQUEST, data)
        return self.send_packet(packet)
    
    def send_player_info(self, name: str, hair: int = 0, difficulty: int = 0, 
                        hair_dye: int = 0) -> bool:
        """Отправка информации о игроке"""
        name_bytes = name.encode('utf-8')
        
        # Базовая информация о игроке
        data = struct.pack('<B', self.player_id if self.player_id >= 0 else 0)
        data += struct.pack('<B', hair)  # Прическа
        data += struct.pack('<B', hair_dye)  # Краска для волос
        data += b'\x00' * 20  # Visibility (20 байт)
        data += struct.pack('<B', difficulty)  # Сложность
        data += struct.pack('<B', len(name_bytes)) + name_bytes
        
        packet = TerrariaPacket.create(PacketType.PLAYER_INFO, data)
        return self.send_packet(packet)
    
    def send_chat_message(self, message: str, color_r: int = 255, 
                         color_g: int = 255, color_b: int = 255) -> bool:
        """Отправка сообщения в чат"""
        message_bytes = message.encode('utf-8')
        
        data = struct.pack('<B', self.player_id if self.player_id >= 0 else 255)
        data += struct.pack('<BBB', color_r, color_g, color_b)
        data += struct.pack('<H', len(message_bytes)) + message_bytes
        
        packet = TerrariaPacket.create(PacketType.CHAT_MESSAGE, data)
        return self.send_packet(packet)
    
    def parse_chat_message(self, packet: TerrariaPacket) -> Optional[Dict[str, Any]]:
        """Парсинг сообщения чата"""
        if packet.packet_type != PacketType.CHAT_MESSAGE:
            return None
        
        try:
            data = packet.data
            player_id = struct.unpack('<B', data[0:1])[0]
            color_r, color_g, color_b = struct.unpack('<BBB', data[1:4])
            
            message_length = struct.unpack('<H', data[4:6])[0]
            message = data[6:6+message_length].decode('utf-8')
            
            return {
                'player_id': player_id,
                'color': (color_r, color_g, color_b),
                'message': message
            }
            
        except Exception as e:
            logger.error(f"Ошибка парсинга сообщения чата: {e}")
            return None
    
    def parse_world_info(self, packet: TerrariaPacket) -> Optional[Dict[str, Any]]:
        """Парсинг информации о мире"""
        if packet.packet_type != PacketType.WORLD_INFO:
            return None
        
        try:
            data = packet.data
            offset = 0
            
            # Время
            time = struct.unpack('<I', data[offset:offset+4])[0]
            offset += 4
            
            # Флаги дня/ночи
            day_night = struct.unpack('<B', data[offset:offset+1])[0]
            offset += 1
            
            # Фаза луны
            moon_phase = struct.unpack('<B', data[offset:offset+1])[0]
            offset += 1
            
            # Затмение
            blood_moon = struct.unpack('<B', data[offset:offset+1])[0]
            offset += 1
            
            # Размеры мира
            max_tiles_x = struct.unpack('<I', data[offset:offset+4])[0]
            offset += 4
            max_tiles_y = struct.unpack('<I', data[offset:offset+4])[0]
            offset += 4
            
            # Точки спауна
            spawn_x = struct.unpack('<I', data[offset:offset+4])[0]
            offset += 4
            spawn_y = struct.unpack('<I', data[offset:offset+4])[0]
            offset += 4
            
            return {
                'time': time,
                'is_day': bool(day_night & 1),
                'moon_phase': moon_phase,
                'blood_moon': bool(blood_moon),
                'world_width': max_tiles_x,
                'world_height': max_tiles_y,
                'spawn_x': spawn_x,
                'spawn_y': spawn_y
            }
            
        except Exception as e:
            logger.error(f"Ошибка парсинга информации о мире: {e}")
            return None
    
    def __del__(self):
        """Деструктор - закрываем соединение"""
        if self.connected:
            self.disconnect()