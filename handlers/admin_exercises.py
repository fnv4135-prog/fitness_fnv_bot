from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import Message
from config import ADMIN_IDS
from keyboards.reply import main_menu, cancel_kb

router = Router()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

class AddExerciseStates(StatesGroup):
    name = State()
    name_en = State()
    group_name = State()
    projection = State()
    equipment = State()
    difficulty = State()
    joints = State()
    contraindications = State()
    description = State()
    body_part = State()
    mechanics = State()
    force_type = State()
    rating = State()
    common_mistakes = State()
    confirm = State()

# Словарь с подсказками для каждого поля
FIELD_HINTS = {
    'name': 'Введите название упражнения на русском (например, "Жим лёжа").',
    'name_en': 'Введите английское название (например, "barbell bench press").',
    'group_name': 'Выберите группу: жимовые, тяговые, приседания, махи, сгибания/разгибания, кора, кардио.',
    'projection': 'Выберите проекцию: вертикальная, горизонтальная, фронтальная.',
    'equipment': 'Укажите инвентарь через запятую (например: штанга, гантели, тренажёр, вес тела).',
    'difficulty': 'Выберите сложность: базовое, изолированное.',
    'joints': 'Укажите основные суставы через запятую (например: плечевой, локтевой).',
    'contraindications': 'Укажите противопоказания через запятую (например: колени, спина). Если нет – оставьте прочерк.',
    'description': 'Введите краткое описание техники (1-2 предложения).',
    'body_part': 'Укажите группы мышц через запятую (например: грудь, трицепс, плечи).',
    'mechanics': 'Повторите сложность (базовое/изолированное).',
    'force_type': 'Укажите тип усилия: жимовое, тяговое, разгибание, сгибание.',
    'rating': 'Укажите рейтинг (число от 1 до 5, например 4.5).',
    'common_mistakes': 'Перечислите частые ошибки через запятую.'
}

# Начало добавления упражнения
@router.message(Command('add_exercise'))
async def cmd_add_exercise(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.set_state(AddExerciseStates.name)
    await message.answer(FIELD_HINTS['name'], reply_markup=cancel_kb())

# Обработчики для каждого поля (обобщённый)
async def process_field(message: Message, state: FSMContext, field: str, next_state):
    text = message.text.strip()
    # Здесь можно добавить валидацию
    await state.update_data({field: text})
    await state.set_state(next_state)
    hint = FIELD_HINTS.get(next_state, 'Следующий шаг.')
    await message.answer(hint, reply_markup=cancel_kb())

# Регистрируем обработчики для каждого состояния (можно через декоратор, но для краткости покажу схему)
# В реальности нужно 15 почти одинаковых функций, их можно сгенерировать циклом,
# но проще написать вручную, чтобы было понятно.

@router.message(AddExerciseStates.name)
async def process_name(message: Message, state: FSMContext):
    await process_field(message, state, 'name', AddExerciseStates.name_en)

@router.message(AddExerciseStates.name_en)
async def process_name_en(message: Message, state: FSMContext):
    await process_field(message, state, 'name_en', AddExerciseStates.group_name)

# ... аналогично для всех состояний до confirm

@router.message(AddExerciseStates.common_mistakes)
async def process_common_mistakes(message: Message, state: FSMContext):
    await process_field(message, state, 'common_mistakes', AddExerciseStates.confirm)

# Подтверждение
@router.message(AddExerciseStates.confirm)
async def process_confirm(message: Message, state: FSMContext):
    if message.text.lower() == 'да':
        data = await state.get_data()
        # Сохраняем в БД
        async with message.bot.db.pool.acquire() as conn:
            await conn.execute('''
                INSERT INTO exercises (
                    name, name_en, group_name, projection, equipment,
                    difficulty, joints, contraindications, description,
                    body_part, mechanics, force_type, rating, common_mistakes
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
            ''',
            data['name'], data['name_en'], data['group_name'], data['projection'],
            data['equipment'].split(','), data['difficulty'],
            data['joints'].split(','), data['contraindications'].split(','),
            data['description'], data['body_part'].split(','), data['mechanics'],
            data['force_type'], float(data['rating']), data['common_mistakes'].split(',')
            )
        await message.answer("✅ Упражнение добавлено!", reply_markup=main_menu())
        await state.clear()
    else:
        await message.answer("Отменено.", reply_markup=main_menu())
        await state.clear()

# Отмена
@router.message(StateFilter(AddExerciseStates), F.text == '❌ Отмена')
async def cancel_add(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Добавление упражнения отменено.", reply_markup=main_menu())