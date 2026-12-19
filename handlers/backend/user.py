from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from database import requests as db
from settings.config import ConfigBot
from states.states import CooperationStates
from utils.navigation import push_path, pop_path, current_path, clear_path

router = Router()
PAGE_SIZE = 5

def back_button(data="nav_back"):
    return InlineKeyboardButton(text="🔙 Назад", callback_data=data)

async def build_home_markup():
    builder = InlineKeyboardBuilder()
    for category in await db.list_categories():
        builder.button(text=category.name, callback_data=f"cat:{category.id}")
    builder.button(text="🏢 О компании / Контакты", callback_data="about")
    builder.button(text="🤝 Сотрудничество", callback_data="cooperation")
    builder.adjust(1)
    return builder.as_markup()

async def main_menu(target, edit=False):
    text = f"<b>{ConfigBot.COMPANY_NAME}</b>\nДобро пожаловать! Выберите категорию мебели или раздел:"
    markup = await build_home_markup()
    if edit:
        await target.message.edit_text(text, reply_markup=markup)
    else:
        await target.answer(text, reply_markup=markup)

@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(message.from_user, ConfigBot.ADMIN_IDS)
    clear_path(message.from_user.id)
    await message.answer(
        f"<b>{ConfigBot.COMPANY_NAME}</b>\nДобро пожаловать! Выберите категорию мебели или раздел:",
        reply_markup=await build_home_markup()
    )

@router.callback_query(F.data == "catalog")
async def catalog(callback: CallbackQuery):
    categories = await db.list_categories()
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat.name, callback_data=f"cat:{cat.id}")
    builder.button(text="🔙 Назад", callback_data="nav_home")
    builder.adjust(1)
    await callback.message.edit_text("Выберите категорию мебели:", reply_markup=builder.as_markup())
    clear_path(callback.from_user.id)
    push_path(callback.from_user.id, {"level": "catalog"})
    await callback.answer()

@router.callback_query(F.data.startswith("cat:"))
async def open_category(callback: CallbackQuery):
    category_id = callback.data.split(":", 1)[1]
    category = await db.get_category(category_id)
    if not category:
        await callback.answer("Категория недоступна.", show_alert=True)
        return
    push_path(callback.from_user.id, {"level": "category", "category_id": category_id})
    builder = InlineKeyboardBuilder()
    if category.category_type == "kitchen":
        builder.button(text="📏 Прямая кухня", callback_data=f"sub:{category_id}:straight")
        builder.button(text="📐 Угловая кухня", callback_data=f"sub:{category_id}:corner")
    elif category.category_type in {"bedroom", "soft", "tables"}:
        builder.button(text="🇷🇺 Россия", callback_data=f"country:{category_id}:Россия")
        builder.button(text="🇹🇷 Турция", callback_data=f"country:{category_id}:Турция")
    else:
        await show_products(callback, category_id, None, None, 0, edit=True)
        await callback.answer()
        return
    builder.button(text="🔙 Назад", callback_data="nav_back")
    builder.adjust(1)
    await callback.message.edit_text(f"<b>{category.name}</b>\nВыберите вариант:", reply_markup=builder.as_markup())
    await callback.answer()

@router.callback_query(F.data.startswith("sub:"))
async def kitchen_subtype(callback: CallbackQuery):
    _, category_id, subtype = callback.data.split(":")
    await show_products(callback, category_id, None, subtype, 0, edit=True)
    await callback.answer()

@router.callback_query(F.data.startswith("country:"))
async def country_filter(callback: CallbackQuery):
    _, category_id, country = callback.data.split(":", 2)
    await show_products(callback, category_id, country, None, 0, edit=True)
    await callback.answer()

async def show_products(callback, category_id, country, subtype, page, edit=False):
    category = await db.get_category(category_id)
    total = await db.count_furniture(category_id, country, subtype)
    items = await db.get_furniture_page(category_id, country, subtype, page * PAGE_SIZE, PAGE_SIZE)
    builder = InlineKeyboardBuilder()
    for item in items:
        label = item.description.splitlines()[0][:55]
        builder.button(text=label, callback_data=f"item:{item.id}:{page}:{country or '-'}:{subtype or '-'}")
    if page > 0:
        builder.button(text="⬅️ Предыдущая", callback_data=f"page:{category_id}:{page-1}:{country or '-'}:{subtype or '-'}")
    if (page + 1) * PAGE_SIZE < total:
        builder.button(text="Следующая ➡️", callback_data=f"page:{category_id}:{page+1}:{country or '-'}:{subtype or '-'}")
    builder.button(text="🔙 Назад", callback_data="nav_back")
    builder.adjust(1)
    title = category.name if category else "Каталог"
    filters = " · ".join(x for x in [country, {"straight":"Прямая кухня","corner":"Угловая кухня"}.get(subtype)] if x)
    text = f"<b>{title}</b>{(' — ' + filters) if filters else ''}\nНайдено товаров: {total}"
    if not items:
        text += "\nПока товаров в этом разделе нет."
    if edit:
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
    else:
        await callback.message.answer(text, reply_markup=builder.as_markup())
    push_path(callback.from_user.id, {"level":"products","category_id":category_id,
        "country":country,"subtype":subtype,"page":page})

@router.callback_query(F.data.startswith("page:"))
async def paginate(callback: CallbackQuery):
    _, cid, page, country, subtype = callback.data.split(":")
    await show_products(callback, cid, None if country == "-" else country,
                        None if subtype == "-" else subtype, int(page), edit=True)
    await callback.answer()

@router.callback_query(F.data.startswith("item:"))
async def product_card(callback: CallbackQuery):
    _, item_id, page, country, subtype = callback.data.split(":")
    item = await db.get_furniture(item_id)
    if not item:
        await callback.answer("Товар уже недоступен.", show_alert=True)
        return
    details = (f"<b>{item.category_name}</b>\n{item.description}\n\n"
               f"Страна производства: {item.country_origin}\n"
               f"Тип: { {'straight':'Прямая кухня','corner':'Угловая кухня'}.get(item.subtype, '—') }\n"
               f"Добавлено: {item.created_at:%d.%m.%Y}\n"
               f"Менеджер: {ConfigBot.MANAGER_CONTACT}")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Назад к товарам", callback_data=f"page:{item.category_id}:{page}:{country}:{subtype}")
    media = item.photos[:10]
    if media:
        # Send photos as a media group; the description and navigation follow as a separate message.
        from aiogram.types import InputMediaPhoto
        await callback.message.answer_media_group(
            [InputMediaPhoto(media=p.file_path) for p in media]
        )
    await callback.message.answer(details, reply_markup=builder.as_markup())
    await callback.answer()

@router.callback_query(F.data == "nav_back")
async def nav_back(callback: CallbackQuery):
    node = pop_path(callback.from_user.id)
    if not node or node["level"] == "catalog":
        await catalog(callback)
        return
    if node["level"] == "category":
        await catalog(callback)
        return
    if node["level"] == "products":
        category = await db.get_category(node["category_id"])
        if category and category.category_type in {"kitchen","bedroom","soft","tables"}:
            # Reopen category's filter selection.
            builder = InlineKeyboardBuilder()
            if category.category_type == "kitchen":
                builder.button(text="📏 Прямая кухня", callback_data=f"sub:{category.id}:straight")
                builder.button(text="📐 Угловая кухня", callback_data=f"sub:{category.id}:corner")
            else:
                builder.button(text="🇷🇺 Россия", callback_data=f"country:{category.id}:Россия")
                builder.button(text="🇹🇷 Турция", callback_data=f"country:{category.id}:Турция")
            builder.button(text="🔙 Назад", callback_data="nav_back")
            builder.adjust(1)
            await callback.message.edit_text(f"<b>{category.name}</b>\nВыберите вариант:", reply_markup=builder.as_markup())
        else:
            await catalog(callback)
        await callback.answer()
        return
    await catalog(callback)

@router.callback_query(F.data == "nav_home")
async def nav_home(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    clear_path(callback.from_user.id)
    await callback.message.edit_text(f"<b>{ConfigBot.COMPANY_NAME}</b>\nВыберите категорию мебели или раздел:",
                                     reply_markup=await build_home_markup())
    await callback.answer()

@router.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    from keyboard.keyboard_builder import make_row_inline_keyboards
    await callback.message.edit_text(
        f"<b>{ConfigBot.COMPANY_NAME}</b>\nМебель для вашего дома.\n\n{ConfigBot.COMPANY_CONTACT}\nМенеджер: {ConfigBot.MANAGER_CONTACT}",
        reply_markup=make_row_inline_keyboards([("🔙 Назад", "nav_home")]))
    await callback.answer()

@router.callback_query(F.data == "cooperation")
async def cooperation_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CooperationStates.message)
    from keyboard.keyboard_builder import make_row_inline_keyboards
    await callback.message.edit_text("Опишите ваше предложение по сотрудничеству одним сообщением.",
        reply_markup=make_row_inline_keyboards([("❌ Отменить", "cooperation_cancel")]))
    await callback.answer()

@router.message(CooperationStates.message)
async def cooperation_submit(message: Message, state: FSMContext):
    if not message.text or len(message.text.strip()) < 5:
        await message.answer("Пожалуйста, напишите более подробное сообщение (минимум 5 символов).")
        return
    await db.create_cooperation_request(message.from_user.id, message.from_user.username, message.text.strip())
    await state.clear()
    await message.answer("Спасибо! Заявка отправлена. Мы свяжемся с вами.")

@router.callback_query(F.data == "cooperation_cancel")
async def cooperation_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Заявка отменена.")
    await callback.answer()
