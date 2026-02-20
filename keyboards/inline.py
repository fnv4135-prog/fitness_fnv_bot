from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def again_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё вариант", callback_data="again")]
    ])
    return kb