from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu():
    kb = [
        [KeyboardButton(text="🏋️ Новая тренировка")],
        [KeyboardButton(text="📋 Мои тренировки")],
        [KeyboardButton(text="⚙️ Профиль")],
        [KeyboardButton(text="📖 Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def cancel_kb():
    """Клавиатура с одной кнопкой '❌ Отмена'."""
    kb = [[KeyboardButton(text="❌ Отмена")]]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def goal_kb():
    kb = [
        [KeyboardButton(text="Сила")],
        [KeyboardButton(text="Масса")],
        [KeyboardButton(text="Рельеф")],
        [KeyboardButton(text="Общая")],
        [KeyboardButton(text="🏠 Главное меню")]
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

def gender_kb():
    kb = [
        [KeyboardButton(text="Мужской")],
        [KeyboardButton(text="Женский")],
        [KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def experience_kb():
    kb = [
        [KeyboardButton(text="Новичок")],
        [KeyboardButton(text="Средний")],
        [KeyboardButton(text="Продвинутый")],
        [KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def profile_goal_kb():
    kb = [
        [KeyboardButton(text="Похудение")],
        [KeyboardButton(text="Набор массы")],
        [KeyboardButton(text="Поддержание формы")],
        [KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def back_main_kb():
    kb = [
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def trainings_per_week_kb():
    """Клавиатура для выбора количества тренировок в неделю (1-7)."""
    buttons = [KeyboardButton(text=str(i)) for i in range(1, 8)]
    kb = [
        buttons,  # одна строка с цифрами
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def equipment_kb():
    kb = [
        [KeyboardButton(text="🏋️‍♂️ Тренажёрный зал (полный доступ)")],
        [KeyboardButton(text="🏋️ Штанга"), KeyboardButton(text="🥌 Гантели разборные")],
        [KeyboardButton(text="🏋️ Скамья"), KeyboardButton(text="🔄 Турник")],
        [KeyboardButton(text="🥊 Брусья"), KeyboardButton(text="⛓️ Резиновые петли")],
        [KeyboardButton(text="🧘‍♂️ Коврик"), KeyboardButton(text="🎯 Скакалка")],
        [KeyboardButton(text="⚙️ Фитбол"), KeyboardButton(text="💪 Эспандер")],
        [KeyboardButton(text="📦 Другой инвентарь (укажите вручную)")],
        [KeyboardButton(text="🧘‍♂️ Без инвентаря (только вес тела)")],
        [KeyboardButton(text="✅ Готово (завершить выбор)")],
        [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="🏠 Главное меню")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)