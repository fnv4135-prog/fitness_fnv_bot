from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from keyboards.reply import main_menu

router = Router()

@router.message(Command('help'))
@router.message(Command('guide'))
@router.message(F.text == '📖 Помощь')
async def cmd_help(message: Message):
    db = message.bot.db
    user_id = message.from_user.id
    remaining = await db.get_remaining_free_trials(user_id)
    text = (
        f"🤖 <b>AI-тренер</b>\n\n"
        f"У вас осталось {remaining} бесплатных тренировок.\n\n"
        "🔹 <b>Как пользоваться:</b>\n"
        "1. Заполните профиль (/start) – это важно.\n"
        "2. Нажмите «Новая тренировка» – выберите инвентарь, время и пожелания.\n"
        "3. Получите программу с разминкой, упражнениями и советами.\n"
        "4. После тренировки оцените её и оставьте комментарий.\n\n"
        "🔹 <b>Тарифы:</b>\n"
        "• Первые 3 тренировки – бесплатно.\n"
        "• Затем подписка: 500₽/мес или 1200₽/3 мес.\n"
        "• Оплата в ручном режиме – свяжитесь с @ваш_username.\n\n"
        "🔹 <b>Главное меню</b> всегда под рукой.\n"
        "Приятных тренировок! 💪"
    )
    await message.answer(text, parse_mode='HTML', reply_markup=main_menu())