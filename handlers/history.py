from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from keyboards.reply import main_menu

router = Router()

@router.message(Command('history'))
@router.message(F.text == '📋 Мои тренировки')
async def cmd_history(message: Message):
    db = message.bot.db
    user_id = message.from_user.id
    workouts = await db.get_user_workouts(user_id, limit=10)

    if not workouts:
        await message.answer(
            "📭 У вас пока нет сохранённых тренировок.\n"
            "Начните новую тренировку через /train",
            reply_markup=main_menu()
        )
        return

    builder = InlineKeyboardBuilder()
    for w in workouts:
        date = w['created_at'].strftime('%d.%m.%Y %H:%M')
        builder.button(text=date, callback_data=f"show_workout_{w['id']}")
    builder.adjust(1)

    await message.answer(
        "📋 Ваши последние тренировки:\nВыберите дату, чтобы увидеть полную запись.",
        reply_markup=builder.as_markup()
    )

@router.callback_query(F.data.startswith('show_workout_'))
async def show_workout(callback: CallbackQuery):
    workout_id = int(callback.data.split('_')[2])
    db = callback.bot.db
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow('SELECT response FROM workouts WHERE id = $1', workout_id)
        if row:
            await callback.message.answer(row['response'], parse_mode='HTML')
        else:
            await callback.message.answer("Тренировка не найдена.")
    await callback.answer()