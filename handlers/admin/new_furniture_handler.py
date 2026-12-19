from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.crud import CrudCategory, CrudFurniture
from database.models import Category
from settings.config import ConfigBot
from states.states import NewFurnitureStates

router = Router(name="new_furniture_handler")

FINISH_TEXT = "✅ Завершить добавление"
CANCEL_TEXT = "❌ Отменить"


def _admin_panel_markup() -> InlineKeyboardMarkup:
    from keyboard.button_template import admin_kb

    builder = InlineKeyboardBuilder()
    for title, callback_data in admin_kb:
        builder.button(text=title, callback_data=callback_data)
    builder.adjust(1)
    return builder.as_markup()


def _cancel_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=CANCEL_TEXT, callback_data="cancel_furniture")
    ]])


def _photo_reply_markup() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=FINISH_TEXT)],
            [KeyboardButton(text=CANCEL_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


async def _is_admin(user_id: int) -> bool:
    # ADMIN_IDS — источник прав; upsert_user обновляет is_admin при /start и /admin_panel.
    from database.requests import is_admin
    return await is_admin(user_id)


async def _get_active_categories() -> list[Category]:
    crud = CrudCategory()
    return await crud.get_categories(active_only=True)


@router.callback_query(F.data == "new_furniture")
async def start_furniture_creation(callback: types.CallbackQuery, state: FSMContext):
    if not await _is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав.", show_alert=True)
        return

    categories = await _get_active_categories()
    if not categories:
        await callback.answer("Сначала создайте активную категорию.", show_alert=True)
        return

    builder = InlineKeyboardBuilder()
    for category in categories:
        builder.button(text=category.name, callback_data=f"newfurniture:category:{category.id}")
    builder.button(text=CANCEL_TEXT, callback_data="cancel_furniture")
    builder.adjust(1)

    await state.clear()
    await state.set_state(NewFurnitureStates.category)
    await callback.message.edit_text(
        "➕ <b>Добавление мебели</b>\n\nШаг 1/4. Выберите активную категорию:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


async def get_category(callback: types.CallbackQuery, state: FSMContext):
    if not await _is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав.", show_alert=True)
        return

    category_id = callback.data.split(":")[-1]
    category = await CrudCategory().get_category(category_id)
    if category is None or not category.is_active:
        await callback.answer("Категория не найдена или неактивна.", show_alert=True)
        return

    await state.update_data(
        category_id=category.id,
        category_name=category.name,
        category_type=category.category_type,
    )

    builder = InlineKeyboardBuilder()
    if category.category_type == "kitchen":
        builder.button(text="📏 Прямая кухня", callback_data="newfurniture:kitchen:straight")
        builder.button(text="📐 Угловая кухня", callback_data="newfurniture:kitchen:corner")
    else:
        builder.button(text="🇷🇺 Россия", callback_data="newfurniture:country:Россия")
        builder.button(text="🇹🇷 Турция", callback_data="newfurniture:country:Турция")
    builder.button(text=CANCEL_TEXT, callback_data="cancel_furniture")
    builder.adjust(1)

    await state.set_state(NewFurnitureStates.subtype)
    await callback.message.edit_text(
        f"Категория: <b>{category.name}</b>\n\n"
        "Шаг 2/4. Выберите тип кухни или страну производства:",
        reply_markup=builder.as_markup(),
    )
    await callback.answer()


@router.callback_query(NewFurnitureStates.category, F.data.startswith("newfurniture:category:"))
async def get_category_handler(callback: types.CallbackQuery, state: FSMContext):
    await get_category(callback, state)


async def _ask_description(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(NewFurnitureStates.description)
    await callback.message.edit_text(
        "Шаг 3/4. Отправьте описание мебели: название, размеры, материалы и цену.\n"
        "Допустимая длина: от 5 до 2000 символов.",
        reply_markup=_cancel_inline(),
    )
    await callback.answer()


async def get_kitchen_type(callback: types.CallbackQuery, state: FSMContext):
    if not await _is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав.", show_alert=True)
        return

    kitchen_type = callback.data.split(":")[-1]
    kitchen_types = {"straight": "Прямая кухня", "corner": "Угловая кухня"}
    if kitchen_type not in kitchen_types:
        await callback.answer("Неизвестный тип кухни.", show_alert=True)
        return

    await state.update_data(
        kitchen_type=kitchen_types[kitchen_type],
        kitchen_type_key=kitchen_type,
        country_name="Россия",
    )
    await _ask_description(callback, state)


@router.callback_query(NewFurnitureStates.subtype, F.data.startswith("newfurniture:kitchen:"))
async def get_kitchen_type_handler(callback: types.CallbackQuery, state: FSMContext):
    await get_kitchen_type(callback, state)


async def get_country(callback: types.CallbackQuery, state: FSMContext):
    if not await _is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав.", show_alert=True)
        return

    country = callback.data.split(":")[-1]
    if country not in {"Россия", "Турция"}:
        await callback.answer("Неизвестная страна производства.", show_alert=True)
        return

    await state.update_data(country_name=country, kitchen_type=None, kitchen_type_key=None)
    await _ask_description(callback, state)


@router.callback_query(NewFurnitureStates.subtype, F.data.startswith("newfurniture:country:"))
async def get_country_handler(callback: types.CallbackQuery, state: FSMContext):
    await get_country(callback, state)


@router.message(NewFurnitureStates.description)
async def get_description(message: types.Message, state: FSMContext):
    if not await _is_admin(message.from_user.id):
        await message.answer("Недостаточно прав.")
        await state.clear()
        return

    description = (message.text or "").strip()
    if not 5 <= len(description) <= 2000:
        await message.answer("⚠️ Описание должно содержать от 5 до 2000 символов.")
        return

    await state.update_data(description_new_furniture=description, photos=[])
    await state.set_state(NewFurnitureStates.photos)
    await message.answer(
        "Шаг 4/4. Отправьте от 1 до 10 фотографий мебели.\n"
        "После загрузки нажмите «Завершить добавление».",
        reply_markup=_photo_reply_markup(),
    )


async def get_photos(message: types.Message, state: FSMContext):
    """Обработчик этапа загрузки фото; принимает только фотографии Telegram."""
    if not await _is_admin(message.from_user.id):
        await message.answer("Недостаточно прав.")
        await state.clear()
        return
    if message.text == FINISH_TEXT:
        await finish_furniture_creation(message, state)
        return
    if message.text == CANCEL_TEXT:
        await cancel_and_return_to_admin(message, state)
        return
    if not message.photo:
        await message.answer("Отправьте фотографию или нажмите «Завершить добавление».")
        return
    await handle_photo(message, state)


@router.message(NewFurnitureStates.photos, F.photo)
async def handle_photo(message: types.Message, state: FSMContext):
    if not await _is_admin(message.from_user.id):
        await message.answer("Недостаточно прав.")
        await state.clear()
        return
    data = await state.get_data()
    photos = data.get("photos", [])

    if len(photos) >= 10:
        await message.answer(
            "📸 Достигнут лимит (10 фото).\n"
            "Нажмите «Завершить добавление»."
        )
        return

    photo_id = message.photo[-1].file_id
    photos.append(photo_id)
    await state.update_data(photos=photos)

    if len(photos) >= 10:
        await message.answer(
            "📸 Достигнут лимит (10 фото).\n"
            "Нажмите «Завершить добавление»."
        )
    else:
        await message.answer(
            f"✅ Фото добавлено ({len(photos)}/10)\n"
            "Отправьте ещё или нажмите «Завершить добавление»."
        )


@router.message(NewFurnitureStates.photos, F.text)
async def finish_or_cancel_text(message: types.Message, state: FSMContext):
    await get_photos(message, state)


async def save_photos_and_notify(
    message: types.Message,
    crud: CrudFurniture,
    furniture_id,
    photos: list[str],
):
    success = await crud.add_photos_to_furniture(furniture_id, photos)
    if success:
        await message.answer(
            "✅ <b>Фотографии добавлены</b>\n\n"
            "Все фотографии успешно сохранены."
        )
    else:
        await message.answer(
            "⚠️ <b>Предупреждение</b>\n\n"
            "Мебель создана, но фото не были добавлены."
        )


async def send_success_summary(
    message: types.Message,
    category: str,
    kitchen_type: str | None,
    country: str,
    photos_count: int,
    description: str,
):
    text = (
        "🪑 <b>Мебель успешно добавлена!</b>\n\n"
        f"📂 Категория: {category}\n"
        f"🍳 Тип кухни: {kitchen_type or 'Не указан'}\n"
        f"🌍 Страна: {country}\n"
        f"📸 Фотографий: {photos_count}\n\n"
        f"📝 <b>Описание:</b>\n{description}"
    )
    await message.answer(text, reply_markup=ReplyKeyboardRemove())


async def finish_furniture_creation(message: types.Message, state: FSMContext):
    if not await _is_admin(message.from_user.id):
        await message.answer("Недостаточно прав.")
        await state.clear()
        return

    data = await state.get_data()
    photos = data.get("photos", [])

    if not photos:
        await message.answer(
            "⚠️ <b>Нет фотографий</b>\n\n"
            "Пожалуйста, отправьте хотя бы одну фотографию мебели."
        )
        return

    description = data.get("description_new_furniture", "Нет описания")
    category = data.get("category_name", "Без категории")
    country = data.get("country_name", "Не указана")
    kitchen_type = data.get("kitchen_type")
    kitchen_type_key = data.get("kitchen_type_key")

    crud = CrudFurniture()
    furniture = await crud.create_furniture(
        description=description,
        category=category,
        country=country,
        subtype=kitchen_type_key,
    )

    if not furniture:
        await message.answer(
            "❌ <b>Ошибка сохранения</b>\n\n"
            "Произошла ошибка при сохранении мебели."
        )
        return

    await save_photos_and_notify(
        message=message,
        crud=crud,
        furniture_id=furniture.id,
        photos=photos,
    )
    await send_success_summary(
        message=message,
        category=category,
        kitchen_type=kitchen_type,
        country=country,
        photos_count=len(photos),
        description=description,
    )
    await state.clear()


async def cancel_and_return_to_admin(message: types.Message, state: FSMContext):
    if not await _is_admin(message.from_user.id):
        await message.answer("Недостаточно прав.")
        await state.clear()
        return
    await state.clear()
    await message.answer(
        "❌ Добавление мебели отменено.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer(
        "<b>Панель администратора</b>",
        reply_markup=_admin_panel_markup(),
    )


@router.callback_query(F.data == "cancel_furniture")
async def cancel_furniture_callback(callback: types.CallbackQuery, state: FSMContext):
    if not await _is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав.", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text("❌ Добавление мебели отменено.")
    await callback.message.answer(
        "<b>Панель администратора</b>",
        reply_markup=_admin_panel_markup(),
    )
    await callback.answer()
