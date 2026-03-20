import requests
import os
from dotenv import load_dotenv

load_dotenv()

INSTANCE_ID = os.getenv('MAX_INSTANCE_ID')
API_TOKEN = os.getenv('MAX_API_TOKEN')
TARGET_CHAT = os.getenv('MAX_TARGET_CHAT_ID')

print("🔍 Проверка чатов в MAX")
print("=" * 50)

# Получаем список всех чатов
url = f"https://api.green-api.com/waInstance{INSTANCE_ID}/getChats/{API_TOKEN}"
response = requests.get(url)

if response.status_code == 200:
    chats = response.json()
    print(f"\n✅ Найдено чатов: {len(chats)}")
    print("\n📋 Список чатов:")
    print("-" * 50)

    found = False
    for chat in chats:
        chat_id = chat.get('id')
        name = chat.get('name', 'Без названия')
        chat_type = chat.get('type', 'unknown')

        print(f"ID: {chat_id}")
        print(f"Название: {name}")
        print(f"Тип: {chat_type}")
        print("-" * 30)

        if chat_id == TARGET_CHAT:
            found = True
            print(f"✅ НАЙДЕНА ЦЕЛЕВАЯ ГРУППА!")
            print(f"Вы участник этой группы: {chat.get('isParticipant', False)}")

    if not found:
        print(f"\n❌ Группа с ID {TARGET_CHAT} не найдена в списке ваших чатов!")
        print("Возможные причины:")
        print("1. Вы не добавили себя в группу")
        print("2. Группа была удалена")
        print("3. Неправильный Chat ID")
else:
    print(f"❌ Ошибка: {response.status_code}")
    print(response.text)