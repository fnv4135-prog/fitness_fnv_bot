from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from keyboards.reply import main_menu

router = Router()

@router.message(Command('start'))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я твой персональный AI-тренер.\n"
        "Я помогу составить тренировку под твои цели и возможности.\n"
        "Нажми /train, чтобы начать.",
        reply_markup=main_menu()
    )