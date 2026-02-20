from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu():
    kb = [
        [KeyboardButton(text="🏋️ Новая тренировка")],
        [KeyboardButton(text="📋 Мои тренировки")],
        [KeyboardButton(text="⚙️ Настройки")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def goal_kb():
    kb = [
        [KeyboardButton(text="Сила")],
        [KeyboardButton(text="Масса")],
        [KeyboardButton(text="Рельеф")],
        [KeyboardButton(text="Общая")],
        [KeyboardButton(text="🏠 Главное меню")]   # на первом шаге "Назад" не нужен
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def level_kb():
    kb = [
        [KeyboardButton(text="Новичок")],
        [KeyboardButton(text="Средний")],
        [KeyboardButton(text="Продвинутый")],
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def inventory_kb():
    kb = [
        [KeyboardButton(text="Без инвентаря")],
        [KeyboardButton(text="Гантели")],
        [KeyboardButton(text="Штанга")],
        [KeyboardButton(text="Тренажёры")],
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def duration_kb():
    kb = [
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def additional_kb():
    kb = [
        [KeyboardButton(text="Пропустить")],
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)