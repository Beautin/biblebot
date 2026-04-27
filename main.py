import os
import asyncio
import json
from aiogram import Bot, Dispatcher, types
from bible_api import load_chapter
from selector import choose_key_verse
from generator import generate_thought

API_TOKEN = os.getenv("API_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

bot = Bot(API_TOKEN)
dp = Dispatcher()

BOOKS = [
    ("genesis", "Бытие"), ("exodus", "Исход"), ("leviticus", "Левит"),
    ("numbers", "Числа"), ("deuteronomy", "Второзаконие"),
    ("joshua", "ИисусНавин"), ("judges", "Судьи"), ("ruth", "Руфь"),
    ("1samuel", "1Царств"), ("2samuel", "2Царств"),
    ("1kings", "3Царств"), ("2kings", "4Царств"),
    ("1chronicles", "1Паралипоменон"), ("2chronicles", "2Паралипоменон"),
    ("ezra", "Ездра"), ("nehemiah", "Неемия"), ("esther", "Есфирь"),
    ("job", "Иов"), ("psalms", "Псалтирь"), ("proverbs", "Притчи"),
    ("ecclesiastes", "Екклесиаст"), ("songofsolomon", "ПесняПесней"),
    ("isaiah", "Исаия"), ("jeremiah", "Иеремия"),
    ("lamentations", "ПлачИеремии"), ("ezekiel", "Иезекииль"),
    ("daniel", "Даниил"), ("hosea", "Осия"), ("joel", "Иоиль"),
    ("amos", "Амос"), ("obadiah", "Авдий"), ("jonah", "Иона"),
    ("micah", "Михей"), ("nahum", "Наум"), ("habakkuk", "Аввакум"),
    ("zephaniah", "Софония"), ("haggai", "Аггей"), ("zechariah", "Захария"),
    ("malachi", "Малахия"),
    ("matthew", "Матфей"), ("mark", "Марк"), ("luke", "Лука"),
    ("john", "Иоанн"), ("acts", "Деяния"), ("romans", "Римлянам"),
    ("1corinthians", "1Коринфянам"), ("2corinthians", "2Коринфянам"),
    ("galatians", "Галатам"), ("ephesians", "Ефесянам"),
    ("philippians", "Филиппийцам"), ("colossians", "Колоссянам"),
    ("1thessalonians", "1Фессалоникийцам"),
    ("2thessalonians", "2Фессалоникийцам"),
    ("1timothy", "1Тимофею"), ("2timothy", "2Тимофею"),
    ("titus", "Титу"), ("philemon", "Филимону"),
    ("hebrews", "Евреям"), ("james", "Иакова"),
    ("1peter", "1Петра"), ("2peter", "2Петра"),
    ("1john", "1Иоанна"), ("2john", "2Иоанна"), ("3john", "3Иоанна"),
    ("jude", "Иуды"), ("revelation", "Откровение")
]

def load_state():
    if not os.path.exists("biblebot/state.json"):
        return {"book_index": 0, "chapter": 1}
    with open("biblebot/state.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_state(state):
    with open("biblebot/state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)

async def post_for_state(state, target_chat):
    book_code, book_name = BOOKS[state["book_index"]]
    chapter = state["chapter"]

    verses = await load_chapter(book_code, chapter)
    if not verses:
        return False

    verse_number = await choose_key_verse(book_name, chapter, verses, GEMINI_API_KEY)
    verse_text = next(v["text"] for v in verses if v["verse"] == verse_number)
    thought = await generate_thought(book_name, chapter, verse_number, verse_text, GEMINI_API_KEY)

    message = (
        f"📖✨ {book_name} {chapter}:{verse_number}\n"
        f"_{verse_text}_\n\n"
        f"🌿 Мысль на день\n{thought}\n\n"
        f"🔎 #{book_name} #Глава{chapter} #Стих{verse_number} #СловоНаДень"
    )

    await bot.send_message(target_chat, message, parse_mode="Markdown")
    return True

async def daily_post():
    while True:
        state = load_state()
        book_code, book_name = BOOKS[state["book_index"]]
        chapter = state["chapter"]

        verses = await load_chapter(book_code, chapter)

        if not verses:
            state["book_index"] += 1
            state["chapter"] = 1

            if state["book_index"] >= len(BOOKS):
                await bot.send_message(
                    CHANNEL_ID,
                    "🌅📖 Мы завершили чтение всей Библии. Завтра начинаем заново.",
                    parse_mode="Markdown"
                )
                state["book_index"] = 0
                state["chapter"] = 1

            if BOOKS[state["book_index"]][0] == "matthew":
                await bot.send_message(
                    CHANNEL_ID,
                    "✨📜 Мы начинаем Новый Завет.",
                    parse_mode="Markdown"
                )

            save_state(state)
            await asyncio.sleep(5)
            continue

        await post_for_state(state, CHANNEL_ID)

        state["chapter"] += 1
        save_state(state)

        await asyncio.sleep(86400)

@dp.message_handler(commands=["today"])
async def today_handler(message: types.Message):
    state = load_state()
    await post_for_state(state, message.chat.id)

async def main():
    asyncio.create_task(daily_post())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
