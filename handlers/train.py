import logging
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery

from keyboards.reply import main_menu, goal_kb, level_kb, inventory_kb, duration_kb, additional_kb
from keyboards.inline import again_kb
from utils.yandex_gpt import generate_workout

router = Router()
logger = logging.getLogger(__name__)

# Временное хранилище последних параметров пользователя (user_id -> data)
user_last_params = {}


# Состояния FSM
class TrainStates(StatesGroup):
    goal = State()
    level = State()
    inventory = State()
    duration = State()
    additional = State()


# Порядок состояний для навигации "Назад"
STATE_ORDER = [
    TrainStates.goal,
    TrainStates.level,
    TrainStates.inventory,
    TrainStates.duration,
    TrainStates.additional
]


# Вспомогательная функция отправки тренировки
async def send_workout(target, data: dict, prefix: str = ""):
    """
    Генерирует и отправляет тренировку.
    target может быть Message или CallbackQuery.
    """
    # Генерация текста тренировки через YandexGPT
    workout_text = generate_workout(
        goal=data['goal'],
        level=data['level'],
        inventory=data['inventory'],
        duration=data['duration'],
        additional=data.get('additional', '')
    )

    # Получаем ID пользователя и объект бота (для доступа к БД)
    user_id = target.from_user.id
    bot = target.bot

    # Сохраняем тренировку в историю (БД)
    await bot.db.save_workout(user_id, data, workout_text)

    # Отправляем результат пользователю
    if isinstance(target, CallbackQuery):
        # Для колбэка отправляем через message, потом закрываем
        await target.message.answer(
            f"{prefix}Тренировка:\n\n{workout_text}",
            reply_markup=again_kb()
        )
        await target.answer()  # обязательно закрываем callback, чтобы убрать "часики"
    else:
        # Для обычного Message
        await target.answer(
            f"{prefix}Тренировка:\n\n{workout_text}",
            reply_markup=again_kb()
        )


# Обработчики навигации (Главное меню и Назад)
@router.message(StateFilter(TrainStates), F.text == '🏠 Главное меню')
async def cancel_to_main(message: Message, state: FSMContext):
    """Сбрасывает FSM и возвращает в главное меню."""
    await state.clear()
    await message.answer(
        "Возврат в главное меню.",
        reply_markup=main_menu()
    )


@router.message(StateFilter(TrainStates), F.text == '◀️ Назад')
async def go_back(message: Message, state: FSMContext):
    """Возврат на предыдущий шаг FSM."""
    current_state = await state.get_state()
    if not current_state:
        return

    try:
        current_index = STATE_ORDER.index(current_state)
    except ValueError:
        # Если состояние не в списке (маловероятно), просто игнорируем
        return

    if current_index == 0:
        # На первом шаге назад не работает – можно просто проигнорировать или сообщить
        await message.answer("Вы уже в начале. Используйте /start для выхода.")
        return

    prev_state = STATE_ORDER[current_index - 1]
    await state.set_state(prev_state)

    # Отправляем сообщение в зависимости от предыдущего состояния
    if prev_state == TrainStates.goal:
        text = "Выберите цель тренировки:"
        kb = goal_kb()
    elif prev_state == TrainStates.level:
        text = "Ваш уровень подготовки?"
        kb = level_kb()
    elif prev_state == TrainStates.inventory:
        text = "Какой инвентарь у вас есть?"
        kb = inventory_kb()
    elif prev_state == TrainStates.duration:
        text = "Сколько минут у вас есть на тренировку?"
        kb = duration_kb()
    else:  # additional
        text = "Есть дополнительные пожелания?"
        kb = additional_kb()

    await message.answer(text, reply_markup=kb)


# Команда /train и кнопка "🏋️ Новая тренировка"
@router.message(Command('train'))
@router.message(F.text == '🏋️ Новая тренировка')
async def cmd_train(message: Message, state: FSMContext):
    """Начало процесса: запрос цели."""
    await state.set_state(TrainStates.goal)
    await message.answer(
        "Выберите цель тренировки:",
        reply_markup=goal_kb()
    )


# Обработчики состояний
@router.message(TrainStates.goal, F.text.in_(['Сила', 'Масса', 'Рельеф', 'Общая']))
async def process_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(TrainStates.level)
    await message.answer(
        "Ваш уровень подготовки?",
        reply_markup=level_kb()
    )


@router.message(TrainStates.level, F.text.in_(['Новичок', 'Средний', 'Продвинутый']))
async def process_level(message: Message, state: FSMContext):
    await state.update_data(level=message.text)
    await state.set_state(TrainStates.inventory)
    await message.answer(
        "Какой инвентарь у вас есть?",
        reply_markup=inventory_kb()
    )


@router.message(TrainStates.inventory, F.text.in_(['Без инвентаря', 'Гантели', 'Штанга', 'Тренажёры']))
async def process_inventory(message: Message, state: FSMContext):
    await state.update_data(inventory=message.text)
    await state.set_state(TrainStates.duration)
    await message.answer(
        "Сколько минут у вас есть на тренировку? (напишите число, например 45)",
        reply_markup=duration_kb()  # используем duration_kb
    )


@router.message(TrainStates.duration, F.text.func(lambda text: text.isdigit()))
async def process_duration(message: Message, state: FSMContext):
    duration = int(message.text)
    await state.update_data(duration=duration)
    await state.set_state(TrainStates.additional)
    await message.answer(
        "Есть дополнительные пожелания? (например, акцент на спину, проблемы с коленями и т.п.)\n"
        "Если нет, отправьте прочерк, минус или нажмите кнопку ниже.",
        reply_markup=additional_kb()  # используем additional_kb
    )


@router.message(TrainStates.additional)
async def process_additional(message: Message, state: FSMContext):
    # Если пользователь отправил прочерк/минус/нет, считаем что пожеланий нет
    text = message.text.strip()
    if text.lower() in ('пропустить', '-', '—', 'нет', '—'):
        additional = ''
    else:
        additional = text

    await state.update_data(additional=additional)
    data = await state.get_data()
    await state.clear()

    # Сохраняем параметры для кнопки "Ещё вариант"
    user_last_params[message.from_user.id] = data

    # Отправляем сообщение о начале генерации
    wait_msg = await message.answer("⏳ Генерирую тренировку под ваши параметры...")

    # Генерируем и отправляем тренировку
    await send_workout(message, data)

    # Удаляем временное сообщение
    await wait_msg.delete()


# Обработчик кнопки "🔄 Ещё вариант"
@router.callback_query(F.data == "again")
async def process_again(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if user_id not in user_last_params:
        await callback.message.answer("Сначала создайте тренировку через /train")
        await callback.answer()
        return

    data = user_last_params[user_id]

    # Сообщаем о начале генерации
    wait_msg = await callback.message.answer("⏳ Генерирую ещё один вариант...")

    await send_workout(callback, data, prefix="🔄 Ещё вариант ")

    await wait_msg.delete()