from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from keyboards.reply import main_menu, gender_kb
from handlers.profile import ProfileStates

router = Router()

import logging
logger = logging.getLogger(__name__)

@router.message(Command('start'))
async def cmd_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    db = message.bot.db
    user_profile = await db.get_user_profile(user_id)
    if not user_profile:
        logger.info("No profile, starting creation")
        await state.set_state(ProfileStates.gender)
        await message.answer(
            "Добро пожаловать! Давайте создадим ваш профиль.\n\nВыберите ваш пол:",
            reply_markup=gender_kb()
        )
    else:
        if not user_profile.get('disclaimer_accepted'):
            logger.info("Profile exists but disclaimer not accepted")
            # Здесь можно показать предупреждение и предложить принять
            # Но пока просто покажем главное меню? Нет, лучше заставить принять.
            # Доработаем позже, а пока:
            await message.answer(
                "Вы ещё не приняли условия использования. Напишите /profile чтобы завершить настройку.",
                reply_markup=main_menu()
            )
        else:
            remaining = await db.get_remaining_free_trials(user_id)
            await message.answer(
                f"С возвращением! У вас осталось {remaining} бесплатных тренировок.",
                reply_markup=main_menu()
            )