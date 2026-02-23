import logging
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from keyboards.reply import (
    main_menu, gender_kb, experience_kb, profile_goal_kb,
    back_main_kb, trainings_per_week_kb, equipment_kb
)
from database.db import Database

router = Router()
logger = logging.getLogger(__name__)

# Чёрный список мата (начальный)
BAD_WORDS = [
    "хуй", "пизда", "блядь", "ебать", "нахуй", "сука", "гандон",
    "мудак", "долбоеб", "пидор", "пиздец", "ебаный", "ёбаный",
]

def contains_bad_words(text: str) -> bool:
    lower_text = text.lower()
    for word in BAD_WORDS:
        if word in lower_text:
            return True
    return False

class ProfileStates(StatesGroup):
    gender = State()
    age = State()
    experience = State()
    goal = State()
    trainings_per_week = State()
    equipment = State()
    health_issues = State()
    disclaimer = State()

# Порядок состояний для навигации "Назад"
STATE_ORDER = [
    ProfileStates.gender,
    ProfileStates.age,
    ProfileStates.experience,
    ProfileStates.goal,
    ProfileStates.trainings_per_week,
    ProfileStates.equipment,
    ProfileStates.health_issues,
    ProfileStates.disclaimer
]

@router.message(Command('profile'))
@router.message(F.text == '⚙️ Профиль')
async def cmd_profile(message: Message, state: FSMContext):
    user_id = message.from_user.id
    db: Database = message.bot.db
    profile = await db.get_user_profile(user_id)

    if not profile:
        await state.set_state(ProfileStates.gender)
        await message.answer(
            "Давайте создадим ваш профиль. Это займёт пару минут.\n\nВыберите ваш пол:",
            reply_markup=gender_kb()
        )
        return

    text = await format_profile(message, profile)
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Изменить профиль", callback_data="edit_profile")
    builder.button(text="❌ Закрыть", callback_data="close_profile")
    builder.adjust(1)

    await message.answer(
        text,
        reply_markup=builder.as_markup(),
        parse_mode='HTML'
    )

async def format_profile(message: Message, profile: dict) -> str:
    gender = "Мужской" if profile.get('gender') == 'male' else "Женский" if profile.get('gender') == 'female' else "не указан"
    age = profile.get('age', 'не указан')
    exp = profile.get('experience', 'не указан')
    goal = profile.get('goal', 'не указана')
    health = profile.get('health_issues', {}).get('text', 'нет')
    disclaimer = "✅ Принят" if profile.get('disclaimer_accepted') else "❌ Не принят"
    trainings = profile.get('trainings_per_week', 'не указано')

    # Получаем статистику за неделю
    db = message.bot.db
    weekly_count = await db.get_weekly_workouts_count(message.from_user.id)
    plan = f"{weekly_count} из {trainings}" if trainings != 'не указано' else f"{weekly_count} (план не указан)"

    return (
        f"<b>👤 Ваш профиль</b>\n\n"
        f"• Пол: {gender}\n"
        f"• Возраст: {age}\n"
        f"• Уровень: {exp}\n"
        f"• Цель: {goal}\n"
        f"• Тренировок в неделю: {trainings}\n"
        f"• Выполнено на этой неделе: {plan}\n"
        f"• Проблемы со здоровьем: {health}\n"
        f"• Отказ от ответственности: {disclaimer}"
    )

@router.callback_query(F.data == "edit_profile")
async def edit_profile_callback(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await state.set_state(ProfileStates.gender)
    await callback.message.answer(
        "Выберите ваш пол:",
        reply_markup=gender_kb()
    )
    await callback.answer()

@router.callback_query(F.data == "close_profile")
async def close_profile_callback(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer("Главное меню:", reply_markup=main_menu())
    await callback.answer()

# ----- Обработчики FSM -----
@router.message(ProfileStates.gender, F.text.in_(['Мужской', 'Женский']))
async def process_gender(message: Message, state: FSMContext):
    gender = 'male' if message.text == 'Мужской' else 'female'
    await state.update_data(gender=gender)
    await state.set_state(ProfileStates.age)
    await message.answer(
        "Сколько вам лет? (введите число)",
        reply_markup=back_main_kb()
    )

@router.message(ProfileStates.age)
async def process_age(message: Message, state: FSMContext):
    text = message.text.strip()
    if text == '🏠 Главное меню':
        await state.clear()
        await message.answer("Главное меню:", reply_markup=main_menu())
        return

    if not text.isdigit():
        await message.answer("Пожалуйста, введите число (например, 25).")
        return

    age = int(text)
    if age < 10 or age > 100:
        await message.answer("Возраст должен быть от 10 до 100 лет.")
        return

    await state.update_data(age=age)
    await state.set_state(ProfileStates.experience)
    await message.answer(
        "Ваш уровень подготовки?",
        reply_markup=experience_kb()
    )

@router.message(ProfileStates.experience, F.text.in_(['Новичок', 'Средний', 'Продвинутый']))
async def process_experience(message: Message, state: FSMContext):
    exp_map = {
        'Новичок': 'beginner',
        'Средний': 'intermediate',
        'Продвинутый': 'advanced'
    }
    await state.update_data(experience=exp_map[message.text])
    await state.set_state(ProfileStates.goal)
    await message.answer(
        "Ваша основная цель?",
        reply_markup=profile_goal_kb()
    )

@router.message(ProfileStates.goal, F.text.in_(['Похудение', 'Набор массы', 'Поддержание формы']))
async def process_goal(message: Message, state: FSMContext):
    goal_map = {
        'Похудение': 'weight_loss',
        'Набор массы': 'mass_gain',
        'Поддержание формы': 'maintenance'
    }
    await state.update_data(goal=goal_map[message.text])
    await state.set_state(ProfileStates.trainings_per_week)
    await message.answer(
        "Сколько раз в неделю вы планируете тренироваться? (выберите число от 1 до 7)",
        reply_markup=trainings_per_week_kb()
    )

@router.message(ProfileStates.trainings_per_week, F.text.in_([str(i) for i in range(1, 8)]))
async def process_trainings_per_week(message: Message, state: FSMContext):
    await state.update_data(trainings_per_week=int(message.text))
    # Инициализируем пустой список инвентаря
    await state.update_data(equipment=[])
    await state.set_state(ProfileStates.equipment)
    await message.answer(
        "Какой инвентарь у вас есть? Вы можете выбирать несколько вариантов, нажимая на кнопки. Когда закончите, нажмите '✅ Готово'.",
        reply_markup=equipment_kb()
    )

@router.message(ProfileStates.equipment)
async def process_equipment(message: Message, state: FSMContext):
    text = message.text.strip()
    data = await state.get_data()
    equipment_list = data.get('equipment', [])

    if text == '✅ Готово (завершить выбор)':
        if not equipment_list:
            await message.answer("Выберите хотя бы один вариант инвентаря или нажмите 'Без инвентаря'.")
            return
        await state.update_data(equipment=equipment_list)
        await state.set_state(ProfileStates.health_issues)
        await message.answer(
            "Есть ли у вас проблемы со здоровьем? ...",
            reply_markup=back_main_kb()
        )
        return

    if text == '◀️ Назад':
        await state.set_state(ProfileStates.trainings_per_week)
        await message.answer(
            "Сколько раз в неделю вы планируете тренироваться?",
            reply_markup=trainings_per_week_kb()
        )
        return

    if text == '🏠 Главное меню':
        await state.clear()
        db = message.bot.db
        remaining = await db.get_remaining_free_trials(message.from_user.id)
        await message.answer(
            f"Главное меню. Осталось {remaining} бесплатных тренировок.",
            reply_markup=main_menu()
        )
        return

    # Обработка кнопок инвентаря
    # Сохраняем текст кнопки как значение
    if text in ['🏋️‍♂️ Тренажёрный зал (полный доступ)',
                '🏋️ Штанга', '🥌 Гантели разборные',
                '🏋️ Скамья', '🔄 Турник',
                '🥊 Брусья', '⛓️ Резиновые петли',
                '🧘‍♂️ Коврик', '🎯 Скакалка',
                '⚙️ Фитбол', '💪 Эспандер',
                '📦 Другой инвентарь (укажите вручную)',
                '🧘‍♂️ Без инвентаря (только вес тела)']:
        if text not in equipment_list:
            equipment_list.append(text)
            await state.update_data(equipment=equipment_list)
            await message.answer(f"✅ Добавлено: {text}")
        else:
            await message.answer(f"⚠️ {text} уже есть в списке.")
    else:
        # Если пользователь ввёл что-то своё (например, для "Другой инвентарь")
        # Можно разрешить ввод произвольного текста, но тогда надо как-то отделить.
        # Для простоты пока запретим.
        await message.answer("Пожалуйста, пользуйтесь кнопками.")

@router.message(ProfileStates.health_issues)
async def process_health_issues(message: Message, state: FSMContext):
    text = message.text.strip()
    if text == '🏠 Главное меню':
        await state.clear()
        await message.answer("Главное меню:", reply_markup=main_menu())
        return

    health_data = {"text": "", "keywords": [], "validated": False}

    if text.lower() in ('-', '—', 'нет', 'пропустить'):
        health_data["text"] = ""
    else:
        if contains_bad_words(text):
            await message.answer(
                "Пожалуйста, избегайте нецензурной лексики. Опишите проблему корректно."
            )
            return
        health_data["text"] = text
        health_data["keywords"] = []
        health_data["validated"] = True

    await state.update_data(health_issues=health_data)
    await state.set_state(ProfileStates.disclaimer)

    disclaimer_text = (
        "⚠️ <b>Важное предупреждение</b>\n\n"
        "Перед началом любых тренировок рекомендуется проконсультироваться с врачом. "
        "Вы несёте полную ответственность за своё здоровье и безопасность во время выполнения упражнений. "
        "Программа составляется искусственным интеллектом и может не учитывать все индивидуальные особенности.\n\n"
        "Подтверждаете ли вы, что ознакомлены и принимаете это?"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Принимаю", callback_data="accept_disclaimer")
    builder.button(text="❌ Отмена", callback_data="cancel_disclaimer")
    builder.adjust(1)

    await message.answer(
        disclaimer_text,
        reply_markup=builder.as_markup(),
        parse_mode='HTML'
    )

@router.callback_query(F.data == "accept_disclaimer")
async def accept_disclaimer(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = callback.from_user.id
    db = callback.bot.db
    data['disclaimer_accepted'] = True
    await db.save_user_profile(user_id, data)
    remaining = await db.get_remaining_free_trials(user_id)
    await callback.message.edit_text("✅ Профиль успешно сохранён!")
    await callback.message.answer(
        f"🏠 Главное меню. Осталось {remaining} бесплатных тренировок.",
        reply_markup=main_menu()
    )
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "cancel_disclaimer")
async def cancel_disclaimer(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "❌ Вы отказались от принятия условий.\n\n"
        "К сожалению, без подтверждения согласия использование бота невозможно.\n"
        "Если вы передумали, нажмите кнопку ниже, чтобы начать заново."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Создать профиль", callback_data="restart_profile")
    await callback.message.answer(
        "Начать заново?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

@router.callback_query(F.data == "restart_profile")
async def restart_profile(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await state.set_state(ProfileStates.gender)
    await callback.message.answer(
        "Выберите ваш пол:",
        reply_markup=gender_kb()
    )
    await callback.answer()

# Обработчик навигации "Назад"
@router.message(StateFilter(ProfileStates), F.text == '◀️ Назад')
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

    if prev_state == ProfileStates.gender:
        text = "Выберите ваш пол:"
        kb = gender_kb()
    elif prev_state == ProfileStates.age:
        text = "Сколько вам лет?"
        kb = back_main_kb()
    elif prev_state == ProfileStates.experience:
        text = "Ваш уровень подготовки?"
        kb = experience_kb()
    elif prev_state == ProfileStates.goal:
        text = "Ваша основная цель?"
        kb = profile_goal_kb()
    elif prev_state == ProfileStates.trainings_per_week:
        text = "Сколько раз в неделю вы планируете тренироваться?"
        kb = trainings_per_week_kb()
    elif prev_state == ProfileStates.equipment:                # ← добавить этот блок
        text = "Какой инвентарь у вас есть? Вы можете выбирать несколько вариантов. Когда закончите, нажмите '✅ Готово'."
        kb = equipment_kb()
    elif prev_state == ProfileStates.health_issues:
        text = "Есть ли у вас проблемы со здоровьем?"
        kb = back_main_kb()
    else:
        text = "Вернулись на шаг назад."
        kb = back_main_kb()

    await message.answer(text, reply_markup=kb)