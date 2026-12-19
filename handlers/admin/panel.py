from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import requests as db
from settings.config import ConfigBot
from states.states import NewCategoryStates, RemoveFurnitureStates
from keyboard.button_template import admin_kb, CATEGORY_TYPES

router = Router()

def admin_markup():
    builder = InlineKeyboardBuilder()
    for text, data in admin_kb:
        builder.button(text=text, callback_data=data)
    builder.adjust(1)
    return builder.as_markup()

async def require_admin(event) -> bool:
    if not await db.is_admin(event.from_user.id):
        if isinstance(event, Message):
            await event.answer("У вас нет доступа к административной панели.")
        else:
            await event.answer("Недостаточно прав.", show_alert=True)
        return False
    return True

@router.message(Command("admin_panel"))
async def admin_panel(message: Message, state: FSMContext):
    await db.upsert_user(message.from_user, ConfigBot.ADMIN_IDS)
    if not await require_admin(message):
        return
    await state.clear()
    await message.answer("<b>Панель администратора</b>", reply_markup=admin_markup())

@router.callback_query(F.data == "back_to_main")
async def admin_back(callback: CallbackQuery, state: FSMContext):
    if not await require_admin(callback): return
    await state.clear()
    from keyboard.button_template import start_kb
    from keyboard.keyboard_builder import make_row_inline_keyboards
    await callback.message.edit_text("Главное меню:", reply_markup=make_row_inline_keyboards(start_kb))
    await callback.answer()

@router.callback_query(F.data == "admin_home")
async def admin_home(callback: CallbackQuery, state: FSMContext):
    if not await require_admin(callback): return
    await state.clear()
    await callback.message.edit_text("<b>Панель администратора</b>", reply_markup=admin_markup())
    await callback.answer()

@router.callback_query(F.data == "new_category_furniture")
async def category_begin(callback: CallbackQuery, state: FSMContext):
    if not await require_admin(callback): return
    await state.clear()
    await state.set_state(NewCategoryStates.name_category)
    await callback.message.edit_text("Введите название новой категории:",
        reply_markup=__import__("keyboard.keyboard_builder", fromlist=["make_row_inline_keyboards"]).make_row_inline_keyboards([("❌ Отменить","cancel_category")]))
    await callback.answer()

@router.message(NewCategoryStates.name_category)
async def category_name(message: Message, state: FSMContext):
    if not await db.is_admin(message.from_user.id): return
    name = (message.text or "").strip()
    if not 2 <= len(name) <= 120:
        await message.answer("Название должно содержать от 2 до 120 символов.")
        return
    await state.update_data(name=name)
    builder = InlineKeyboardBuilder()
    for label, key in CATEGORY_TYPES:
        builder.button(text=label, callback_data=f"cat_type:{key}")
    builder.button(text="❌ Отменить", callback_data="cancel_category")
    builder.adjust(1)
    await state.set_state(NewCategoryStates.type_category)
    await message.answer("Выберите тип категории кнопкой:", reply_markup=builder.as_markup())

@router.callback_query(NewCategoryStates.type_category, F.data.startswith("cat_type:"))
async def category_type(callback: CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id): return
    key = callback.data.split(":",1)[1]
    allowed = {x[1] for x in CATEGORY_TYPES}
    if key not in allowed:
        await callback.answer("Недопустимый тип.", show_alert=True); return
    await state.update_data(category_type=key)
    await state.set_state(NewCategoryStates.description_category)
    await callback.message.edit_text("Введите описание категории или нажмите «Пропустить».",
        reply_markup=__import__("keyboard.keyboard_builder", fromlist=["make_row_inline_keyboards"]).make_row_inline_keyboards([
            ("⏭ Пропустить","skip_category_description"),("❌ Отменить","cancel_category")]))
    await callback.answer()

@router.message(NewCategoryStates.description_category)
async def category_description(message: Message, state: FSMContext):
    if not await db.is_admin(message.from_user.id): return
    description = (message.text or "").strip()
    if len(description) > 1000:
        await message.answer("Описание слишком длинное (максимум 1000 символов)."); return
    await save_category(message, state, description or None)

@router.callback_query(NewCategoryStates.description_category, F.data == "skip_category_description")
async def category_skip(callback: CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id): return
    await save_category(callback, state, None)

async def save_category(event, state, description):
    data = await state.get_data()
    obj = await db.create_category(data["name"], data["category_type"], description)
    await state.clear()
    text = "Категория успешно создана." if obj else "Категория с таким названием уже существует."
    if isinstance(event, Message):
        await event.answer(text, reply_markup=admin_markup())
    else:
        await event.message.edit_text(text, reply_markup=admin_markup())
        await event.answer()

@router.callback_query(F.data == "cancel_category")
async def cancel_category(callback: CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id): return
    await state.clear()
    await callback.message.edit_text("Создание категории отменено.", reply_markup=admin_markup())
    await callback.answer()

@router.callback_query(F.data == "list_categories_furniture")
async def categories_list(callback: CallbackQuery):
    if not await require_admin(callback): return
    categories = await db.list_categories(active_only=False)
    text = "<b>Категории:</b>\n" + ("\n".join(f"• {c.name} ({c.category_type}) — {'активна' if c.is_active else 'неактивна'}" for c in categories) or "Категорий пока нет.")
    await callback.message.edit_text(text, reply_markup=__import__("keyboard.keyboard_builder", fromlist=["make_row_inline_keyboards"]).make_row_inline_keyboards([("🔙 В админ-панель","admin_home")]))
    await callback.answer()

@router.callback_query(F.data == "remove_furniture")
async def remove_begin(callback: CallbackQuery, state: FSMContext):
    if not await require_admin(callback): return
    items = await db.list_all_furniture()
    if not items:
        await callback.answer("В каталоге пока нет товаров.", show_alert=True); return
    builder = InlineKeyboardBuilder()
    for item in items[:50]:
        builder.button(text=item.description.splitlines()[0][:45], callback_data=f"delitem:{item.id}")
    builder.button(text="🔙 Назад", callback_data="admin_home")
    builder.adjust(1)
    await state.set_state(RemoveFurnitureStates.select_furniture)
    await callback.message.edit_text("Выберите товар для удаления:", reply_markup=builder.as_markup())
    await callback.answer()

@router.callback_query(RemoveFurnitureStates.select_furniture, F.data.startswith("delitem:"))
async def remove_confirm(callback: CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id): return
    item_id = callback.data.split(":",1)[1]
    ok = await db.delete_furniture(item_id)
    await state.clear()
    await callback.message.edit_text("Товар удалён." if ok else "Товар не найден.", reply_markup=admin_markup())
    await callback.answer()

@router.callback_query(F.data == "cooperation_requests")
async def cooperation_requests(callback: CallbackQuery):
    if not await require_admin(callback): return
    requests = await db.list_cooperation_requests()
    if not requests:
        text = "Новых заявок нет."
    else:
        text = "<b>Последние заявки:</b>\n\n" + "\n\n".join(
            f"#{r.id[:8]} · {r.created_at:%d.%m.%Y %H:%M}\n"
            f"Telegram ID: {r.telegram_id} · @{r.username or 'нет'}\n"
            f"Статус: {r.status}\n{r.message[:500]}"
            for r in requests)
    await callback.message.edit_text(text, reply_markup=__import__("keyboard.keyboard_builder", fromlist=["make_row_inline_keyboards"]).make_row_inline_keyboards([("🔙 В админ-панель","admin_home")]))
    await callback.answer()
