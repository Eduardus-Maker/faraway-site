import asyncio
import os
import random
import string
import aiohttp
import time
import datetime

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramNetworkError  # ДОБАВЛЕНО для отлова ошибок сети

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession

# ================= НАСТРОЙКИ =================
proxy_from_env = os.getenv('PROXY_URL') 
proxy_url = "http://127.0.0.1:10809"
session = AiohttpSession(proxy="http://127.0.0.1:10809")
BOT_TOKEN = "8705394880:AAFrwqmqAiLup3TSicNhuYzv2-2vEOX1s1w"
WORKER_URL = "https://azfw26-api.eduardusmaker.workers.dev"
BOT_SECRET = "bot_secret_connect_2281007"
ADMIN_PANEL_URL = "https://arizona-faraway.tech/admin.html" # Если не работает без ВПН, смени домен!
SUPER_ADMIN_ID = 1564316187 

bot = Bot(
    token=BOT_TOKEN,
    session=session,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()

# ================= API ХЕЛПЕРЫ =================
async def api_request(method: str, path: str, data: dict = None):
    headers = {"Authorization": f"Bearer {BOT_SECRET}", "Content-Type": "application/json"}
    try:
        async with aiohttp.ClientSession() as session:
            url = f"{WORKER_URL}{path}"
            async with session.request(method, url, json=data, headers=headers, timeout=10) as resp:
                if resp.status == 404: return None
                if resp.status >= 400:
                    text = await resp.text()
                    print(f"[API ERROR] {resp.status}: {text}")
                    return None
                return await resp.json()
    except Exception as e:
        print(f"[NETWORK ERROR] {e}")
        return None

async def get_user(tg_id):
    return await api_request("GET", f"/api/bot/user/{tg_id}")

async def save_user(data):
    return await api_request("POST", "/api/bot/user", data)

async def check_perm(tg_id):
    if tg_id == SUPER_ADMIN_ID:
        return True
    user = await get_user(tg_id)
    if not user:
        return False
    role = int(user.get("role", 0))
    if role >= 2: # Админ и основатель
        return True
    return False

def gen_login_code():
    return "azfw_" + ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))

def gen_admin_code():
    return str(random.randint(1000, 9999))

# ДОБАВЛЕНО: Функция генерации пароля, которой не хватало
def gen_password():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=8))

# ================= КОМАНДЫ =================

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user = await get_user(message.from_user.id)
    
    if message.from_user.id == SUPER_ADMIN_ID or (user and int(user.get("role", 0)) > 0):
        await message.answer(
            f"👋 Привет, <b>{message.from_user.first_name}</b>!\n\n"
            f"У тебя есть доступ к управлению.\n"
            f"Используй /profile для входа или /help для списка команд."
        )
    else:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📩 Запросить доступ", callback_data="request_access")]
        ])
        await message.answer(
            "⛔ У вас нет доступа к этому боту.\n\n"
            "Нажмите кнопку ниже, чтобы отправить заявку основателям. "
            "В заявке автоматически придет ваш ID и имя.",
            reply_markup=kb
        )

async def set_commands(bot: Bot):
    commands = [
        BotCommand(command="start", description="Регистрация и профиль"),
        BotCommand(command="profile", description="Мой профиль"),
        BotCommand(command="login", description="Код для входа в админку"),
        BotCommand(command="admin_list", description="Список админов (только super)"),
        BotCommand(command="admin_add", description="Добавить админа"),
        BotCommand(command="admin_remove", description="Удалить админа"),
        BotCommand(command="sync_github", description="Синхронизировать GitHub"),
        BotCommand(command="ping", description="Отладка связи с сервером"),
        BotCommand(command="help", description="Справка"),
        BotCommand(command="setversion", description="Изменить версию бота")
    ]
    await bot.set_my_commands(commands)

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    text = (
        "📚 <b>Список доступных команд:</b>\n\n"
        "🔹 <b>Основные:</b>\n"
        "/start — Перезапуск бота\n"
        "/profile — Твой профиль и данные\n"
        "/login — Получить логин и пароль для админки\n"
        "/help — Это сообщение\n\n"
        
        "🛠 <b>Управление сайтом:</b>\n"
        "/setversion <code>&lt;версия&gt;</code> — Сменить версию сайта\n"
        "/sync_github — Обновить базу обновлений\n"
        "/status — Проверить связь с сервером\n"
        "/ping — Подробная отладка (сеть/сервер)\n\n"
        
        "👥 <b>Администрирование:</b>\n"
        "/admin_list — Список всех админов\n"
        "/admin_add <code>&lt;ID&gt;</code> — Выдать админку\n"
        "/admin_remove <code>&lt;ID&gt;</code> — Забрать админку\n"
        "/setadmin <code>&lt;ID&gt; &lt;0-3&gt;</code> — Выдать роль (0-снять, 1-хелпер, 2-админ, 3-основатель)\n\n"
        
        "🔐 <b>Безопасность:</b>\n"
        "/setpass <code>&lt;пароль&gt;</code> — Сменить пароль\n"
        "/regen — Сгенерировать новые логин и код\n"
        "/logout — Сбросить все сессии на сайте"
    )
    await message.answer(text)

@dp.callback_query(F.data == "request_access")
async def cb_request_access(callback: types.CallbackQuery):
    admins = await api_request("GET", "/api/bot/admins") or []
    if not admins:
        admins = [{"tg_id": SUPER_ADMIN_ID, "role": 3}]

    for admin in admins:
        if int(admin.get("role", 0)) >= 3:
            text = (
                f"🔔 <b>Запрос доступа!</b>\n\n"
                f"👤 Юзер: {callback.from_user.first_name} {callback.from_user.last_name or ''}\n"
                f"🆔 ID: <code>{callback.from_user.id}</code>\n"
                f"🔗 Юзернейм: @{callback.from_user.username or 'нет'}\n\n"
                f"Чтобы выдать доступ (1 - хелпер, 2 - админ), введи:\n"
                f"<code>/setadmin {callback.from_user.id} 1</code>"
            )
            try: await bot.send_message(admin["tg_id"], text)
            except: pass

    await callback.message.edit_text("✅ Заявка отправлена! Ожидайте решения.")
    await callback.answer()

@dp.message(Command("profile"))
async def cmd_profile(message: types.Message):
    user = await get_user(message.from_user.id)
    if not user and message.from_user.id != SUPER_ADMIN_ID:
        await message.answer("⛔ У вас нет профиля. Запросите доступ через /start.")
        return

    role = int(user.get("role", 3)) if user else 3
    role_names = {1: "🛠 Хелпер", 2: "🛡 Админ", 3: "👑 Основатель"}
    
    text = (
        f"👤 <b>Твой профиль</b>\n\n"
        f"ID: <code>{message.from_user.id}</code>\n"
        f"Роль: <b>{role_names.get(role, 'Основатель')}</b>\n\n"
    )
    
    if user:
        text += f"🔑 Логин: <code>{user.get('login_code', '—')}</code>\n"
        text += f"🔢 Админ-код: <code>{user.get('admin_code', '—')}</code>\n"
        text += f"🔒 Пароль: <tg-spoiler>{'*' * len(user.get('password', '')) if user.get('password') else 'НЕ УСТАНОВЛЕН'}</tg-spoiler>\n\n"
        
    text += f"🔗 <a href='{ADMIN_PANEL_URL}'>Войти в админ-панель</a>\n\n"
    text += f"⚠️ <i>Если сайт не открывается без ВПН, это блокировка провайдера. К сожалению мы не имеем никакого рычага «давления» на это</i>"
    await message.answer(text)

@dp.message(Command("logout"))
async def cmd_logout(message: types.Message):
    user = await get_user(message.from_user.id)
    if not user and message.from_user.id != SUPER_ADMIN_ID:
        return
    
    # Меняем пароль на рандомный, чтобы сбросить все сессии на сайте
    new_pass = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
    await save_user({"tg_id": message.from_user.id, "password": new_pass})
    
    await message.answer(
        "✅ <b>Все сессии на сайте сброшены!</b>\n\n"
        "Старые браузеры и устройства больше не имеют доступа.\n"
        f"Ваш новый временный пароль: <tg-spoiler>{new_pass}</tg-spoiler>\n"
        "Смените его через /setpass или в админке."
    )

@dp.message(Command("ping"))
async def cmd_ping(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("Братан, нет прав.")
    
    msg = await message.answer("⏳ Замеряю пинг до Cloudflare Worker...")
    start_time = time.time() # Теперь time импортирован и работает
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{WORKER_URL}/api/site", timeout=5) as resp:
                latency = (time.time() - start_time) * 1000
                text = await resp.text()
                
                await msg.edit_text(
                    f"🏓 <b>Понг! Подробная отладка:</b>\n\n"
                    f"⏱ Пинг: <code>{latency:.0f} ms</code>\n"
                    f"📡 HTTP Статус: <code>{resp.status}</code>\n"
                    f"📄 Ответ сервера:\n<code>{text[:150]}...</code>\n"
                    f"🤖 Telegram API: <code>OK</code>"
                )
    except asyncio.TimeoutError:
        await msg.edit_text("❌ <b>Превышено время ожидания (Timeout 5s)</b>")
    except Exception as e:
        await msg.edit_text(f"❌ <b>Ошибка сети:</b>\n<code>{e}</code>")

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    # ИСПРАВЛЕНО: Убран лишний аргумент "stats"
    if not await check_perm(message.from_user.id): return await message.answer("Братан, нет прав.")
    
    admins = await api_request("GET", "/api/bot/admins") or []
    await message.answer(
        f"📊 <b>Статистика</b>\n\n"
        f"Админов/Основателей: {len(admins)}\n"
        f"Версия: 3.0 (Secure)\n"
        f"Статус: 🟢 Работает"
    )

@dp.message(Command("setpass"))
async def cmd_setpass(message: types.Message):
    user = await get_user(message.from_user.id)
    if not user and message.from_user.id != SUPER_ADMIN_ID:
        return await message.answer("⛔ Нет доступа.")

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        return await message.answer("⚠️ Используй: <code>/setpass ТвойНовыйПароль</code>")

    new_pass = args[1].strip()
    if len(new_pass) < 4:
        return await message.answer("⚠️ Пароль должен быть минимум 4 символа.")

    await save_user({"tg_id": message.from_user.id, "password": new_pass})
    await message.answer("✅ Пароль успешно изменён! Старые сессии на сайте сброшены.")

@dp.message(Command("regen"))
async def cmd_regen(message: types.Message):
    user = await get_user(message.from_user.id)
    if not user and message.from_user.id != SUPER_ADMIN_ID:
        return await message.answer("⛔ Нет доступа.")

    new_login = gen_login_code()
    new_code = gen_admin_code()
    
    # Воркер сам удалит старый логин из базы при обновлении!
    await save_user({
        "tg_id": message.from_user.id,
        "login_code": new_login,
        "admin_code": new_code
    })
    
    await message.answer(
        f"♻️ <b>Данные обновлены!</b>\n\n"
        f"Новый логин: <code>{new_login}</code>\n"
        f"Новый код: <code>{new_code}</code>\n\n"
        f"Старые данные удалены из базы. Проверь /profile."
    )

@dp.message(Command("status"))
async def cmd_status(message: types.Message):
    res = await api_request("GET", "/api/site")
    if res is not None:
        await message.answer(f"🟢 Связь с сервером (Cloudflare) отличная.\nОтвет: <code>{res}</code>")
    else:
        await message.answer("🔴 <b>Сервер недоступен!</b>\nПроверьте настройки Worker'а или VPN.")

@dp.message(Command("admin_list"))
async def cmd_admin_list(message: types.Message):
    admin = await get_user(message.from_user.id)
    if message.from_user.id != SUPER_ADMIN_ID and (not admin or int(admin.get("role", 0)) < 3):
        return await message.answer("⛔ Только основатель может смотреть список.")

    admins = await api_request("GET", "/api/bot/admins") or []
    if not admins:
        return await message.answer("Список пуст.")
    
    text = "👥 <b>Список администраторов</b>\n\n"
    for a in admins:
        role_str = {1: "Хелпер", 2: "Админ", 3: "Основатель"}.get(int(a.get('role', 0)), "Неизвестно")
        text += f"ID: <code>{a['tg_id']}</code> — {role_str}\n"
    await message.answer(text)

@dp.message(Command("setversion"))
async def cmd_setversion(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("⛔ Нет прав.")
    
    args = message.text.split(maxsplit=1)
    if len(args) < 2: 
        return await message.answer("⚠️ Используй: <code>/setversion 1.0.5</code>")
    
    ver = args[1].strip()
    res = await api_request("POST", "/api/bot/site", {"version": ver})
    
    if res and res.get("ok"):
        await message.answer(f"✅ Версия сайта успешно обновлена на <b>v{ver}</b>!\nВсе посетители увидят её через пару секунд.")
    else:
        await message.answer("❌ Ошибка обновления версии. Проверь воркер.")

@dp.message(Command("login"))
async def cmd_login(message: types.Message):
    user = await get_user(message.from_user.id)
    if not user and message.from_user.id != SUPER_ADMIN_ID:
        return await message.answer("⛔ Нет доступа.")
        
    if not user.get("password"):
        new_pass = gen_password() # Теперь функция существует
        await save_user({"tg_id": message.from_user.id, "password": new_pass})
        user["password"] = new_pass

    await message.answer(
        f"🔐 <b>Данные для входа в админ-панель:</b>\n\n"
        f"🔗 Ссылка: {ADMIN_PANEL_URL}\n"
        f"🔑 Логин: <code>{user.get('login_code')}</code>\n"
        f"🔒 Пароль: <tg-spoiler>{user.get('password')}</tg-spoiler>\n"
        f"🔢 Админ-код: <code>{user.get('admin_code')}</code>\n\n"
        f"⚠️ Никому не передавай эти данные."
    )

@dp.message(Command("sync_github"))
async def cmd_sync_github(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("Братан, нет прав.")
    
    msg = await message.answer("🔄 Запуск синхронизации GitHub...")
    res = await api_request("POST", "/api/bot/sync-github")
    
    if res and res.get("ok"):
        await msg.edit_text(f"✅ <b>GitHub синхронизирован!</b>\nОбновлений в индексе: {res.get('count', 0)}")
    else:
        # Если ошибка, показываем её
        err_text = res.get("error") if res else "Сервер не ответил (Timeout)"
        await msg.edit_text(f"❌ <b>Ошибка синхронизации:</b>\n<code>{err_text}</code>\n\n<i>Проверь настройки GITHUB_REPO в Cloudflare.</i>")

@dp.message(Command("news"))
async def cmd_news(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("Братан, нет прав.")
    
    args = message.text.split(maxsplit=1)
    if len(args) < 2: 
        return await message.answer("⚠️ Используй: <code>/news Текст новости</code>")
    
    text = args[1].strip()
    # Отправляем на воркер
    res = await api_request("POST", "/api/admin/news", {
        "title": "Новость от админа", 
        "text": text, 
        "date": datetime.datetime.now().strftime("%Y-%m-%d") # Теперь datetime импортирован
    })
    
    if res and res.get("ok"):
        await message.answer("✅ <b>Новость добавлена на сайт!</b>")
    else:
        await message.answer("❌ Ошибка добавления новости.")

@dp.message(Command("admin_add"))
async def cmd_admin_add(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("⛔ Нет прав.")
    
    args = message.text.split()
    if len(args) < 2: return await message.answer("⚠️ Используй: <code>/admin_add 123456789</code>")
    
    try: target_id = int(args[1])
    except: return await message.answer("⚠️ Неверный ID.")

    user = await get_user(target_id) or {}
    login_code = user.get("login_code", gen_login_code())
    admin_code = user.get("admin_code", gen_admin_code())
    password = user.get("password", gen_password())
    
    await save_user({
        "tg_id": target_id, "role": 2, 
        "login_code": login_code, "admin_code": admin_code, "password": password
    })
    
    await message.answer(f"✅ Пользователю <code>{target_id}</code> выдан Админ.")
    try:
        await bot.send_message(target_id, f"🎉 Тебе выдан доступ!\n\n🔑 Логин: <code>{login_code}</code>\n🔒 Пароль: <code>{password}</code>\n🔢 Код: <code>{admin_code}</code>\n\nСсылка: {ADMIN_PANEL_URL}")
    except: pass

@dp.message(Command("admin_remove"))
async def cmd_admin_remove(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("⛔ Нет прав.")
    
    args = message.text.split()
    if len(args) < 2: return await message.answer("⚠️ Используй: <code>/admin_remove 123456789</code>")
    
    try: target_id = int(args[1])
    except: return await message.answer("⚠️ Неверный ID.")
    
    await save_user({"tg_id": target_id, "role": 0})
    await message.answer(f"✅ У пользователя <code>{target_id}</code> забран доступ.")

@dp.message(Command("setadmin"))
async def cmd_setadmin(message: types.Message):
    if not await check_perm(message.from_user.id): return await message.answer("⛔ Нет прав.")
    
    args = message.text.split()
    if len(args) != 3: return await message.answer("⚠️ Используй: <code>/setadmin &lt;id&gt; &lt;0-3&gt;</code>")

    try:
        target_id = int(args[1])
        role = int(args[2])
        if role < 0 or role > 3: raise ValueError
    except:
        return await message.answer("⚠️ Неверный формат. Роль от 0 до 3.")

    if role == 0:
        await save_user({"tg_id": target_id, "role": 0})
        return await message.answer(f"✅ У пользователя {target_id} забран доступ.")

    target_user = await get_user(target_id) or {}
    login_code = target_user.get("login_code", gen_login_code())
    admin_code = target_user.get("admin_code", gen_admin_code())
    password = target_user.get("password", gen_password())
    
    await save_user({
        "tg_id": target_id, "role": role,
        "login_code": login_code, "admin_code": admin_code, "password": password
    })

    await message.answer(f"✅ Пользователю <code>{target_id}</code> выдан уровень <b>{role}</b>.")

@dp.callback_query(F.data == "request_access")
async def cb_request_access(callback: types.CallbackQuery):
    admins = await api_request("GET", "/api/bot/admins") or []
    if not admins: admins = [{"tg_id": SUPER_ADMIN_ID, "role": 3}]

    for admin in admins:
        if int(admin.get("role", 0)) >= 3:
            text = (
                f"🔔 <b>Запрос доступа!</b>\n\n"
                f"👤 Юзер: {callback.from_user.first_name}\n"
                f"🆔 ID: <code>{callback.from_user.id}</code>\n\n"
                f"<code>/admin_add {callback.from_user.id}</code>"
            )
            try: await bot.send_message(admin["tg_id"], text)
            except: pass

    await callback.message.edit_text("✅ Заявка отправлена!")
    await callback.answer()

# ================= ЗАПУСК И ЗАЩИТА ОТ ПАДЕНИЙ =================
async def main():
    await set_commands(bot)
    print("Бот запущен...")
    
    # БЕСКОНЕЧНЫЙ ЦИКЛ: Если ПК уйдет в сон или сеть упадет, бот не выключится, а будет ждать
    while True:
        try:
            await dp.start_polling(bot)
        except TelegramNetworkError as e:
            print(f"[СЕТЬ] Потеряно соединение: {e}. Ждем 5 секунд и переподключаемся...")
            await asyncio.sleep(5)
        except Exception as e:
            print(f"[ОШИБКА] {e}. Перезапуск через 10 секунд...")
            await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(main())