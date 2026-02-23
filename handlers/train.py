import logging
import aiohttp
import io
import asyncio
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from PIL import Image
from datetime import datetime

from config import ADMIN_IDS
from keyboards.reply import main_menu, inventory_kb, duration_kb, additional_kb
from keyboards.inline import again_kb, rating_kb, later_kb
from utils.yandex_gpt import generate_workout
from utils.yandex_art import generate_image

router = Router()
logger = logging.getLogger(__name__)

# Временное хранилище последних параметров пользователя (user_id -> data)
user_last_params = {}

# Состояния FSM (только инвентарь, время, доп. пожелания)
class TrainStates(StatesGroup):
    inventory = State()
    duration = State()
    additional = State()

# Состояния для комментариев
class CommentStates(StatesGroup):
    waiting_for_comment = State()

# Состояния для ввода веса
class WeightStates(StatesGroup):
    waiting_for_weight = State()

# Порядок состояний для навигации "Назад"
STATE_ORDER = [
    TrainStates.inventory,
    TrainStates.duration,
    TrainStates.additional
]

async def send_workout(target, data: dict, prefix: str = ""):
    user_id = target.from_user.id
    bot = target.bot
    logger.info(f"send_workout started for user {user_id}")

    # Получаем профиль и историю
    profile = await bot.db.get_user_profile(user_id)
    if not profile:
        await target.answer("Профиль не найден. Начните с /start")
        return

    history = await bot.db.get_user_workouts(user_id, limit=5)
    logger.info(f"history loaded: {len(history)} entries")

    # Получаем все упражнения
    all_exercises = await bot.db.get_all_exercises()
    logger.info(f"all_exercises loaded: {len(all_exercises)} items")

    # Получаем веса пользователя (если есть таблица и метод)
    try:
        user_weights = await bot.db.get_user_weights(user_id)
    except AttributeError:
        user_weights = {}
        logger.warning("get_user_weights not implemented or table missing")

    context = {
        "profile": profile,
        "history": history,
        "all_exercises": all_exercises,
        "inventory": data['inventory'],
        "duration": data['duration'],
        "additional": data.get('additional', ''),
        "user_weights": user_weights
    }

    result = generate_workout(context)
    workout_text = result.get("text", "Ошибка генерации")
    exercises_details = result.get("exercises_details", [])

    # Противопоказания из профиля
    contraindications = profile.get('health_issues', {}).get('keywords', [])
    safe_exercises = []
    for ex in exercises_details:
        # Простейшая проверка (можно улучшить)
        if any(issue in ex.get('name', '').lower() for issue in contraindications):
            logger.warning(f"Исключено опасное упражнение: {ex['name']}")
            continue
        safe_exercises.append(ex)

    if len(safe_exercises) < len(exercises_details):
        exercises_details = safe_exercises
        await target.answer("⚠️ Некоторые упражнения были исключены из-за противопоказаний.")

    # Сохраняем тренировку (цель и уровень из профиля)
    goal_ru = {
        'weight_loss': 'Похудение',
        'mass_gain': 'Набор массы',
        'maintenance': 'Поддержание формы'
    }.get(profile.get('goal'), 'Поддержание формы')

    level_ru = {
        'beginner': 'Новичок',
        'intermediate': 'Средний',
        'advanced': 'Продвинутый'
    }.get(profile.get('experience'), 'Средний')

    workout_id = await bot.db.save_workout(
        user_id=user_id,
        goal=goal_ru,
        level=level_ru,
        inventory=data['inventory'],
        duration=data['duration'],
        additional=data.get('additional', ''),
        response=workout_text,
        exercises_details=exercises_details
    )

    # Отправляем текст тренировки
    msg_target = target.message if isinstance(target, CallbackQuery) else target
    await msg_target.answer(workout_text, reply_markup=again_kb(), parse_mode='HTML')

    # Предложение оценить тренировку (всегда)
    await msg_target.answer(
        "🌟 Понравилась тренировка? Оцени её звёздочками!",
        reply_markup=rating_kb(workout_id)
    )

    # Кнопки упражнений
    if exercises_details:
        builder = InlineKeyboardBuilder()
        for i, ex in enumerate(exercises_details[:5]):
            ex_name = ex.get('name', '')
            # Пока используем имя как callback_data (риск длинной строки, но пока так)
            builder.button(text=f"👀 {ex_name}", callback_data=f"ex_{workout_id}_{i}")
        builder.adjust(1)
        await msg_target.answer(
            "Хотите увидеть, как выполнять упражнения?",
            reply_markup=builder.as_markup()
        )

    # Для CallbackQuery закрываем
    if isinstance(target, CallbackQuery):
        await target.answer()

# -------------------------------------------------------------------
# Обработчики навигации (Главное меню и Назад)
# -------------------------------------------------------------------
@router.message(StateFilter(TrainStates), F.text == '🏠 Главное меню')
async def cancel_to_main(message: Message, state: FSMContext):
    user_id = message.from_user.id
    db = message.bot.db
    remaining = await db.get_remaining_free_trials(user_id)
    await state.clear()
    await message.answer(
        f"🏠 Главное меню. У вас осталось {remaining} бесплатных тренировок.",
        reply_markup=main_menu()
    )

@router.message(StateFilter(TrainStates), F.text == '◀️ Назад')
async def go_back(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if not current_state:
        return

    try:
        current_index = STATE_ORDER.index(current_state)
    except ValueError:
        return

    if current_index == 0:
        await message.answer("Вы уже в начале. Используйте /start для выхода.")
        return

    prev_state = STATE_ORDER[current_index - 1]
    await state.set_state(prev_state)

    if prev_state == TrainStates.inventory:
        text = "Какой инвентарь у вас есть?"
        kb = inventory_kb()
    elif prev_state == TrainStates.duration:
        text = "Сколько минут у вас есть на тренировку?"
        kb = duration_kb()
    else:
        text = "Есть дополнительные пожелания?"
        kb = additional_kb()

    await message.answer(text, reply_markup=kb)

# -------------------------------------------------------------------
# Команда /train и кнопка "🏋️ Новая тренировка"
# -------------------------------------------------------------------
@router.message(Command('train'))
@router.message(F.text == '🏋️ Новая тренировка')
async def cmd_train(message: Message, state: FSMContext):
    user_id = message.from_user.id
    profile = await message.bot.db.get_user_profile(user_id)
    if not profile or not profile.get('disclaimer_accepted'):
        await message.answer("Сначала нужно создать профиль и принять условия. Напишите /start")
        return

    await state.set_state(TrainStates.inventory)
    await message.answer("Какой инвентарь у вас есть?", reply_markup=inventory_kb())

# -------------------------------------------------------------------
# Обработчики состояний
# -------------------------------------------------------------------
@router.message(TrainStates.inventory, F.text.in_(['Без инвентаря', 'Гантели', 'Штанга', 'Тренажёры']))
async def process_inventory(message: Message, state: FSMContext):
    await state.update_data(inventory=message.text)
    await state.set_state(TrainStates.duration)
    await message.answer(
        "Сколько минут у вас есть на тренировку? (напишите число, например 45)",
        reply_markup=duration_kb()
    )

@router.message(TrainStates.duration, F.text.func(lambda text: text.isdigit()))
async def process_duration(message: Message, state: FSMContext):
    duration = int(message.text)
    await state.update_data(duration=duration)
    await state.set_state(TrainStates.additional)
    await message.answer(
        "Есть дополнительные пожелания? (например, акцент на спину)\n"
        "Если нет, отправьте прочерк, минус или нажмите кнопку ниже.",
        reply_markup=additional_kb()
    )

@router.message(TrainStates.additional)
async def process_additional(message: Message, state: FSMContext):
    text = message.text.strip()
    if text.lower() in ('пропустить', '-', '—', 'нет', '—'):
        additional = ''
    else:
        additional = text

    await state.update_data(additional=additional)
    data = await state.get_data()
    await state.clear()

    user_last_params[message.from_user.id] = data

    wait_msg = await message.answer("⏳ Генерирую тренировку под ваши параметры...")
    await send_workout(message, data)
    await wait_msg.delete()

# -------------------------------------------------------------------
# Обработчик кнопок упражнений (с возможностью указать вес)
# -------------------------------------------------------------------
@router.callback_query(F.data.startswith('ex_'))
async def process_exercise_callback(callback: CallbackQuery):
    parts = callback.data.split('_')
    if len(parts) != 3:
        await callback.answer("Ошибка: неверный формат")
        return
    workout_id = int(parts[1])
    exercise_idx = int(parts[2])

    # Получаем название упражнения из сохранённых деталей (нужно хранить маппинг, но пока упростим)
    # Вместо этого будем использовать прямой вызов генерации картинки с именем из истории
    # Для простоты можно сохранить имя в callback_data, но это рискованно из-за длины. Пока сделаем так:
    # Будем передавать имя в callback_data, но закодируем его. Для примера оставим имя в callback_data, но это небезопасно.
    # Лучше переделать: хранить в отдельной таблице, а пока отключим.
    await callback.answer("Функция временно недоступна")
    return

    # Ниже закомментирован старый код, который будет работать после доработки
    # ...

# -------------------------------------------------------------------
# Обработчики оценки тренировки
# -------------------------------------------------------------------
@router.callback_query(F.data.startswith('rate_'))
async def process_rating(callback: CallbackQuery, state: FSMContext):
    logger.info(f"process_rating called with data: {callback.data}")
    parts = callback.data.split('_')
    if len(parts) != 3:
        await callback.answer("Ошибка: неверный формат")
        return
    workout_id = int(parts[1])
    rating = int(parts[2])
    logger.info(f"workout_id={workout_id}, rating={rating}")

    db = callback.bot.db
    async with db.pool.acquire() as conn:
        result = await conn.execute(
            "UPDATE workouts SET rating = $1 WHERE id = $2",
            rating, workout_id
        )
        logger.info(f"Update result: {result}")

    await callback.message.edit_text(f"Спасибо за оценку {rating} ⭐! Это поможет нам стать лучше.")

    # Предложение оставить комментарий
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Да, оставить комментарий", callback_data=f"comment_{workout_id}")
    builder.button(text="🚫 Нет, спасибо", callback_data="close_comment")
    builder.adjust(1)

    await callback.message.answer(
        "Хотите добавить комментарий или пожелание по тренировке?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

@router.callback_query(F.data.startswith('later_'))
async def process_later(callback: CallbackQuery):
    parts = callback.data.split('_')
    if len(parts) != 2:
        await callback.answer("Ошибка: неверный формат")
        return
    workout_id = int(parts[1])
    logger.info(f"process_later workout_id={workout_id}")

    await callback.message.edit_text("Хорошо, напомню в следующий раз 😉")
    await callback.message.answer("Чем займёмся дальше?", reply_markup=main_menu())
    await callback.answer()

@router.callback_query(F.data.startswith('comment_'))
async def ask_comment(callback: CallbackQuery, state: FSMContext):
    workout_id = int(callback.data.split('_')[1])
    await state.update_data(workout_id=workout_id)
    await state.set_state(CommentStates.waiting_for_comment)
    await callback.message.answer(
        "Пожалуйста, напишите ваш комментарий (можно оставить отзыв о качестве упражнений, технике и т.д.)."
    )
    await callback.answer()

@router.message(CommentStates.waiting_for_comment)
async def save_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    workout_id = data.get('workout_id')
    user_id = message.from_user.id
    comment = message.text

    # Сохраняем в БД (если есть таблица workout_comments)
    async with message.bot.db.pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO workout_comments (user_id, workout_id, comment) VALUES ($1, $2, $3)",
            user_id, workout_id, comment
        )

    # Отправляем уведомление всем админам
    for admin_id in ADMIN_IDS:
        try:
            await message.bot.send_message(
                admin_id,
                f"✉️ Новый комментарий от пользователя {user_id} к тренировке {workout_id}:\n\n{comment}"
            )
        except Exception as e:
            logger.error(f"Не удалось отправить уведомление админу {admin_id}: {e}")

    await message.answer("Спасибо, ваш комментарий сохранён!")
    await state.clear()
    await message.answer("Чем займёмся дальше?", reply_markup=main_menu())

@router.callback_query(F.data == "close_comment")
async def close_comment(callback: CallbackQuery):
    await callback.message.edit_text("Хорошо, если захотите оставить отзыв позже, нажмите /feedback")
    await callback.message.answer("Главное меню:", reply_markup=main_menu())
    await callback.answer()

# -------------------------------------------------------------------
# Обработчик кнопки "🔄 Ещё вариант"
# -------------------------------------------------------------------
@router.callback_query(F.data == "again")
async def process_again(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id not in user_last_params:
        await callback.message.answer("Сначала создайте тренировку через /train")
        await callback.answer()
        return

    data = user_last_params[user_id]

    wait_msg = await callback.message.answer("⏳ Генерирую ещё один вариант...")
    await send_workout(callback, data, prefix="🔄 Ещё вариант ")
    await wait_msg.delete()
    await callback.answer()

# -------------------------------------------------------------------
# Обработчик кнопки "🏠 Главное меню" в инлайн-клавиатуре
# -------------------------------------------------------------------
@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Главное меню:", reply_markup=main_menu())
    await callback.answer()

# -------------------------------------------------------------------
# Обработчик для ввода веса (будет добавлен позже)
# -------------------------------------------------------------------