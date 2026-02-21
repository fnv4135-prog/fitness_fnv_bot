from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def again_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё вариант", callback_data="again")]
    ])
    return kb

def rating_kb(workout_id: int):
    """Клавиатура с 5 кнопками для оценки тренировки (цифра + звезда)."""
    buttons = []
    for i in range(1, 6):
        buttons.append(InlineKeyboardButton(
            text=f"{i} ⭐",
            callback_data=f"rate_{workout_id}_{i}"
        ))
    # Все кнопки в один ряд
    return InlineKeyboardMarkup(inline_keyboard=[buttons])

def later_kb(workout_id: int):
    """Кнопка 'Оценить позже'."""
    kb = [[InlineKeyboardButton(text="⏰ Оценить позже", callback_data=f"later_{workout_id}")]]
    return InlineKeyboardMarkup(inline_keyboard=kb)