from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from handlers.admin_exercises import AddExerciseStates, FIELD_HINTS
from config import ADMIN_IDS
from keyboards.reply import cancel_kb
from utils.graphs import (
    get_age_distribution,
    plot_age_histogram,
    get_workouts_dynamics,
    plot_workouts_line,
    get_goal_distribution,
    plot_goal_pie
)
from utils.analytics import collect_full_analytics
from utils.ai_analytics import generate_business_advice
from utils.ai_analytics import generate_analytics_comment

router = Router()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

@router.message(Command('admin'))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён.")
        return
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Статистика", callback_data="admin_stats")
    builder.button(text="➕ Добавить упражнение", callback_data="admin_add_exercise")
    builder.button(text="🧠 AI-советник", callback_data="admin_ai_advice")
    builder.button(text="📨 Рассылка", callback_data="admin_broadcast")
    builder.button(text="📊 Возрастное распределение", callback_data="admin_age_graph")
    builder.button(text="📈 Динамика тренировок", callback_data="admin_workouts_graph")
    builder.button(text="🎯 Цели пользователей", callback_data="admin_goals_graph")
    builder.button(text="❌ Закрыть", callback_data="admin_close")
    builder.adjust(1)
    await message.answer("🛠 Панель администратора\nВыберите раздел:", reply_markup=builder.as_markup())


# Обработчик кнопки "Статистика"
@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return

    db = callback.bot.db
    stats = await db.get_stats()

    text = (
        f"📊 Статистика бота\n\n"
        f"👤 Пользователей: {stats['users_count']}\n"
        f"🏋️ Тренировок: {stats['workouts_count']}\n"
        f"⭐ Средняя оценка: {stats['avg_rating'] if stats['avg_rating'] else 'нет оценок'}\n\n"
        f"🎯 Распределение по целям:\n"
    )
    for goal, count in stats['goals_stats']:
        text += f"  • {goal}: {count}\n"

    await callback.message.edit_text(text, reply_markup=callback.message.reply_markup)
    await callback.answer()


@router.callback_query(F.data == "admin_analytics")
async def admin_analytics(callback: CallbackQuery):
    db = callback.bot.db
    async with db.pool.acquire() as conn:
        # Топ-10 упражнений по частоте
        top_exercises = await conn.fetch('''
            SELECT ex->>'name' as name, COUNT(*) as cnt
            FROM workouts, jsonb_array_elements(exercises_details) as ex
            GROUP BY name
            ORDER BY cnt DESC
            LIMIT 10
        ''')

        # Средняя оценка по упражнениям (если есть связь)
        # Пока сложно, можно позже

        # Распределение пользователей по целям
        goals_dist = await conn.fetch('''
            SELECT preferences->>'goal' as goal, COUNT(*)
            FROM users
            GROUP BY goal
        ''')

        # Средний возраст пользователей
        avg_age = await conn.fetchval('''
            SELECT AVG((preferences->>'age')::int) FROM users
        ''')

    text = "📊 <b>Аналитика</b>\n\n"
    text += f"Средний возраст пользователей: {round(avg_age) if avg_age else 'нет'}\n\n"
    text += "<b>Топ упражнений:</b>\n"
    for row in top_exercises:
        text += f"• {row['name']}: {row['cnt']} раз\n"
    text += "\n<b>Цели пользователей:</b>\n"
    for row in goals_dist:
        text += f"• {row['goal']}: {row['count']}\n"

    await callback.message.edit_text(text, reply_markup=callback.message.reply_markup)
    await callback.answer()


@router.callback_query(F.data == "admin_add_exercise")
async def admin_add_exercise(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return
    await callback.message.delete()
    await state.set_state(AddExerciseStates.name)
    await callback.message.answer(FIELD_HINTS['name'], reply_markup=cancel_kb())
    await callback.answer()


@router.callback_query(F.data == "admin_ai_advice")
async def admin_ai_advice(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return
    await callback.answer("⏳ Генерирую аналитический отчёт...")
    db = callback.bot.db
    data = await collect_full_analytics(db)
    advice = generate_business_advice(data)

    # Разбиваем на части по 4096 символов
    if len(advice) > 4096:
        parts = [advice[i:i + 4096] for i in range(0, len(advice), 4096)]
        for part in parts:
            await callback.message.answer(part)
    else:
        await callback.message.answer(advice)

    # Кнопка назад в админку
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад в админку", callback_data="admin_back")
    await callback.message.answer("Выберите действие:", reply_markup=builder.as_markup())
    await callback.answer()


# Обработчик кнопки "Рассылка" (заглушка)
@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return

    # Кнопка "Назад" для возврата в меню
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад", callback_data="admin_back")

    await callback.message.edit_text(
        "📨 Функция рассылки пока в разработке.\n\n"
        "В будущем здесь можно будет отправить сообщение всем пользователям.",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return

    # Восстанавливаем главное меню админки
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Статистика", callback_data="admin_stats")
    builder.button(text="➕ Добавить упражнение", callback_data="admin_add_exercise")
    builder.button(text="🧠 AI-советник", callback_data="admin_ai_advice")
    builder.button(text="📨 Рассылка", callback_data="admin_broadcast")
    builder.button(text="📊 Возрастное распределение", callback_data="admin_age_graph")
    builder.button(text="📈 Динамика тренировок", callback_data="admin_workouts_graph")
    builder.button(text="🎯 Цели пользователей", callback_data="admin_goals_graph")
    builder.button(text="❌ Закрыть", callback_data="admin_close")
    builder.adjust(1)

    await callback.message.edit_text(
        "🛠 Панель администратора\nВыберите раздел:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

# Обработчик кнопки "Закрыть" (просто удаляет сообщение)
@router.callback_query(F.data == "admin_close")
async def admin_close(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return
    await callback.message.delete()
    await callback.answer()


@router.callback_query(F.data == "admin_age_graph")
async def admin_age_graph(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return
    await callback.answer("⏳ Генерирую график...")
    db = callback.bot.db
    ages = await get_age_distribution(db)
    if not ages:
        await callback.message.answer("Нет данных о возрасте.")
        return
    avg_age = sum(ages) / len(ages)
    data_desc = f"Средний возраст пользователей: {avg_age:.1f} лет. Всего пользователей: {len(ages)}."
    comment = generate_analytics_comment(data_desc)
    img_bytes = plot_age_histogram(ages)
    file = BufferedInputFile(img_bytes.read(), filename="age.png")
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад в админку", callback_data="admin_back")
    await callback.message.answer("Выберите действие:", reply_markup=builder.as_markup())

@router.callback_query(F.data == "admin_workouts_graph")
async def admin_workouts_graph_choose(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.button(text="7 дней", callback_data="workouts_7")
    builder.button(text="30 дней", callback_data="workouts_30")
    builder.button(text="90 дней", callback_data="workouts_90")
    builder.adjust(3)
    await callback.message.answer("Выберите период:", reply_markup=builder.as_markup())
    await callback.answer()

@router.callback_query(F.data.startswith("workouts_"))
async def admin_workouts_graph_period(callback: CallbackQuery):
    days = int(callback.data.split('_')[1])
    db = callback.bot.db
    dates, counts = await get_workouts_dynamics(db, days=days)
    if not dates:
        await callback.message.answer("Нет данных за выбранный период.")
        return
    total = sum(counts)
    avg = total / len(counts) if counts else 0
    data_desc = f"За последние {days} дней проведено {total} тренировок, в среднем {avg:.1f} в день. "
    if counts:
        max_day = max(counts)
        data_desc += f"Максимум тренировок ({max_day}) было в день {dates[counts.index(max_day)]}."
    comment = generate_analytics_comment(data_desc)
    img_bytes = plot_workouts_line(dates, counts)
    file = BufferedInputFile(img_bytes.read(), filename="dynamics.png")
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад в админку", callback_data="admin_back")
    await callback.message.answer("Выберите действие:", reply_markup=builder.as_markup())

@router.callback_query(F.data == "admin_goals_graph")
async def admin_goals_graph(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещён", show_alert=True)
        return
    await callback.answer("⏳ Генерирую график...")
    db = callback.bot.db
    goal_counts = await get_goal_distribution(db)
    if not goal_counts:
        await callback.message.answer("Нет данных о целях.")
        return
    data_desc = "Распределение пользователей по целям:\n" + "\n".join(f"{k}: {v}" for k, v in goal_counts.items())
    comment = generate_analytics_comment(data_desc)
    img_bytes = plot_goal_pie(goal_counts)
    file = BufferedInputFile(img_bytes.read(), filename="goals.png")
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад в админку", callback_data="admin_back")
    await callback.message.answer("Выберите действие:", reply_markup=builder.as_markup())