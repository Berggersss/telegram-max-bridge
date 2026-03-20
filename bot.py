#!/usr/bin/env python3
"""
Telegram → MAX Group Bridge
Пересылка сообщений из группы Telegram в группу MAX
"""

import os
import logging
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    MessageHandler,
    filters,
    ContextTypes,
    CommandHandler
)

from max_api import MaxAPI

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO'))
)
logger = logging.getLogger(__name__)


class TelegramToMaxBridge:
    """Бридж для пересылки из Telegram в MAX"""

    def __init__(self):
        # Загружаем конфигурацию
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.max_instance_id = os.getenv('MAX_INSTANCE_ID')
        self.max_api_token = os.getenv('MAX_API_TOKEN')
        self.max_target_chat_id = os.getenv('MAX_TARGET_CHAT_ID')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')

        # Проверка обязательных параметров
        if not all([self.telegram_token, self.max_instance_id,
                    self.max_api_token, self.max_target_chat_id]):
            raise ValueError("❌ Отсутствуют обязательные переменные окружения!")

        # Инициализация MAX API
        self.max_api = MaxAPI(self.max_instance_id, self.max_api_token)

        # Статистика
        self.message_count = 0
        self.file_count = 0

        # Проверка подключения к MAX
        if not self.max_api.check_connection():
            logger.warning("⚠️ MAX не авторизован! Проверьте подключение в GREEN-API")

        logger.info(f"✅ Бридж инициализирован")
        logger.info(f"📌 MAX Target: {self.max_target_chat_id}")
        if self.telegram_chat_id:
            logger.info(f"📌 Telegram Filter: {self.telegram_chat_id}")

    def get_sender_info(self, update: Update) -> str:
        """Получить информацию об отправителе"""
        user = update.effective_user
        if user.username:
            return f"@{user.username}"
        elif user.first_name:
            return user.first_name
        return "Пользователь"

    async def handle_all_messages(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ВСЕХ сообщений, включая от ботов и системные"""

        # Проверяем, что это наша группа (если указан фильтр)
        if self.telegram_chat_id and str(update.effective_chat.id) != self.telegram_chat_id:
            return

        # Получаем сообщение
        message = update.message or update.edited_message
        if not message:
            return

        # Получаем текст сообщения
        text = message.text or message.caption or ""

        # Если нет текста и нет медиа - пропускаем
        if not text and not message.photo and not message.video and not message.document:
            return

        # Получаем информацию об отправителе
        user = message.from_user
        sender_name = "Неизвестный"

        if user:
            # Обычный пользователь
            if user.username:
                sender_name = f"@{user.username}"
            else:
                sender_name = user.first_name or user.last_name or "Пользователь"
                if user.last_name:
                    sender_name = f"{user.first_name} {user.last_name}"
        elif message.sender_chat:
            # Отправитель - бот, канал или группа
            sender_name = message.sender_chat.title or message.sender_chat.username or "Бот"
            if not sender_name and message.via_bot:
                sender_name = f"Бот {message.via_bot.first_name}"
        else:
            # Системные сообщения или неизвестный отправитель
            sender_name = "Система"

        # Логируем информацию об отправителе
        logger.info(f"🔍 Получено сообщение от: {sender_name}")
        if text:
            logger.info(f"📝 Текст: {text[:100]}")

        # Формируем сообщение для MAX
        timestamp = datetime.now().strftime("%H:%M")

        if text:
            formatted_text = f"📨 *{sender_name}* [{timestamp}]\n\n{text}"
            success = self.max_api.send_message(self.max_target_chat_id, formatted_text)

            if success:
                self.message_count += 1
                logger.info(f"✅ Переслано текстовое сообщение от {sender_name}")

        # Обработка медиа
        if message.photo:
            await self._forward_photo(message, sender_name, timestamp)
        elif message.video:
            await self._forward_video(message, sender_name, timestamp)
        elif message.document:
            await self._forward_document(message, sender_name, timestamp)
        elif message.voice:
            await self._forward_voice(message, sender_name, timestamp)

    async def _forward_photo(self, message, sender_name, timestamp):
        """Вспомогательный метод для пересылки фото"""
        try:
            photo = message.photo[-1]
            file = await photo.get_file()
            file_data = await file.download_as_bytearray()

            caption = message.caption or ""
            full_caption = f"📸 *{sender_name}* [{timestamp}]\n\n{caption}" if caption else f"📸 *{sender_name}* [{timestamp}]"

            success = self.max_api.send_file(
                self.max_target_chat_id,
                file_data,
                f"photo_{photo.file_unique_id}.jpg",
                full_caption
            )

            if success:
                self.file_count += 1
                logger.info(f"✅ Переслано фото от {sender_name}")
        except Exception as e:
            logger.error(f"Ошибка при пересылке фото: {e}")

    async def _forward_video(self, message, sender_name, timestamp):
        """Вспомогательный метод для пересылки видео"""
        try:
            video = message.video
            if video.file_size > 50 * 1024 * 1024:
                logger.warning(f"Видео слишком большое: {video.file_size} байт")
                return

            file = await video.get_file()
            file_data = await file.download_as_bytearray()

            caption = message.caption or ""
            full_caption = f"🎬 *{sender_name}* [{timestamp}]\n\n{caption}" if caption else f"🎬 *{sender_name}* [{timestamp}]"

            success = self.max_api.send_file(
                self.max_target_chat_id,
                file_data,
                f"video_{video.file_unique_id}.mp4",
                full_caption
            )

            if success:
                self.file_count += 1
                logger.info(f"✅ Переслано видео от {sender_name}")
        except Exception as e:
            logger.error(f"Ошибка при пересылке видео: {e}")

    async def _forward_document(self, message, sender_name, timestamp):
        """Вспомогательный метод для пересылки документов"""
        try:
            document = message.document
            if document.file_size > 50 * 1024 * 1024:
                logger.warning(f"Документ слишком большой: {document.file_size} байт")
                return

            file = await document.get_file()
            file_data = await file.download_as_bytearray()

            filename = document.file_name or f"document_{document.file_unique_id}"
            caption = message.caption or ""
            full_caption = f"📄 *{sender_name}* [{timestamp}]\n\n{caption}" if caption else f"📄 *{sender_name}* [{timestamp}]"

            success = self.max_api.send_file(
                self.max_target_chat_id,
                file_data,
                filename,
                full_caption
            )

            if success:
                self.file_count += 1
                logger.info(f"✅ Переслан документ {filename} от {sender_name}")
        except Exception as e:
            logger.error(f"Ошибка при пересылке документа: {e}")

    async def _forward_voice(self, message, sender_name, timestamp):
        """Вспомогательный метод для пересылки голосовых"""
        try:
            voice = message.voice
            file = await voice.get_file()
            file_data = await file.download_as_bytearray()

            caption = f"🎤 *{sender_name}* [{timestamp}]\nГолосовое сообщение"

            success = self.max_api.send_file(
                self.max_target_chat_id,
                file_data,
                f"voice_{voice.file_unique_id}.ogg",
                caption
            )

            if success:
                self.file_count += 1
                logger.info(f"✅ Переслано голосовое от {sender_name}")
        except Exception as e:
            logger.error(f"Ошибка при пересылке голосового: {e}")

    # Сохраняем старые методы для обратной совместимости
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка текстовых сообщений (устаревший, но оставляем)"""
        await self.handle_all_messages(update, context)

    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка фото (устаревший, но оставляем)"""
        await self.handle_all_messages(update, context)

    async def handle_video(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка видео (устаревший, но оставляем)"""
        await self.handle_all_messages(update, context)

    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка документов (устаревший, но оставляем)"""
        await self.handle_all_messages(update, context)

    async def handle_voice(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка голосовых (устаревший, но оставляем)"""
        await self.handle_all_messages(update, context)

    async def handle_sticker(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка стикеров (устаревший, но оставляем)"""
        await self.handle_all_messages(update, context)

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        await update.message.reply_text(
            "🤖 *Telegram → MAX Bridge*\n\n"
            "Бот активен и пересылает все сообщения из этой группы в MAX.\n\n"
            f"📊 *Статистика:*\n"
            f"• Сообщений: {self.message_count}\n"
            f"• Файлов: {self.file_count}\n\n"
            f"📌 *MAX группа:* {self.max_target_chat_id}",
            parse_mode='Markdown'
        )

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /status"""
        max_status = "✅ Подключен" if self.max_api.check_connection() else "❌ Не подключен"

        await update.message.reply_text(
            f"📊 *Статус бриджа*\n\n"
            f"*Telegram:* ✅ Активен\n"
            f"*MAX:* {max_status}\n"
            f"*Переслано сообщений:* {self.message_count}\n"
            f"*Переслано файлов:* {self.file_count}\n\n"
            f"*Целевой чат MAX:* `{self.max_target_chat_id}`",
            parse_mode='Markdown'
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /help"""
        await update.message.reply_text(
            "📖 *Доступные команды:*\n\n"
            "/start - Приветствие и общая информация\n"
            "/status - Статус бриджа и статистика\n"
            "/stats - Подробная статистика\n"
            "/help - Эта справка\n\n"
            "*Поддерживаемые типы сообщений:*\n"
            "• Текст (включая от ботов)\n"
            "• Фото 📸\n"
            "• Видео 🎬\n"
            "• Документы 📄\n"
            "• Голосовые 🎤\n"
            "• Стикеры 🖼️",
            parse_mode='Markdown'
        )

    def run(self):
        """Запуск бота"""
        # Создаем приложение
        app = Application.builder().token(self.telegram_token).build()

        # Регистрируем обработчик для ВСЕХ сообщений
        app.add_handler(MessageHandler(
            filters.ALL,  # Ловит абсолютно все сообщения
            self.handle_all_messages
        ))

        # Команды
        app.add_handler(CommandHandler("start", self.start_command))
        app.add_handler(CommandHandler("status", self.status_command))
        app.add_handler(CommandHandler("stats", self.status_command))
        app.add_handler(CommandHandler("help", self.help_command))

        # Запускаем бота с расширенными правами
        logger.info("🚀 Запуск бота с расширенными правами...")
        app.run_polling(
            allowed_updates=[
                'message',  # Обычные сообщения
                'edited_message',  # Отредактированные сообщения
                'channel_post',  # Посты в каналах
                'edited_channel_post',  # Отредактированные посты
                'callback_query',  # Колбэки от кнопок
                'inline_query',  # Инлайн запросы
                'chosen_inline_result',
                'my_chat_member',  # Изменения в чате
                'chat_member',  # Изменения участников
            ]
        )


def main():
    """Точка входа"""
    try:
        bridge = TelegramToMaxBridge()
        bridge.run()
    except Exception as e:
        logger.error(f"Ошибка при запуске: {e}")
        raise


if __name__ == "__main__":
    main()