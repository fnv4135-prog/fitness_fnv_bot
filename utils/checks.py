from aiogram.types import Message, CallbackQuery


async def check_profile_and_disclaimer(target) -> bool:
    """
    Проверяет, есть ли у пользователя профиль и принято ли согласие.
    Если нет — отправляет соответствующее сообщение и возвращает False.
    target может быть Message или CallbackQuery.
    """
    user_id = target.from_user.id
    db = target.bot.db
    profile = await db.get_user_profile(user_id)

    if not profile:
        await target.answer("Сначала нужно создать профиль. Напишите /start")
        return False

    if not profile.get('disclaimer_accepted'):
        await target.answer("Вы не приняли условия использования. Напишите /start")
        return False

    return True