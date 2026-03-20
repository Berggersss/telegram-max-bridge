#!/usr/bin/env python3
"""
Скрипт для создания группы в MAX через GREEN-API
"""

import requests
import json
import os
import sys
from pathlib import Path


def load_env_file():
    """Загрузка переменных из .env файла вручную"""
    env_path = Path('.env')
    env_vars = {}

    if not env_path.exists():
        print(f"❌ Файл .env не найден в {os.getcwd()}")
        print("Создайте файл .env со следующим содержимым:")
        print("""
MAX_INSTANCE_ID=ваш_instance_id
MAX_API_TOKEN=ваш_api_token
        """)
        return None

    print(f"✅ Найден файл .env в {env_path.absolute()}")

    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()

    return env_vars


def main():
    print("🔧 Настройка группы в MAX")
    print("=" * 50)
    print(f"Текущая директория: {os.getcwd()}")
    print()

    # Загружаем переменные окружения
    env_vars = load_env_file()

    if not env_vars:
        return

    INSTANCE_ID = env_vars.get('MAX_INSTANCE_ID')
    API_TOKEN = env_vars.get('MAX_API_TOKEN')

    print(f"MAX_INSTANCE_ID: {'✅ задан' if INSTANCE_ID else '❌ не задан'}")
    print(f"MAX_API_TOKEN: {'✅ задан' if API_TOKEN else '❌ не задан'}")
    print()

    if not INSTANCE_ID or not API_TOKEN:
        print("❌ Ошибка: Укажите MAX_INSTANCE_ID и MAX_API_TOKEN в файле .env")
        print("\nПример содержимого .env:")
        print("MAX_INSTANCE_ID=1101123456")
        print("MAX_API_TOKEN=d75b3a66374942c5b3c019c698abc2067e151558acbd412345")
        return

    def get_my_chat_id():
        """Получить свой chat ID"""
        url = f"https://api.green-api.com/waInstance{INSTANCE_ID}/getSettings/{API_TOKEN}"
        print(f"\n📡 Запрос к API: {url}")

        try:
            response = requests.get(url, timeout=10)
            print(f"Статус ответа: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                print(f"Ответ: {json.dumps(data, indent=2, ensure_ascii=False)}")
                return data.get('wid')
            else:
                print(f"❌ Ошибка: {response.text}")
                return None
        except Exception as e:
            print(f"❌ Исключение: {e}")
            return None

    def create_group(group_name, members):
        """Создать группу"""
        url = f"https://api.green-api.com/waInstance{INSTANCE_ID}/createGroup/{API_TOKEN}"
        payload = {
            "groupName": group_name,
            "chatIds": members
        }

        print(f"\n📡 Создание группы: {url}")
        print(f"Payload: {json.dumps(payload, ensure_ascii=False)}")

        try:
            response = requests.post(url, json=payload, timeout=30)
            print(f"Статус ответа: {response.status_code}")
            return response.json()
        except Exception as e:
            print(f"❌ Исключение: {e}")
            return {'error': str(e)}

    # Получаем свой ID
    print("\n🔍 Получаем информацию об аккаунте...")
    my_id = get_my_chat_id()

    if not my_id:
        print("\n❌ Не удалось получить ваш ID. Проверьте:")
        print("1. Правильно ли указаны INSTANCE_ID и API_TOKEN в .env")
        print("2. Активен ли инстанс в GREEN-API")
        print("3. Подключен ли аккаунт MAX (сканирован QR-код)")
        return

    print(f"\n✅ Ваш ID: {my_id}")

    # Название группы
    print()
    group_name = input("Введите название группы (по умолчанию: Telegram Bridge): ").strip()
    if not group_name:
        group_name = "Telegram Bridge"

    # Создаем группу
    print(f"\n📝 Создаем группу '{group_name}'...")
    result = create_group(group_name, [my_id])

    print("\n" + "=" * 50)
    print("📋 Результат:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    if result.get('created'):
        print("\n" + "=" * 50)
        print("✅ ГРУППА УСПЕШНО СОЗДАНА!")
        print("=" * 50)
        print(f"📌 Chat ID группы: {result['chatId']}")
        print(f"🔗 Ссылка-приглашение: {result.get('groupInviteLink', 'Не создана')}")

        # Сохраняем в файл
        with open('group_info.txt', 'w', encoding='utf-8') as f:
            f.write(f"GROUP_CHAT_ID={result['chatId']}\n")
            f.write(f"GROUP_INVITE_LINK={result.get('groupInviteLink', '')}\n")

        print("\n💾 Информация о группе сохранена в group_info.txt")

        print("\n" + "=" * 50)
        print("⚠️  СЛЕДУЮЩИЕ ШАГИ:")
        print("=" * 50)
        print(f"1. Добавьте этот Chat ID в файл .env:")
        print(f"   MAX_TARGET_CHAT_ID={result['chatId']}")
        print()
        print("2. Разошлите ссылку-приглашение участникам:")
        print(f"   {result.get('groupInviteLink', 'Ссылка не создана, создайте вручную')}")

    elif 'error' in result:
        print(f"\n❌ Ошибка: {result['error']}")
        if '429' in str(result):
            print("\n⚠️ Слишком много запросов! GREEN-API ограничивает создание групп:")
            print("   - Не более 1 группы в 5 минут")
            print("   - Подождите 5 минут и попробуйте снова")
    else:
        print(f"\n❌ Неизвестная ошибка: {result}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем")
    except Exception as e:
        print(f"\n❌ Неожиданная ошибка: {e}")
        import traceback

        traceback.print_exc()

    input("\n\nНажмите Enter для выхода...")