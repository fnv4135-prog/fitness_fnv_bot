from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from keyboards.reply import main_menu

router = Router()

@router.message(Command('start'))
async def cmd_start(message: Message):
    db = message.bot.db
    await db.add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )
    await message.answer(
        "Привет! Я твой персональный AI-тренер.\n"
        "Я помогу составить тренировку под твои цели и возможности.\n"
        "Нажми /train, чтобы начать.",
        reply_markup=main_menu()
    )