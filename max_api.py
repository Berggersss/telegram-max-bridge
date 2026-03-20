"""
Модуль для работы с MAX через GREEN-API
"""

import requests
import logging
import time
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class MaxAPI:
    """Клиент для работы с MAX через GREEN-API"""

    def __init__(self, instance_id: str, api_token: str):
        self.instance_id = instance_id
        self.api_token = api_token
        self.base_url = f"https://api.green-api.com/waInstance{instance_id}"

    def _make_request(self, method: str, endpoint: str, data: Dict = None) -> Dict:
        """Выполнить запрос к API"""
        url = f"{self.base_url}/{endpoint}/{self.api_token}"

        try:
            if method == 'GET':
                response = requests.get(url, timeout=30)
            else:
                response = requests.post(url, json=data, timeout=30)

            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка запроса к GREEN-API: {e}")
            return {'error': str(e)}

    def send_message(self, chat_id: str, message: str) -> bool:
        """Отправить текстовое сообщение"""
        data = {
            "chatId": chat_id,
            "message": message
        }

        result = self._make_request('POST', 'sendMessage', data)

        if 'error' in result:
            logger.error(f"Ошибка отправки сообщения: {result['error']}")
            return False

        logger.info(f"Сообщение отправлено в {chat_id}")
        return True

    def send_file(self, chat_id: str, file_data: bytes, filename: str, caption: str = "") -> bool:
        """Отправить файл"""
        url = f"{self.base_url}/sendFileByUpload/{self.api_token}"

        files = {
            'file': (filename, file_data)
        }

        data = {
            'chatId': chat_id,
            'caption': caption
        }

        try:
            response = requests.post(url, files=files, data=data, timeout=60)
            response.raise_for_status()
            result = response.json()

            if 'error' in result:
                logger.error(f"Ошибка отправки файла: {result['error']}")
                return False

            logger.info(f"Файл {filename} отправлен в {chat_id}")
            return True
        except Exception as e:
            logger.error(f"Исключение при отправке файла: {e}")
            return False

    def send_media(self, chat_id: str, media_url: str, caption: str = "", media_type: str = "image") -> bool:
        """Отправить медиа по URL"""
        endpoint = 'sendImage' if media_type == 'image' else 'sendVideo'

        data = {
            "chatId": chat_id,
            "url": media_url,
            "caption": caption
        }

        result = self._make_request('POST', endpoint, data)

        if 'error' in result:
            logger.error(f"Ошибка отправки медиа: {result['error']}")
            return False

        logger.info(f"Медиа отправлено в {chat_id}")
        return True

    def get_chats(self) -> list:
        """Получить список чатов"""
        result = self._make_request('GET', 'getChats')
        return result if isinstance(result, list) else []

    def check_connection(self) -> bool:
        """Проверить подключение"""
        result = self._make_request('GET', 'getStateInstance')
        return result.get('stateInstance') == 'authorized'