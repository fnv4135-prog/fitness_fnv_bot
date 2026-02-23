from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def again_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё вариант", callback_data="again")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_menu")]
    ])
    return kb

def rating_kb(workout_id: int):
    buttons = []
    for i in range(1, 6):
        buttons.append(InlineKeyboardButton(
            text=f"{i} ⭐",
            callback_data=f"rate_{workout_id}_{i}"
        ))
    return InlineKeyboardMarkup(inline_keyboard=[buttons])

def later_kb(workout_id: int):
    kb = [[InlineKeyboardButton(text="⏰ Оценить позже", callback_data=f"later_{workout_id}")]]
    return InlineKeyboardMarkup(inline_keyboard=kb)