import asyncio
import logging
import sqlite3
import random
import string
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode

# ============= KONFIGURATSIYA =============
BOT_TOKEN = "8938699618:AAHUyzjWJXKFG3z8wegXf_VGjL8yhzu3RCc"
ADMIN_ID = 6515888800  # Admin Telegram ID

# ============= LOGGING =============
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============= BOT VA DISPATCHER =============
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ============= DATABASE =============
def init_db():
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    
    # Kinolar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            genre TEXT,
            year INTEGER,
            rating REAL,
            movie_code TEXT UNIQUE NOT NULL,
            file_id TEXT,
            type TEXT DEFAULT 'kino',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Seriallar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS series (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            season INTEGER,
            episode INTEGER,
            description TEXT,
            movie_code TEXT UNIQUE NOT NULL,
            file_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Foydalanuvchilar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

# ============= STATES =============
class MovieStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_genre = State()
    waiting_for_year = State()
    waiting_for_rating = State()
    waiting_for_code = State()
    waiting_for_file = State()
    waiting_for_season = State()
    waiting_for_episode = State()
    waiting_for_delete_code = State()
    waiting_for_search = State()

# ============= KEYBOARDS =============
def main_keyboard():
    """Asosiy menyu"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎬 Kinolar", callback_data="movies"),
            InlineKeyboardButton(text="📺 Seriallar", callback_data="series")
        ],
        [
            InlineKeyboardButton(text="🔍 Qidirish", callback_data="search"),
            InlineKeyboardButton(text="🎫 Kod bo'yicha", callback_data="by_code")
        ],
        [
            InlineKeyboardButton(text="⚙️ Admin panel", callback_data="admin_panel")
        ]
    ])
    return keyboard

def admin_keyboard():
    """Admin panel keyboard"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="➕ Kino qo'shish", callback_data="add_movie"),
            InlineKeyboardButton(text="📺 Serial qo'shish", callback_data="add_series")
        ],
        [
            InlineKeyboardButton(text="🗑 Kino o'chirish", callback_data="delete_movie"),
            InlineKeyboardButton(text="📊 Statistika", callback_data="stats")
        ],
        [
            InlineKeyboardButton(text="📋 Barcha kinolar", callback_data="list_movies"),
            InlineKeyboardButton(text="🏠 Asosiy", callback_data="back_to_main")
        ]
    ])
    return keyboard

def back_button():
    """Orqaga tugmasi"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_main")]
    ])

# ============= FUNKSIYALAR =============
def generate_code():
    """Kino kodi yaratish (6 xonali)"""
    letters = ''.join(random.choices(string.ascii_uppercase, k=3))
    digits = ''.join(random.choices(string.digits, k=3))
    return f"{letters}{digits}"

def add_user(user_id, username, first_name):
    """Foydalanuvchi qo'shish"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO users (user_id, username, first_name)
        VALUES (?, ?, ?)
    ''', (user_id, username, first_name))
    conn.commit()
    conn.close()

def add_movie(title, description, genre, year, rating, code, file_id):
    """Kino qo'shish"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO movies (title, description, genre, year, rating, movie_code, file_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (title, description, genre, year, rating, code, file_id))
    conn.commit()
    conn.close()

def add_series(title, season, episode, description, code, file_id):
    """Serial qo'shish"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO series (title, season, episode, description, movie_code, file_id)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (title, season, episode, description, code, file_id))
    conn.commit()
    conn.close()

def get_movies(limit=10):
    """Kinolar ro'yxati"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT title, movie_code, description, year, rating 
        FROM movies ORDER BY created_at DESC LIMIT ?
    ''', (limit,))
    movies = cursor.fetchall()
    conn.close()
    return movies

def get_series(limit=10):
    """Seriallar ro'yxati"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT title, movie_code, season, episode, description 
        FROM series ORDER BY created_at DESC LIMIT ?
    ''', (limit,))
    series = cursor.fetchall()
    conn.close()
    return series

def search_movies(query):
    """Qidiruv"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT title, movie_code, year, rating, type 
        FROM movies 
        WHERE title LIKE ? OR description LIKE ?
        LIMIT 10
    ''', (f'%{query}%', f'%{query}%'))
    movies = cursor.fetchall()
    
    cursor.execute('''
        SELECT title, movie_code, season, episode 
        FROM series 
        WHERE title LIKE ? OR description LIKE ?
        LIMIT 10
    ''', (f'%{query}%', f'%{query}%'))
    series = cursor.fetchall()
    
    conn.close()
    return movies, series

def get_movie_by_code(code):
    """Kod bo'yicha kino topish"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT title, description, year, rating, file_id 
        FROM movies WHERE movie_code=?
    ''', (code,))
    movie = cursor.fetchone()
    
    if not movie:
        cursor.execute('''
            SELECT title, season, episode, description, file_id 
            FROM series WHERE movie_code=?
        ''', (code,))
        series = cursor.fetchone()
        conn.close()
        return ('series', series) if series else None
    
    conn.close()
    return ('movie', movie)

def delete_by_code(code):
    """Kino o'chirish"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM movies WHERE movie_code=?', (code,))
    deleted = cursor.rowcount
    
    if deleted == 0:
        cursor.execute('DELETE FROM series WHERE movie_code=?', (code,))
        deleted = cursor.rowcount
    
    conn.commit()
    conn.close()
    return deleted > 0

def get_stats():
    """Statistika"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) FROM movies')
    movies = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM series')
    series = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM users')
    users = cursor.fetchone()[0]
    
    conn.close()
    return movies, series, users

def get_all_movies():
    """Barcha kinolar (admin uchun)"""
    conn = sqlite3.connect('movies.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT title, movie_code, year FROM movies ORDER BY created_at DESC')
    movies = cursor.fetchall()
    
    cursor.execute('SELECT title, movie_code, season, episode FROM series ORDER BY created_at DESC')
    series = cursor.fetchall()
    
    conn.close()
    return movies, series

# ============= BOT HANDLERS =============

@dp.message(Command("start"))
async def start_command(message: types.Message):
    """Start komandasi"""
    user_id = message.from_user.id
    username = message.from_user.username or "None"
    first_name = message.from_user.first_name or "User"
    
    add_user(user_id, username, first_name)
    
    welcome = f"""
🎬 <b>Assalomu alaykum, {first_name}!</b>

Bu bot kinolar va seriallar uchun mo'ljallangan.

📌 <b>Imkoniyatlar:</b>
• 🎥 Kinolar va seriallar bazasi
• 🔍 Nom orqali qidirish
• 🎫 Maxsus kod orqali topish
• ⚙️ Admin panel

Quyidagi menyudan foydalaning:
"""
    await message.answer(welcome, reply_markup=main_keyboard(), parse_mode=ParseMode.HTML)

@dp.message(Command("admin"))
async def admin_command(message: types.Message):
    """Admin komandasi"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz!")
        return
    await message.answer("⚙️ <b>Admin panel</b>", reply_markup=admin_keyboard(), parse_mode=ParseMode.HTML)

# ============= CALLBACK QUERY HANDLERS =============

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery):
    """Asosiy menyuga qaytish"""
    await callback.message.edit_text(
        "🏠 <b>Asosiy menyu</b>\n\nQuyidagi amallarni bajaring:",
        reply_markup=main_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.callback_query(F.data == "admin_panel")
async def admin_panel(callback: types.CallbackQuery):
    """Admin panel"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    
    await callback.message.edit_text(
        "⚙️ <b>Admin panel</b>\n\nQuyidagi amallarni bajaring:",
        reply_markup=admin_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

@dp.callback_query(F.data == "movies")
async def show_movies(callback: types.CallbackQuery):
    """Kinolar ro'yxati"""
    movies = get_movies(10)
    
    if not movies:
        await callback.message.edit_text("📭 Hozircha kinolar mavjud emas.", reply_markup=back_button())
        await callback.answer()
        return
    
    text = "🎬 <b>Kinolar ro'yxati:</b>\n\n"
    for movie in movies:
        text += f"📌 <b>{movie[0]}</b>\n"
        text += f"   🎫 Kod: <code>{movie[1]}</code>\n"
        text += f"   📅 Yil: {movie[3]} | ⭐ {movie[4]}\n"
        text += f"   📝 {movie[2][:50] if movie[2] else '...'}...\n\n"
    
    await callback.message.edit_text(text, reply_markup=back_button(), parse_mode=ParseMode.HTML)
    await callback.answer()

@dp.callback_query(F.data == "series")
async def show_series(callback: types.CallbackQuery):
    """Seriallar ro'yxati"""
    series = get_series(10)
    
    if not series:
        await callback.message.edit_text("📭 Hozircha seriallar mavjud emas.", reply_markup=back_button())
        await callback.answer()
        return
    
    text = "📺 <b>Seriallar ro'yxati:</b>\n\n"
    for s in series:
        text += f"📌 <b>{s[0]}</b>\n"
        text += f"   🎫 Kod: <code>{s[1]}</code>\n"
        text += f"   📅 {s[2]}-mavsum, {s[3]}-qism\n"
        text += f"   📝 {s[4][:50] if s[4] else '...'}...\n\n"
    
    await callback.message.edit_text(text, reply_markup=back_button(), parse_mode=ParseMode.HTML)
    await callback.answer()

@dp.callback_query(F.data == "search")
async def search_prompt(callback: types.CallbackQuery, state: FSMContext):
    """Qidirish so'rovi"""
    await callback.message.edit_text(
        "🔍 <b>Qidirish</b>\n\nKino yoki serial nomini yozing:",
        reply_markup=back_button(),
        parse_mode=ParseMode.HTML
    )
    await state.set_state(MovieStates.waiting_for_search)
    await callback.answer()

@dp.message(MovieStates.waiting_for_search)
async def process_search(message: types.Message, state: FSMContext):
    """Qidiruv natijalari"""
    query = message.text.strip()
    movies, series = search_movies(query)
    
    if not movies and not series:
        await message.answer(f"❌ '{query}' bo'yicha hech narsa topilmadi.")
        await state.clear()
        return
    
    text = f"🔍 <b>Qidiruv natijalari: '{query}'</b>\n\n"
    
    if movies:
        text += "🎬 <b>Kinolar:</b>\n"
        for m in movies:
            text += f"• {m[0]} - <code>{m[1]}</code> ({m[2]})\n"
        text += "\n"
    
    if series:
        text += "📺 <b>Seriallar:</b>\n"
        for s in series:
            text += f"• {s[0]} - <code>{s[1]}</code> ({s[2]}-mavsum, {s[3]}-qism)\n"
    
    await message.answer(text, reply_markup=back_button(), parse_mode=ParseMode.HTML)
    await state.clear()

@dp.callback_query(F.data == "by_code")
async def by_code_prompt(callback: types.CallbackQuery, state: FSMContext):
    """Kod bo'yicha qidirish"""
    await callback.message.edit_text(
        "🎫 <b>Kod bo'yicha kino topish</b>\n\nKodni kiriting (masalan: ABC123):",
        reply_markup=back_button(),
        parse_mode=ParseMode.HTML
    )
    await state.set_state(MovieStates.waiting_for_code)
    await callback.answer()

@dp.message(MovieStates.waiting_for_code)
async def process_code_search(message: types.Message, state: FSMContext):
    """Kod bo'yicha natija"""
    code = message.text.strip().upper()
    result = get_movie_by_code(code)
    
    if not result:
        await message.answer(f"❌ '{code}' kodli kino topilmadi.")
        await state.clear()
        return
    
    data_type, data = result
    
    if data_type == 'movie':
        text = f"🎬 <b>{data[0]}</b>\n\n"
        text += f"📝 {data[1]}\n\n" if data[1] else ""
        text += f"📅 Yil: {data[2]}\n"
        text += f"⭐ Reyting: {data[3]}\n"
        text += f"🎫 Kod: <code>{code}</code>"
        
        if data[4]:
            await message.answer_video(data[4], caption=text, parse_mode=ParseMode.HTML)
        else:
            await message.answer(text, parse_mode=ParseMode.HTML)
    else:
        text = f"📺 <b>{data[0]}</b>\n\n"
        text += f"📅 {data[1]}-mavsum, {data[2]}-qism\n"
        text += f"📝 {data[3]}\n\n" if data[3] else ""
        text += f"🎫 Kod: <code>{code}</code>"
        
        if data[4]:
            await message.answer_video(data[4], caption=text, parse_mode=ParseMode.HTML)
        else:
            await message.answer(text, parse_mode=ParseMode.HTML)
    
    await state.clear()

# ============= ADMIN: KINO QO'SHISH =============

@dp.callback_query(F.data == "add_movie")
async def add_movie_start(callback: types.CallbackQuery, state: FSMContext):
    """Kino qo'shish - nom"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    
    await callback.message.edit_text(
        "➕ <b>Yangi kino qo'shish</b>\n\nKino nomini kiriting:",
        parse_mode=ParseMode.HTML
    )
    await state.set_state(MovieStates.waiting_for_title)
    await callback.answer()

@dp.message(MovieStates.waiting_for_title)
async def get_movie_title(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("📝 Kinoning tavsifini kiriting:")
    await state.set_state(MovieStates.waiting_for_description)

@dp.message(MovieStates.waiting_for_description)
async def get_movie_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("🎭 Janrini kiriting (masalan: Dram, Komediya, Fantastika):")
    await state.set_state(MovieStates.waiting_for_genre)

@dp.message(MovieStates.waiting_for_genre)
async def get_movie_genre(message: types.Message, state: FSMContext):
    await state.update_data(genre=message.text)
    await message.answer("📅 Chiqarilgan yilini kiriting (masalan: 2024):")
    await state.set_state(MovieStates.waiting_for_year)

@dp.message(MovieStates.waiting_for_year)
async def get_movie_year(message: types.Message, state: FSMContext):
    try:
        year = int(message.text)
        await state.update_data(year=year)
        await message.answer("⭐ Reytingni kiriting (1-10 oralig'ida):")
        await state.set_state(MovieStates.waiting_for_rating)
    except ValueError:
        await message.answer("❌ Iltimos, to'g'ri yil kiriting (masalan: 2024):")

@dp.message(MovieStates.waiting_for_rating)
async def get_movie_rating(message: types.Message, state: FSMContext):
    try:
        rating = float(message.text)
        if 0 <= rating <= 10:
            await state.update_data(rating=rating)
            await message.answer("🎬 Kino faylini yuboring (video):")
            await state.set_state(MovieStates.waiting_for_file)
        else:
            await message.answer("❌ Reyting 0 dan 10 gacha bo'lishi kerak.")
    except ValueError:
        await message.answer("❌ Iltimos, to'g'ri reyting kiriting (masalan: 8.5):")

@dp.message(MovieStates.waiting_for_file, F.video)
async def get_movie_file(message: types.Message, state: FSMContext):
    file_id = message.video.file_id
    data = await state.get_data()
    
    code = generate_code()
    add_movie(
        data['title'],
        data['description'],
        data['genre'],
        data['year'],
        data['rating'],
        code,
        file_id
    )
    
    await message.answer(
        f"✅ <b>Kino muvaffaqiyatli qo'shildi!</b>\n\n"
        f"📌 Nomi: {data['title']}\n"
        f"🎫 Kod: <code>{code}</code>\n"
        f"📅 Yil: {data['year']}\n"
        f"⭐ Reyting: {data['rating']}\n\n"
        f"⚠️ Kodni eslab qoling!",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_keyboard()
    )
    await state.clear()

# ============= ADMIN: SERIAL QO'SHISH =============

@dp.callback_query(F.data == "add_series")
async def add_series_start(callback: types.CallbackQuery, state: FSMContext):
    """Serial qo'shish - nom"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    
    await callback.message.edit_text(
        "📺 <b>Yangi serial qo'shish</b>\n\nSerial nomini kiriting:",
        parse_mode=ParseMode.HTML
    )
    await state.set_state(MovieStates.waiting_for_title)
    await callback.answer()

@dp.message(MovieStates.waiting_for_title)
async def get_series_title(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("📝 Serial tavsifini kiriting:")
    await state.set_state(MovieStates.waiting_for_description)

@dp.message(MovieStates.waiting_for_description)
async def get_series_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("📅 Mavsum raqamini kiriting:")
    await state.set_state(MovieStates.waiting_for_season)

@dp.message(MovieStates.waiting_for_season)
async def get_series_season(message: types.Message, state: FSMContext):
    try:
        season = int(message.text)
        await state.update_data(season=season)
        await message.answer("📅 Qism raqamini kiriting:")
        await state.set_state(MovieStates.waiting_for_episode)
    except ValueError:
        await message.answer("❌ Iltimos, to'g'ri raqam kiriting:")

@dp.message(MovieStates.waiting_for_episode)
async def get_series_episode(message: types.Message, state: FSMContext):
    try:
        episode = int(message.text)
        await state.update_data(episode=episode)
        await message.answer("🎬 Serial faylini yuboring (video):")
        await state.set_state(MovieStates.waiting_for_file)
    except ValueError:
        await message.answer("❌ Iltimos, to'g'ri raqam kiriting:")

@dp.message(MovieStates.waiting_for_file, F.video)
async def get_series_file(message: types.Message, state: FSMContext):
    file_id = message.video.file_id
    data = await state.get_data()
    
    code = generate_code()
    add_series(
        data['title'],
        data['season'],
        data['episode'],
        data['description'],
        code,
        file_id
    )
    
    await message.answer(
        f"✅ <b>Serial muvaffaqiyatli qo'shildi!</b>\n\n"
        f"📌 Nomi: {data['title']}\n"
        f"🎫 Kod: <code>{code}</code>\n"
        f"📅 {data['season']}-mavsum, {data['episode']}-qism\n\n"
        f"⚠️ Kodni eslab qoling!",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_keyboard()
    )
    await state.clear()

# ============= ADMIN: KINO O'CHIRISH =============

@dp.callback_query(F.data == "delete_movie")
async def delete_movie_start(callback: types.CallbackQuery, state: FSMContext):
    """Kino o'chirish - kod"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    
    await callback.message.edit_text(
        "🗑 <b>Kino o'chirish</b>\n\nO'chirmoqchi bo'lgan kino kodini kiriting:",
        parse_mode=ParseMode.HTML
    )
    await state.set_state(MovieStates.waiting_for_delete_code)
    await callback.answer()

@dp.message(MovieStates.waiting_for_delete_code)
async def process_delete_movie(message: types.Message, state: FSMContext):
    code = message.text.strip().upper()
    
    if delete_by_code(code):
        await message.answer(f"✅ Kino o'chirildi! Kod: <code>{code}</code>", parse_mode=ParseMode.HTML)
    else:
        await message.answer(f"❌ '{code}' kodli kino topilmadi.")
    
    await state.clear()
    await message.answer("⚙️ Admin panel", reply_markup=admin_keyboard())

# ============= ADMIN: STATISTIKA =============

@dp.callback_query(F.data == "stats")
async def show_stats(callback: types.CallbackQuery):
    """Statistika"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    
    movies, series, users = get_stats()
    
    await callback.message.edit_text(
        f"📊 <b>Bot statistikasi</b>\n\n"
        f"👥 Foydalanuvchilar: {users}\n"
        f"🎬 Kinolar: {movies}\n"
        f"📺 Seriallar: {series}\n"
        f"📦 Jami: {movies + series}",
        reply_markup=admin_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()

# ============= ADMIN: BARCHA KINOLAR =============

@dp.callback_query(F.data == "list_movies")
async def list_all_movies(callback: types.CallbackQuery):
    """Barcha kinolar ro'yxati"""
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    
    movies, series = get_all_movies()
    
    text = "📋 <b>Barcha kinolar va seriallar</b>\n\n"
    
    if movies:
        text += "🎬 <b>Kinolar:</b>\n"
        for m in movies:
            text += f"• {m[0]} - <code>{m[1]}</code> ({m[2]})\n"
        text += "\n"
    
    if series:
        text += "📺 <b>Seriallar:</b>\n"
        for s in series:
            text += f"• {s[0]} - <code>{s[1]}</code> ({s[2]}-mavsum, {s[3]}-qism)\n"
    
    if not movies and not series:
        text = "📭 Hozircha hech narsa yo'q."
    
    await callback.message.edit_text(text, reply_markup=admin_keyboard(), parse_mode=ParseMode.HTML)
    await callback.answer()

# ============= XATOLIKLARNI USHLASH =============
@dp.message()
async def handle_unknown(message: types.Message):
    """Noma'lum xabarlar"""
    await message.answer(
        "❌ Tushunarsiz buyruq. Iltimos, menyudan foydalaning.",
        reply_markup=main_keyboard()
    )

# ============= MAIN =============
async def main():
    print("🤖 Bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

