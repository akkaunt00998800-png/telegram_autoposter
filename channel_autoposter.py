# -*- coding: utf-8 -*-
"""
Бот для автоматического постинга в Telegram канал
Простой и надёжный!
"""
import sys
import io
import asyncio
from datetime import datetime, time
from telegram import Bot
from telegram.error import TelegramError
import json
import os

# Исправление кодировки для Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ═══════════════════════════════════════════════════════════════════════
# НАСТРОЙКИ
# ═══════════════════════════════════════════════════════════════════════

# Токен бота (сначала пробуем из переменных окружения, потом из кода)
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN_AUTOPOSTER", "8467609719:AAG7L-TRf0ki20LKZ6WMLWb3_Vb0muhmcIk")

# ID канала (сначала пробуем из переменных окружения, потом из кода)
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "-1003177319290")  # @AinchickReshalaNews

# Файл с постами
POSTS_FILE = "posts_queue.json"

# Файл для отслеживания опубликованных постов
POSTED_FILE = "posted_history.json"


# ═══════════════════════════════════════════════════════════════════════
# ФУНКЦИИ
# ═══════════════════════════════════════════════════════════════════════

def load_posts():
    """Загружает посты из файла"""
    if not os.path.exists(POSTS_FILE):
        print(f"❌ Файл {POSTS_FILE} не найден!")
        print("💡 Создайте файл posts_queue.json с вашими постами")
        return []
    
    try:
        with open(POSTS_FILE, 'r', encoding='utf-8') as f:
            posts = json.load(f)
        print(f"✅ Загружено {len(posts)} постов")
        return posts
    except Exception as e:
        print(f"❌ Ошибка загрузки постов: {e}")
        return []


def load_posted_history():
    """Загружает историю опубликованных постов"""
    if not os.path.exists(POSTED_FILE):
        return []
    
    try:
        with open(POSTED_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []


def save_posted_history(history):
    """Сохраняет историю опубликованных постов"""
    try:
        with open(POSTED_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Не удалось сохранить историю: {e}")


def get_next_post(posts, posted_history):
    """Получает следующий пост для публикации"""
    for post in posts:
        if post.get('id') not in posted_history:
            return post
    
    # Если все посты опубликованы, начинаем сначала
    print("🔄 Все посты опубликованы! Начинаем сначала...")
    return posts[0] if posts else None


async def publish_post(bot, channel_id, post):
    """Публикует пост в канал"""
    try:
        text = post.get('text', '')
        image = post.get('image')
        
        # Публикуем с фото или без
        if image and os.path.exists(image):
            with open(image, 'rb') as photo:
                message = await bot.send_photo(
                    chat_id=channel_id,
                    photo=photo,
                    caption=text,
                    parse_mode='HTML'
                )
        else:
            message = await bot.send_message(
                chat_id=channel_id,
                text=text,
                parse_mode='HTML',
                disable_web_page_preview=False
            )
        
        print(f"✅ Пост #{post.get('id')} опубликован!")
        print(f"   Время: {datetime.now().strftime('%H:%M:%S')}")
        
        return True
    
    except TelegramError as e:
        print(f"❌ Ошибка публикации: {e}")
        return False
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
        return False


async def check_and_post():
    """Проверяет время и публикует пост если нужно"""
    bot = Bot(token=BOT_TOKEN)
    posts = load_posts()
    
    if not posts:
        print("⚠️ Нет постов для публикации!")
        return
    
    now = datetime.now()
    current_time_str = now.strftime("%H:%M")
    
    # Загружаем историю
    posted_history = load_posted_history()
    
    # Ищем пост для публикации в это время
    post_to_publish = None
    for post in posts:
        post_time = post.get('time', '')
        post_id = post.get('id')
        
        # Проверяем: совпадает ли время И пост еще не опубликован сегодня
        if post_time == current_time_str and post_id not in posted_history:
            post_to_publish = post
            break
    
    if not post_to_publish:
        return
    
    # Публикуем
    success = await publish_post(bot, CHANNEL_ID, post_to_publish)
    
    if success:
        # Сохраняем в историю
        posted_history.append(post_to_publish.get('id'))
        save_posted_history(posted_history)
        print(f"📅 Следующая публикация: проверьте posts_queue.json")


async def main_loop():
    """Основной цикл бота"""
    print("🤖 Бот автопостинга запущен!")
    print(f"📢 Канал: {CHANNEL_ID}")
    
    # Показываем расписание
    posts = load_posts()
    if posts:
        print(f"📅 Всего постов: {len(posts)}")
        print(f"⏰ Время публикаций: 08:00, 13:00, 18:00, 21:00")
        print(f"📊 По 1 посту в день (30 дней)")
    
    print("━" * 60)
    print(f"⏱️  Текущее время: {datetime.now().strftime('%H:%M')}")
    print("🔄 Проверка каждую минуту...")
    print("━" * 60)
    
    while True:
        try:
            await check_and_post()
            # Проверяем каждую минуту
            await asyncio.sleep(60)
        except KeyboardInterrupt:
            print("\n👋 Остановка бота...")
            break
        except Exception as e:
            print(f"❌ Ошибка в главном цикле: {e}")
            await asyncio.sleep(60)


# ═══════════════════════════════════════════════════════════════════════
# ЗАПУСК
# ═══════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    # Проверяем настройки
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ ОШИБКА: Не указан токен бота!")
        print("💡 Откройте channel_autoposter.py и измените BOT_TOKEN")
        input("Нажмите Enter для выхода...")
        exit(1)
    
    if CHANNEL_ID == "@YOUR_CHANNEL_USERNAME":
        print("❌ ОШИБКА: Не указан ID канала!")
        print("💡 Откройте channel_autoposter.py и измените CHANNEL_ID")
        input("Нажмите Enter для выхода...")
        exit(1)
    
    # Запускаем
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен!")

