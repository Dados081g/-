# config.py

# Замените на ваш API-токен, полученный от @BotFather
TELEGRAM_BOT_TOKEN = "8116814156:AAHyT4hVreL2tvDa08fO5hU6dT7-wkDUhA4"

# Ваш Telegram ID (чтобы бот знал, кто админ)
ADMIN_ID = 123456789  # Замените на ваш ID
# database.py

# Пример структуры данных пользователя
# users_db = {
#     user_id: {
#         "balance": int,
#         "spent": int,
#         "keys_bought": int,
#         "banned": bool
#     }
# }

# Пока что будем использовать словарь для имитации базы данных
users_db = {}

def get_user_data(user_id):
    """Получает данные пользователя из БД. Если пользователя нет, создает нового."""
    if user_id not in users_db:
        users_db[user_id] = {
            "balance": 0,
            "spent": 0,
            "keys_bought": 0,
            "banned": False
        }
    return users_db[user_id]

def update_user_data(user_id, key, value):
    """Обновляет данные пользователя в БД."""
    if user_id in users_db:
        users_db[user_id][key] = value
    else:
        # Should not happen if get_user_data is called first
        print(f"Error: User {user_id} not found for update.")

def is_user_banned(user_id):
    """Проверяет, забанен ли пользователь."""
    user_data = get_user_data(user_id)
    return user_data.get("banned", False)

def get_all_users_ids():
    """Возвращает список всех user_id."""
    return list(users_db.keys())

def ban_user(user_id):
    """Банит пользователя."""
    if user_id in users_db:
        users_db[user_id]["banned"] = True
        return True
    return False

def unban_user(user_id):
    """Разбанивает пользователя."""
    if user_id in users_db:
        users_db[user_id]["banned"] = False
        return True
    return False

def get_balance(user_id):
    return get_user_data(user_id).get("balance", 0)

def add_balance(user_id, amount):
    current_balance = get_balance(user_id)
    update_user_data(user_id, "balance", current_balance + amount)

def deduct_balance(user_id, amount):
    current_balance = get_balance(user_id)
    if current_balance >= amount:
        update_user_data(user_id, "balance", current_balance - amount)
        return True
    return False

def add_spent(user_id, amount):
    current_spent = get_user_data(user_id).get("spent", 0)
    update_user_data(user_id, "spent", current_spent + amount)

def increment_keys_bought(user_id):
    current_keys = get_user_data(user_id).get("keys_bought", 0)
    update_user_data(user_id, "keys_bought", current_keys + 1)
# keyboards.py
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def get_main_menu_keyboard():
    """Главное меню."""
    keyboard = [
        [InlineKeyboardButton("🍎 Android", callback_data="android_menu")],
        [InlineKeyboardButton("📱 iOS", callback_data="ios_menu")],
        [InlineKeyboardButton("💻 PC", callback_data="pc_menu")],
        # Возможно, добавить кнопку "Баланс" здесь или в тексте сообщения
    ]
    return InlineKeyboardMarkup(keyboard)

def get_android_menu_keyboard():
    """Меню Android."""
    keyboard = [
        [InlineKeyboardButton("🔥 Zolo", callback_data="zolo_android")],
        [InlineKeyboardButton("💎 Dexo", callback_data="dexo_android")],
        [InlineKeyboardButton("🚀 Zmod", callback_data="zmod")], # Zmod общий, но можем показывать в Android
        [InlineKeyboardButton("👁️ Jarvis", callback_data="jarvis_android")],
        [InlineKeyboardButton("◀️ Назад", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_ios_menu_keyboard():
    """Меню iOS."""
    keyboard = [
        [InlineKeyboardButton("⭐ Star", callback_data="star_ios")],
        [InlineKeyboardButton("👁️ Jarvis", callback_data="jarvis_ios")],
        [InlineKeyboardButton("◀️ Назад", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_pc_menu_keyboard():
    """Меню PC."""
    keyboard = [
        [InlineKeyboardButton("👁️ Jarvis", callback_data="jarvis_pc")],
        [InlineKeyboardButton("◀️ Назад", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

# Клавиатуры для покупки (пример для Zolo 1D)
# Можно сделать более динамичными, если товаров много
def get_purchase_keyboard(item_name, duration, price, platform, item_slug):
    """Клавиатура для подтверждения покупки."""
    callback_data = f"buy_{item_slug}_{duration}_{platform}"
    keyboard = [
        [InlineKeyboardButton(f"✅ Купить за {price} руб", callback_data=callback_data)],
        [InlineKeyboardButton("◀️ Назад", callback_data=f"{item_slug}_menu")], # Возврат в меню товара
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_keyboard(previous_menu_callback):
    """Кнопка назад."""
    keyboard = [
        [InlineKeyboardButton("◀️ Назад", callback_data=previous_menu_callback)],
    ]
    return InlineKeyboardMarkup(keyboard)
# handlers.py
import telegram
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
)
import config
import database
import keyboards

# --- Константы для ConversationHandler ---
STATE_PURCHASE = 0 # Может быть использован для более сложных диалогов покупки

# --- Определения пунктов меню и цен ---
PRODUCTS = {
    "android": {
        "zolo": {
            "name": "🔥 Zolo",
            "slug": "zolo", # Идентификатор для вызова функций
            "items": [
                {"duration": "1D", "price": 169, "name": "Zolo 1D"},
                {"duration": "3D", "price": 399, "name": "Zolo 3D"},
                {"duration": "7D", "price": 799, "name": "Zolo 7D"},
            ]
        },
        "dexo": {
            "name": "💎 Dexo",
            "slug": "dexo",
            "items": [
                {"duration": "1D", "price": 169, "name": "Dexo 1D"},
                {"duration": "3D", "price": 399, "name": "Dexo 3D"},
                {"duration": "7D", "price": 799, "name": "Dexo 7D"},
            ]
        },
        "zmod": { # Zmod может быть и здесь, и в iOS, и PC, но с разными ценами
            "name": "🚀 Zmod",
            "slug": "zmod",
            "items": [
                {"duration": "1D", "price": 149, "name": "Zmod 1D"},
                {"duration": "3D", "price": 349, "name": "Zmod 3D"},
                {"duration": "7D", "price": 599, "name": "Zmod 7D"},
            ]
        },
        "jarvis": {
            "name": "👁️ Jarvis",
            "slug": "jarvis",
            "items": [
                {"duration": "1D", "price": 140, "name": "Jarvis 1D"},
                {"duration": "3D", "price": 300, "name": "Jarvis 3D"},
                {"duration": "7D", "price": 600, "name": "Jarvis 7D"},
            ]
        }
    },
    "ios": {
        "star": {
            "name": "⭐ Star",
            "slug": "star",
            "items": [
                {"duration": "1D", "price": 170, "name": "Star 1D"},
                {"duration": "7D", "price": 699, "name": "Star 7D"},
            ]
        },
        "jarvis": {
            "name": "👁️ Jarvis",
            "slug": "jarvis",
            "items": [
                {"duration": "1D", "price": 200, "name": "Jarvis 1D"},
                {"duration": "7D", "price": 1000, "name": "Jarvis 7D"},
            ]
        }
    },
    "pc": {
        "jarvis": {
            "name": "👁️ Jarvis",
            "slug": "jarvis",
            "items": [
                {"duration": "1D", "price": 140, "name": "Jarvis 1D"},
                {"duration": "7D", "price": 600, "name": "Jarvis 7D"},
            ]
        }
    }
}

# --- Функции для получения ключей (заглушка) ---
def generate_key(product_name, duration, platform):
    """
    Функция-заглушка для генерации ключа.
    В реальном боте здесь будет логика генерации или получения ключа.
    """
    return f"KEY-{product_name.upper()}-{duration}-{platform.upper()}-{random.randint(1000, 9999)}"
import random # Импортируем random для заглушки

# --- Основные команды ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отправляет приветственное сообщение и главное меню."""
    user = update.message.from_user
    user_id = user.id

    if database.is_user_banned(user_id):
        await update.message.reply_text("К сожалению, ваш аккаунт заблокирован.")
        return

    user_data = database.get_user_data(user_id)
    balance = user_data["balance"]
    spent = user_data["spent"]
    keys_bought = user_data["keys_bought"]

    welcome_text = (
        f"👋 *Добро пожаловать, {user.first_name}!*\n\n"
        f"🔑 Количество купленных ключей: `{keys_bought}`\n"
        f"💰 Ваш текущий баланс: `{balance}` руб.\n"
        f"💸 Всего потрачено: `{spent}` руб.\n\n"
        "Выберите категорию для просмотра продуктов:"
    )

    await update.message.reply_text(
        welcome_text,
        reply_markup=keyboards.get_main_menu_keyboard(),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает нажатия на инлайн-кнопки."""
    query = update.callback_query
    await query.answer()  # Отвечаем на callback, чтобы убрать "загрузку" на клиенте

    user_id = query.from_user.id

    if database.is_user_banned(user_id):
        await query.edit_message_text("К сожалению, ваш аккаунт заблокирован.")
        return

    data = query.data

    if data == "main_menu":
        await show_main_menu(query.message, context)
    elif data == "android_menu":
        await show_android_menu(query.message, context)
    elif data == "ios_menu":
        await show_ios_menu(query.message, context)
    elif data == "pc_menu":
        await show_pc_menu(query.message, context)
    # Обра "jarvis")
    # Обработка покупки
    elif data.startswith("buy_"):
        await process_purchase(query, context)
    # --- Админ-панель ---
    elif data == "admin_panel":
        await show_admin_panel(query.message, context)
    elif data.startswith("admin_"):
        await handle_admin_commands(query, context)
    else:
        await query.edit_message_text("❌ Неизвестный запрос.")

# --- Функции отображения меню ---

async def show_main_menu(message, context):
    """Показывает главное меню."""
    user_id = message.chat.id
    user_data = database.get_user_data(user_id)
    balance = user_data["balance"]
    spent = user_data["spent"]
    keys_bought = user_data["keys_bought"]

    menu_text = (
        f"💼 *Главное меню*\n\n"
        f"🔑 Куплено ключей: `{keys_bought}`\n"
        f"💰 Баланс: `{balance}` руб.\n"
        f"💸 Потрачено: `{spent}` руб.\n\n"
        "Выберите категорию:"
    )
    await message.edit_text(
        menu_text,
        reply_markup=keyboards.get_main_menu_keyboard(),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def show_android_menu(message, context):
    """Показывает меню Android."""
    user_id = message.chat.id
    user_data = database.get_user_data(user_id)
    balance = user_data["balance"]
    spent = user_data["spent"]
    keys_bought = user_data["keys_bought"]

    menu_text = (
        f"🍎 *Android*\n\n"
        f"🔑 Куплено ключей: `{keys_bought}`\n"
        f"💰 Баланс: `{balance}` руб.\n"
        f"💸 Потрачено: `{spent}` руб.\n\n"
        "Выберите продукт:"
    )
    await message.edit_text(
        menu_text,
        reply_markup=keyboards.get_android_menu_keyboard(),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def show_ios_menu(message, context):
    """Показывает меню iOS."""
    user_id = message.chat.id
    user_data = database.get_user_data(user_id)
    balance = user_data["balance"]
    spent = user_data["spent"]
    keys_bought = user_data["keys_bought"]

    menu_text = (
        f"📱 *iOS*\n\n"
        f"🔑 Куплено ключей: `{keys_bought}`\n"
        f"💰 Баланс: `{balance}` руб.\n"
        f"💸 Потрачено: `{spent}` руб.\n\n"
        "Выберите продукт:"
    )
    await message.edit_text(
        menu_text,
        reply_markup=keyboards.get_ios_menu_keyboard(),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def show_pc_menu(message, context):
    """Показывает меню PC."""
    user_id = message.chat.id
    user_data = database.get_user_data(user_id)
    balance = user_data["balance"]
    spent = user_data["spent"]
    keys_bought = user_data["keys_bought"]

    menu_text = (
        f"💻 *PC*\n\n"
        f"🔑 Куплено ключей: `{keys_bought}`\n"
        f"💰 Баланс: `{balance}` руб.\n"
        f"💸 Потрачено: `{spent}` руб.\n\n"
        "Выберите продукт:"
    )
    await message.edit_text(
        menu_text,
        reply_markup=keyboards.get_pc_menu_keyboard(),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def show_product_menu(message, context, platform, product_slug):
    """Показывает меню для конкретного продукта."""
    product_info_category = PRODUCTS.get(platform)
    if not product_info_category:
        await message.edit_text("❌ Неверная платформа.", parse_mode=telegram.constants.ParseMode.MARKDOWN_V2)
        return

    product_info = product_info_category.get(product_slug)
    if not product_info:
        await message.edit_text("❌ Неверный продукт.", parse_mode=telegram.constants.ParseMode.MARKDOWN_V2)
        return

    user_id = message.chat.id
    user_data = database.get_user_data(user_id)
    balance = user_data["balance"]
    spent = user_data["spent"]
    keys_bought = user_data["keys_bought"]

    menu_text = (
        f"{product_info['name']} ({platform.capitalize()})\n\n"
        f"🔑 Куплено ключей: `{keys_bought}`\n"
        f"💰 Баланс: `{balance}` руб.\n"
        f"💸 Потрачено: `{spent}` руб.\n\n"
        "Выберите вариант:"
    )

    keyboard = []
    for item in product_info["items"]:
        # Формируем callback_data для кнопки покупки
        buy_callback = f"buy_{product_slug}_{item['duration']}_{platform}"
        keyboard.append([InlineKeyboardButton(
            f"{item['name']} - {item['price']} руб.",
            callback_data=buy_callback
        )])

    # Кнопка "Назад" должна вести к предыдущему меню (platform_menu)
    previous_menu_callback = f"{platform}_menu"
    keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data=previous_menu_callback)])

    await message.edit_text(
        menu_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

# --- Обработка покупки ---

async def process_purchase(query, context):
    """Обрабатывает запрос на покупку."""
    data = query.data.split("_") # format: buy_slug_duration_platform
    if len(data) < 4:
        await query.edit_message_text("❌ Ошибка в данных покупки.")
        return

    action, product_slug, duration, platform = data[0], data[1], data[2], data[3]

    # Найти информацию о продукте и цене
    product_info_category = PRODUCTS.get(platform)
    if not product_info_category:
        await query.edit_message_text("❌ Неверная платформа.")
        return

    product_info = product_info_category.get(product_slug)
    if not product_info:
        await query.edit_message_text("❌ Неверный продукт.")
        return

    selected_item = None
    for item in product_info["items"]:
        if item["duration"] == duration:
            selected_item = item
            break

    if not selected_item:
        await query.edit_message_text("❌ Неверный вариант товара.")
        return

    item_name = selected_item["name"]
    price = selected_item["price"]
    user_id = query.from_user.id

    # Проверяем баланс пользователя
    user_balance = database.get_balance(user_id)

    if user_balance < price:
        await query.edit_message_text(
            f"😥 Недостаточно средств. Ваш баланс: `{user_balance}` руб. "
            f"Для покупки `{item_name}` нужно `{price}` руб.\n\n"
            "Пополните баланс или выберите другой товар.",
            parse_mode=telegram.constants.ParseMode.MARKDOWN_V2,
            reply_markup=keyboards.get_back_keyboard(f"{product_slug}_{platform}_menu") # Возврат к меню товара
        )
        return

    # Попытка списать средства
    if database.deduct_balance(user_id, price):
        database.add_spent(user_id, price)
        database.increment_keys_bought(user_id)

        # Генерация и выдача ключа (ЗАГЛУШКА)
        generated_key = generate_key(product_slug, duration, platform)

        # Отправка ключа пользователю
        await context.bot.send_message(
            user_id,
            f"✅ *Покупка успешно совершена!*\n\n"
            f"📦 Товар: *{item_name}*\n"
            f"🔑 Ваш ключ: `{generated_key}`\n\n"
            f"Пожалуйста, сохраните его.\n"
            f"Остаток баланса: `{database.get_balance(user_id)}` руб.",
            parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
        )

        # Обновление сообщения с меню (опционально, можно просто сообщить о покупке)
        # user_data = database.get_user_data(user_id)
        # balance = user_data["balance"]
        # await query.edit_message_text(
        #     f"✅ Покупка `{item_name}` за {price} руб. успешно совершена!\n"
        #     f"Ваш новый баланс: `{balance}` руб.\n\n"
        #     f"🔑 Ваш ключ: `{generated_key}`",
        #     parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
        # )
        await query.message.reply_text("Ключ отправлен в личные сообщения.") # Уведомление пользователю

    else:
        await query.edit_message_text("❌ Ошибка списания средств. Попробуйте позже.")

# --- Админ-панель ---

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда для входа в админ-панель."""
    user_id = update.message.from_user.id

    if user_id != config.ADMIN_ID:
        await update.message.reply_text("🚫 У вас нет доступа к этой команде.")
        return

    admin_text = "👑 *Административная панель*\n\n" \
                 "Выберите действие:"
    keyboard = [
        [InlineKeyboardButton("👤 Управление пользователями", callback_data="admin_users")],
        [InlineKeyboardButton("💰 Управление балансом ( sebe )", callback_data="admin_self_balance")],
        # Можно добавить другие пункты: статистика, рассылка и т.д.
        [InlineKeyboardButton("❌ Закрыть", callback_data="close_admin_panel")],
    ]

    await update.message.reply_text(
        admin_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def show_admin_panel(message, context):
    """Показывает главную админ-панель."""
    admin_text = "👑 *Административная панель*\n\n" \
                 "Выберите действие:"
    keyboard = [
        [InlineKeyboardButton("👤 Управление пользователями", callback_data="admin_users")],
        [InlineKeyboardButton("💰 Управление балансом ( sebe )", callback_data="admin_self_balance")],
        [InlineKeyboardButton("❌ Закрыть", callback_data="close_admin_panel")],
    ]

    await message.edit_text(
        admin_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=telegram.constants.ParseMode.MARKDOWN_V2
    )

async def handle_admin_commands(query, context):
    """Обрабатывает команды админ-панели."""
    data = query.data
    user_id = query.from_user.id

    if user_id != config.ADMIN_ID:
        await query.answer("🚫 Нет доступа.")
        return

    if data == "close_admin_panel":
        await query.message.delete() # Удаляем сообщение с админ-панелью
        return

    elif data == "admin_users":
        await show_admin_users_menu(query.message, context)
    elif data.startswith("admin_ban_"):
        target_user_id = int(data.split("_")[2])
        if database.ban_user(target_user_id):
            await query.answer(f"✅ Пользователь {target_user_id} забанен.")
            await query.edit_message_text(f"<b>Пользователь {target_user_id} успешно забанен.</b>", parse_mode=telegram.constants.ParseMode.HTML)
        else:
            await query.answer(f"❌ Ошибка бана пользователя {target_user_id}.")
    elif data.startswith("admin_unban_"):
        target_user_id = int(data.split("_")[2])
        if database.unban_user(target_user_id):
            await query.answer(f"✅ Пользователь {target_user_id} разбанен.")
            await query.edit_message_text(f"<b>Пользователь {target_user_id} успешно разбанен.</b>", parse_mode=telegram.constants.ParseMode.HTML)
        else:
            await query.answer(f"❌ Ошибка разбана пользователя {target_user_id}.")
    elif data == "admin_self_balance":
        await prompt_for_balance_change(query.message)
    elif data.startswith("admin_change_balance_"): # Для изменения баланса пользователя
        parts = data.split("_")
        target_user_id = int(parts[3])
        action = parts[2] # "add" or "remove"
        amount = int(parts[4])
        if action == "add":
            database.add_balance(target_user_id, amount)
            await query.answer(f"Баланс пользователя {target_user_id} пополнен на {amount}.")
            await query.edit_message_text(f"<b>Баланс пользователя {target_user_id} пополнен на {amount} руб.</b>", parse_mode=telegram.constants.ParseMode.HTML)
        elif action == "remove":
            # Проверка, чтобы не уйти в минус, если это не задумано
            if database.get_balance(target_user_id) >= amount:
                database.deduct_balance(target_user_id, amount) # Deduct handles internal balance check
                await query.answer(f"Баланс пользователя {target_user_id} уменьшен на {amount}.")
                await query.edit_message_text(f"<b>Баланс пользователя {target_user_id} уменьшен на {amount} руб.</b>", parse_mode=telegram.constants.ParseMode.HTML)
            else:
                await query.answer(f"❌ Недостаточно средств у пользователя {target_user_id} для списания.")
                await query.edit_message_text(f"<b>Ошибка: Недостаточно средств у пользователя {target_user_id} для списания {amount} руб.</b>", parse_mode=telegram.constants.ParseMode.HTML)

# --- Вспомогательные функции админ-панели ---

async def show_admin_users_menu(message, context):
    """Показывает меню управления пользователями."""
    users_list_html = "<h2>Список пользователей:</h2><ol>"
    # Получаем данные всех пользователей (в реальном боте это может быть ресурсоемко)
    # Для примера, отобразим только тех, кто есть в нашей имитации БД
    for user_id, data in database.users_db.items():
        status = "✅ Активен" if not data.get("banned", False) else "❌ Забанен"
        users_list_html += f"<li>ID: <code>{user_id}</code> | Баланс: <code>{data.get('balance', 0)}</code> | Статус: {status} "
        keyboard = [
            [InlineKeyboardButton("🚫 Забанить", callback_data=f"admin_ban_{user_id}")],
            [InlineKeyboardButton("✅ Разбанить", callback_data=f"admin_unban_{user_id}")],
            [InlineKeyboardButton(f"💰 Пополнить {user_id}", callback_data=f"admin_change_balance_add_{user_id}_100")], # Пример быстрой кнопки
            [InlineKeyboardButton(f"💸 Снять {user_id}", callback_data=f"admin_change_balance_remove_{user_id}_100")], # Пример быстрой кнопки
        ]
        users_list_html += "</li>"
    users_list_html += "</ol>"

    keyboard = [
        [InlineKeyboardButton("◀️ Назад", callback_data="admin_panel")],
    ]
    # Добавляем кнопки для каждого пользователя

    await message.edit_text(
        f"👑 *Управление пользователями*\n\n{users_list_html}",
        reply_markup=InlineKeyboardMarkup(keyboard + [[InlineKeyboardButton("◀️ Назад", callback_data="admin_panel")]]), # Добавляем кнопку назад
        parse_mode=telegram.constants.ParseMode.HTML
    )

async def prompt_for_balance_change(message):
    """Запрашивает у админа ID пользователя и сумму для изменения баланса."""
    await message.edit_text(
        "<b>Изменение баланса пользователя:</b>\n\n"
        "Введите ID пользователя, сумму и действие (add/remove) через пробел.\n"
        "Пример: `123456789 500 add`",
        parse_mode=telegram.constants.ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Назад", callback_data="admin_panel")]])
    )

async def handle_balance_change_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает ввод админа для изменения баланса."""
    user_id = update.message.from_user.id
    if user_id != config.ADMIN_ID:
        return

    chat_id = update.message.chat_id
    text = update.message.text.split()

    if len(text) != 3:
        await context.bot.send_message(
            chat_id,
            "<b>Неверный формат ввода.</b> Пожалуйста, следуйте примеру: `ID сумма действие`\n"
            "Пример: `123456789 500 add`",
            parse_m# bot.py
import logging
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters

import config  # Импортируем ваш конфиг
import handlers # Ваш файл с обработчиками

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

def main() -> None:
    """Запускает бота."""
    # Создаем Application и передаем ему токен вашего бота.
    application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

    # --- Регистрация обработчиков ---

    # Обработчик команды /start
    application.add_handler(CommandHandler("start", handlers.start))
    # Обработчик для админ-панели (команда /admin)
    application.add_handler(CommandHandler("admin", handlers.admin_command))

    # Обработчик для инлайн-кнопок
    application.add_handler(CallbackQueryHandler(handlers.handle_callback_query))

    # Обработчик для ввода данных админом (для изменения баланса)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.handle_balance_change_input))

    # Обработчик для неизвестных сообщений
    application.add_handler(MessageHandler(filters.COMMAND, handlers.unknown_message)) # Можно добавить сюда обработки других команд

    # Если нужно обрабатывать обычный текст, который не является командой
    # application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.some_text_handler))


    # --- Запуск бота ---
    logger.info("Бот запущен и слушает команды...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
