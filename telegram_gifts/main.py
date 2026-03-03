import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import time
import random
from gifts_data import gifts  # импортируем словарь подарков

# Замените 'YOUR_TOKEN' на токен вашего бота, полученный от @BotFather
TOKEN = 'YOUR_TOKEN'
bot = telebot.TeleBot(TOKEN)

# Хранилище данных пользователей: user_id -> {'category': ..., 'budget': ...}
user_data = {}

# Доступные категории (текст для отображения и идентификатор)
categories = [
    ('👨 Для мужчины', 'male'),
    ('👩 Для женщины', 'female'),
    ('🧒 Для ребёнка', 'child'),
    ('👔 Для коллеги', 'colleague'),
    ('👫 Для друга/подруги', 'friend'),
]

# Доступные бюджеты (текст, идентификатор, описание диапазона)
budgets = [
    ('💰 до 500 руб.', 'low'),
    ('💰 500 – 1000 руб.', 'medium'),
    ('💰 1000 – 3000 руб.', 'high'),
    ('💰 более 3000 руб.', 'very_high'),
]

def get_gift(category, budget):
    """Возвращает случайный подарок из соответствующего списка."""
    key = (category, budget)
    if key in gifts:
        return random.choice(gifts[key])
    else:
        # Если комбинация не найдена, берём что-то универсальное
        return "К сожалению, для такого варианта пока нет идей. Попробуйте другой бюджет или категорию."

def build_categories_keyboard():
    """Создаёт клавиатуру с категориями."""
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = []
    for text, callback in categories:
        buttons.append(InlineKeyboardButton(text, callback_data=f'cat_{callback}'))
    keyboard.add(*buttons)
    return keyboard

def build_budgets_keyboard():
    """Создаёт клавиатуру с бюджетами."""
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = []
    for text, callback in budgets:
        buttons.append(InlineKeyboardButton(text, callback_data=f'bud_{callback}'))
    keyboard.add(*buttons)
    return keyboard

def build_restart_keyboard():
    """Клавиатура для завершения: ещё подарок или начать заново."""
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton('🎁 Ещё подарок (с текущим выбором)', callback_data='again_same'),
        InlineKeyboardButton('🔄 Начать заново', callback_data='restart')
    )
    return keyboard

@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "🎁 Привет! Я бот-помощник для выбора подарков.\n\n"
        "Я помогу подобрать идею подарка для любого человека и любого бюджета. "
        "Просто выберите, для кого вы ищете подарок, а затем укажите бюджет — "
        "и я предложу несколько вариантов (на самом деле я просто покажу случайный "
        "подарок из моей базы, без искусственного интеллекта).\n\n"
        "Начнём? Выберите категорию получателя:"
    )
    bot.send_message(
        message.chat.id,
        welcome_text,
        reply_markup=build_categories_keyboard()
    )

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    message_id = call.message.message_id

    if call.data.startswith('cat_'):
        # Пользователь выбрал категорию
        category = call.data[4:]  # убираем префикс 'cat_'
        user_data[user_id] = {'category': category}
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=f"Выбрано: {get_category_name(category)}\nТеперь укажите бюджет:",
            reply_markup=build_budgets_keyboard()
        )

    elif call.data.startswith('bud_'):
        # Пользователь выбрал бюджет
        budget = call.data[4:]  # убираем префикс 'bud_'
        if user_id not in user_data or 'category' not in user_data[user_id]:
            # Если по какой-то причине категория не выбрана, начинаем заново
            bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text="Что-то пошло не так. Давайте начнём сначала.",
                reply_markup=build_categories_keyboard()
            )
            return

        user_data[user_id]['budget'] = budget
        category = user_data[user_id]['category']

        # Сообщаем о генерации
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text="⏳ Генерируем рекомендацию... Это займёт пару секунд."
        )

        # Имитация задержки генерации
        time.sleep(2)

        # Получаем подарок
        gift = get_gift(category, budget)

        # Формируем ответ
        response = (
            f"🎉 Отличный выбор! Для {get_category_name(category).lower()} "
            f"с бюджетом {get_budget_name(budget)} я рекомендую:\n\n"
            f"✨ **{gift}** ✨\n\n"
            "Надеюсь, идея понравится!"
        )

        bot.send_message(chat_id, response, reply_markup=build_restart_keyboard())

    elif call.data == 'again_same':
        # Повторить с теми же параметрами
        if user_id not in user_data or 'category' not in user_data[user_id] or 'budget' not in user_data[user_id]:
            bot.send_message(chat_id, "Не удалось повторить. Начните заново.", reply_markup=build_categories_keyboard())
            return

        category = user_data[user_id]['category']
        budget = user_data[user_id]['budget']

        bot.send_message(chat_id, "⏳ Генерируем ещё одну рекомендацию...")
        time.sleep(1.5)

        gift = get_gift(category, budget)
        response = (
            f"🎉 Ещё вариант для {get_category_name(category).lower()} "
            f"с бюджетом {get_budget_name(budget)}:\n\n"
            f"✨ **{gift}** ✨"
        )
        bot.send_message(chat_id, response, reply_markup=build_restart_keyboard())

    elif call.data == 'restart':
        # Начать заново
        user_data.pop(user_id, None)
        bot.send_message(
            chat_id,
            "Хорошо, давайте попробуем ещё раз. Выберите категорию получателя:",
            reply_markup=build_categories_keyboard()
        )
 
    # Обязательно ответим на callback, чтобы убрать "часики" на кнопке
    bot.answer_callback_query(call.id)

def get_category_name(cat_id):
    """Возвращает отображаемое имя категории по её ID."""
    for name, cid in categories:
        if cid == cat_id:
            return name
    return "неизвестно"

def get_budget_name(bud_id):
    """Возвращает описание бюджета по его ID."""
    for name, bid in budgets:
        if bid == bud_id:
            return name
    return "неизвестно"

# Запуск бота
if __name__ == '__main__':
    print("Бот запущен...")
    bot.infinity_polling()
