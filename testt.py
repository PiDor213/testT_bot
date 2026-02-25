import asyncio
import logging
import sqlite3

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

# ===== ТВОИ ДАННЫЕ =====
TOKEN = "8329619299:AAECpZWt0MP0Tl10ON3vZqyPOKRH8iLMPos"  # твой токен
ADMIN_ID = 798510828  # СЮДА ВСТАВЬ СВОЙ USER ID (число)
# =======================

bot = Bot(token=TOKEN)
dp = Dispatcher()

logging.basicConfig(level=logging.INFO)

# ----- База данных -----
def init_db():
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def add_user(user_id: int, username: str = None, first_name: str = None):
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
        (user_id, username, first_name)
    )
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]

def remove_user(user_id: int):
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

# ----- Команды -----
@dp.message(Command("start"))
async def cmd_start(message: Message):
    user = message.from_user
    add_user(user.id, user.username, user.first_name)
    await message.answer(
        f"Привет, {user.first_name}!\n"
        "Ты подписался на рассылку. Я буду присылать тебе новости."
    )

@dp.message(Command("send"))
async def cmd_send(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("У тебя нет прав на эту команду.")
        return

    text = message.text.replace("/send", "", 1).strip()
    if not text:
        await message.answer("Введи текст после /send, например:\n/send Всем привет!")
        return

    await message.answer("Начинаю рассылку...")

    users = get_all_users()
    success = 0
    blocked = 0

    for uid in users:
        try:
            await bot.send_message(uid, text)
            success += 1
            await asyncio.sleep(0.05)
        except TelegramForbiddenError:
            remove_user(uid)
            blocked += 1
        except Exception as e:
            logging.error(f"Ошибка при отправке {uid}: {e}")

    await message.answer(
        f"Рассылка завершена.\n"
        f"Успешно: {success}\n"
        f"Заблокировали/удалили: {blocked}\n"
        f"Всего в базе было: {len(users)}"
    )

# ----- Запуск -----
async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())