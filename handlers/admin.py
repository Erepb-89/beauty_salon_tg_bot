"""
Telegram-админка для управления услугами и товарами.
Доступна только пользователю с MASTER_CHAT_ID.
"""
import logging
import re

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import config
from database import get_session
from database import repo
from keyboards.admin_kb import (
    admin_main_menu,
    admin_bookings_menu,
    admin_booking_detail,
    admin_product_categories,
    admin_product_detail,
    admin_product_edit_fields,
    admin_product_list,
    admin_service_categories,
    admin_service_detail,
    admin_service_edit_fields,
    admin_service_list,
    cancel_kb,
)
from states import AdminAddItem, AdminEditItem

log = logging.getLogger(__name__)
router = Router()

# ---------------------------------------------------------------------------
# Фильтр доступа
# ---------------------------------------------------------------------------

def _is_master(user_id: int) -> bool:
    return user_id == config.MASTER_CHAT_ID


# ---------------------------------------------------------------------------
# Вход в админку
# ---------------------------------------------------------------------------

@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not _is_master(message.from_user.id):
        return
    await message.answer("🔧 Панель администратора", reply_markup=admin_main_menu())


@router.callback_query(F.data == "adm_back")
async def adm_back(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    await state.clear()
    await callback.message.edit_text("🔧 Панель администратора", reply_markup=admin_main_menu())
    await callback.answer()


@router.callback_query(F.data == "adm_cancel")
async def adm_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    await state.clear()
    await callback.message.edit_text("🔧 Панель администратора", reply_markup=admin_main_menu())
    await callback.answer("Отменено")


# ---------------------------------------------------------------------------
# Записи клиентов
# ---------------------------------------------------------------------------

_STATUS_LABELS = {"new": "🔔 Новая", "done": "✅ Обработана", "cancelled": "❌ Отменена"}


def _booking_text(b) -> str:
    contact = f"📱 {b.phone}" if b.phone else (f"@{b.username}" if b.username else "—")
    msg_line = f"\n💬 {b.message}" if b.message else ""
    dt = b.created_at.strftime("%d.%m.%Y %H:%M")
    status = _STATUS_LABELS.get(b.status, b.status)
    return (
        f"<b>#{b.id}</b> · {status}\n"
        f"👤 {b.full_name}\n"
        f"📞 {contact}"
        f"{msg_line}\n"
        f"🕐 {dt}"
    )


@router.callback_query(F.data == "adm_bookings")
async def adm_bookings(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    await callback.message.edit_text(
        "📅 <b>Записи клиентов</b>\n\nВыберите период:",
        reply_markup=admin_bookings_menu(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_blist_"))
async def adm_blist(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    period = callback.data[10:]  # "new", "7", "30"

    async with get_session() as session:
        if period == "new":
            bookings = await repo.get_bookings_new(session)
            title = "🔔 Новые заявки"
        else:
            days = int(period)
            bookings = await repo.get_bookings_period(session, days)
            title = f"📋 Заявки за {days} дней"

    if not bookings:
        await callback.answer("Заявок нет", show_alert=True)
        return

    lines = [f"<b>{title}</b> ({len(bookings)} шт.)\n"]
    for b in bookings:
        lines.append(_booking_text(b))
        lines.append("")  # пустая строка между записями

    # Telegram ограничивает сообщение ~4096 символами; обрезаем при необходимости
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n\n…(показаны не все)"

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    # Кнопки для открытия каждой записи
    buttons = [
        [InlineKeyboardButton(
            text=f"#{b.id} {b.full_name[:20]} · {_STATUS_LABELS.get(b.status, b.status)}",
            callback_data=f"adm_booking_{b.id}",
        )]
        for b in bookings
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="adm_bookings")])

    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_booking_"))
async def adm_booking_card(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    booking_id = int(callback.data[12:])
    async with get_session() as session:
        b = await repo.get_booking(session, booking_id)
    if not b:
        await callback.answer("Запись не найдена", show_alert=True)
        return
    await callback.message.edit_text(
        _booking_text(b),
        reply_markup=admin_booking_detail(b.id, b.status),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_bstatus_"))
async def adm_bstatus(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    # adm_bstatus_{id}_{status}
    _, _, raw_id, new_status = callback.data.split("_", 3)
    booking_id = int(raw_id)
    async with get_session() as session:
        b = await repo.set_booking_status(session, booking_id, new_status)
    if not b:
        await callback.answer("Не найдено", show_alert=True)
        return
    label = _STATUS_LABELS.get(new_status, new_status)
    await callback.answer(f"Статус изменён: {label}")
    await callback.message.edit_text(
        _booking_text(b),
        reply_markup=admin_booking_detail(b.id, b.status),
    )


# ---------------------------------------------------------------------------
# Услуги — список категорий
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "adm_services")
async def adm_services(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    async with get_session() as session:
        categories = await repo.get_service_categories(session)
    await callback.message.edit_text(
        "🛠 <b>Услуги</b> — категории:", reply_markup=admin_service_categories(categories)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_scat_"))
async def adm_scat(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[9:]

    if slug == "new":
        await state.set_state(AdminAddItem.new_category_name)
        await state.update_data(item_type="service")
        await callback.message.edit_text(
            "Введите название новой категории услуг:", reply_markup=cancel_kb()
        )
        await callback.answer()
        return

    async with get_session() as session:
        cat = await repo.get_service_category(session, slug)
        if not cat:
            await callback.answer("Категория не найдена", show_alert=True)
            return
        # загружаем все услуги (включая скрытые) для админки
        from sqlalchemy import select
        from database.models import Service
        result = await session.execute(
            select(Service).where(Service.category_id == cat.id).order_by(Service.id)
        )
        services = list(result.scalars().all())

    await callback.message.edit_text(
        f"🛠 Категория: <b>{cat.name}</b>",
        reply_markup=admin_service_list(services, slug),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Услуги — карточка
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("adm_svc_"))
async def adm_svc_detail(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[8:]
    async with get_session() as session:
        svc = await repo.get_service(session, slug)
    if not svc:
        await callback.answer("Не найдено", show_alert=True)
        return
    status = "🟢 Активна" if svc.is_active else "🔴 Скрыта"
    text = (
        f"<b>{svc.name}</b> [{status}]\n\n"
        f"{svc.description}\n\n"
        f"⏱ {svc.duration}\n"
        f"💰 {svc.price}"
    )
    await callback.message.edit_text(text, reply_markup=admin_service_detail(svc))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_stoggle_"))
async def adm_stoggle(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[12:]
    async with get_session() as session:
        svc = await repo.toggle_service(session, slug)
    if not svc:
        await callback.answer("Не найдено", show_alert=True)
        return
    state_str = "показана" if svc.is_active else "скрыта"
    await callback.answer(f'Услуга "{svc.name}" {state_str}')
    # обновляем карточку
    status = "🟢 Активна" if svc.is_active else "🔴 Скрыта"
    text = (
        f"<b>{svc.name}</b> [{status}]\n\n"
        f"{svc.description}\n\n"
        f"⏱ {svc.duration}\n"
        f"💰 {svc.price}"
    )
    await callback.message.edit_text(text, reply_markup=admin_service_detail(svc))


# ---------------------------------------------------------------------------
# Услуги — добавление
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("adm_sadd_"))
async def adm_sadd_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    cat_slug = callback.data[9:]
    await state.set_state(AdminAddItem.entering_name)
    await state.update_data(item_type="service", cat_slug=cat_slug)
    await callback.message.edit_text("Введите название услуги:", reply_markup=cancel_kb())
    await callback.answer()


# ---------------------------------------------------------------------------
# Услуги — редактирование
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("adm_sedit_"))
async def adm_sedit(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[10:]
    await callback.message.edit_text(
        "Выберите поле для изменения:", reply_markup=admin_service_edit_fields(slug)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_sefield_"))
async def adm_sefield(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    # adm_sefield_{slug}_{field}
    parts = callback.data[12:].rsplit("_", 1)
    slug, field = parts[0], parts[1]
    await state.set_state(AdminEditItem.entering_value)
    await state.update_data(item_type="service", slug=slug, field=field)
    field_labels = {
        "name": "название",
        "description": "описание",
        "price": "цену",
        "duration": "длительность",
        "photo": "фото (отправьте изображение)",
    }
    await callback.message.edit_text(
        f"Введите новое {field_labels.get(field, field)}:",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Товары — список категорий
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "adm_products")
async def adm_products(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    async with get_session() as session:
        categories = await repo.get_product_categories(session)
    await callback.message.edit_text(
        "🛍 <b>Товары</b> — категории:", reply_markup=admin_product_categories(categories)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_pcat_"))
async def adm_pcat(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[9:]

    if slug == "new":
        await state.set_state(AdminAddItem.new_category_name)
        await state.update_data(item_type="product")
        await callback.message.edit_text(
            "Введите название новой категории товаров:", reply_markup=cancel_kb()
        )
        await callback.answer()
        return

    async with get_session() as session:
        cat = await repo.get_product_category(session, slug)
        if not cat:
            await callback.answer("Категория не найдена", show_alert=True)
            return
        from sqlalchemy import select
        from database.models import Product
        result = await session.execute(
            select(Product).where(Product.category_id == cat.id).order_by(Product.id)
        )
        products = list(result.scalars().all())

    await callback.message.edit_text(
        f"🛍 Категория: <b>{cat.name}</b>",
        reply_markup=admin_product_list(products, slug),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Товары — карточка
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("adm_prod_"))
async def adm_prod_detail(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[9:]
    async with get_session() as session:
        prod = await repo.get_product(session, slug)
    if not prod:
        await callback.answer("Не найдено", show_alert=True)
        return
    status = "🟢 Активен" if prod.is_active else "🔴 Скрыт"
    text = (
        f"<b>{prod.name}</b> [{status}]\n\n"
        f"{prod.description}\n\n"
        f"💰 {prod.price}"
    )
    await callback.message.edit_text(text, reply_markup=admin_product_detail(prod))
    await callback.answer()


@router.callback_query(F.data.startswith("adm_ptoggle_"))
async def adm_ptoggle(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[12:]
    async with get_session() as session:
        prod = await repo.toggle_product(session, slug)
    if not prod:
        await callback.answer("Не найдено", show_alert=True)
        return
    state_str = "показан" if prod.is_active else "скрыт"
    await callback.answer(f'Товар "{prod.name}" {state_str}')
    status = "🟢 Активен" if prod.is_active else "🔴 Скрыт"
    text = (
        f"<b>{prod.name}</b> [{status}]\n\n"
        f"{prod.description}\n\n"
        f"💰 {prod.price}"
    )
    await callback.message.edit_text(text, reply_markup=admin_product_detail(prod))


# ---------------------------------------------------------------------------
# Товары — добавление
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("adm_padd_"))
async def adm_padd_start(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    cat_slug = callback.data[9:]
    await state.set_state(AdminAddItem.entering_name)
    await state.update_data(item_type="product", cat_slug=cat_slug)
    await callback.message.edit_text("Введите название товара:", reply_markup=cancel_kb())
    await callback.answer()


# ---------------------------------------------------------------------------
# Товары — редактирование
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("adm_pedit_"))
async def adm_pedit(callback: CallbackQuery) -> None:
    if not _is_master(callback.from_user.id):
        return
    slug = callback.data[10:]
    await callback.message.edit_text(
        "Выберите поле для изменения:", reply_markup=admin_product_edit_fields(slug)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_pefield_"))
async def adm_pefield(callback: CallbackQuery, state: FSMContext) -> None:
    if not _is_master(callback.from_user.id):
        return
    parts = callback.data[12:].rsplit("_", 1)
    slug, field = parts[0], parts[1]
    await state.set_state(AdminEditItem.entering_value)
    await state.update_data(item_type="product", slug=slug, field=field)
    field_labels = {
        "name": "название",
        "description": "описание",
        "price": "цену",
        "photo": "фото (отправьте изображение)",
    }
    await callback.message.edit_text(
        f"Введите новое {field_labels.get(field, field)}:",
        reply_markup=cancel_kb(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# FSM — новая категория
# ---------------------------------------------------------------------------

@router.message(AdminAddItem.new_category_name)
async def adm_new_cat_name(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    await state.update_data(new_cat_name=message.text.strip())
    await state.set_state(AdminAddItem.new_category_emoji)
    await message.answer(
        "Введите эмодзи для категории (или отправьте «-» чтобы пропустить):",
        reply_markup=cancel_kb(),
    )


@router.message(AdminAddItem.new_category_emoji)
async def adm_new_cat_emoji(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    emoji = message.text.strip()
    if emoji == "-":
        emoji = ""
    data = await state.get_data()
    item_type = data["item_type"]
    cat_name = data["new_cat_name"]
    slug = re.sub(r"[^a-z0-9_]", "_", cat_name.lower())[:50]

    async with get_session() as session:
        if item_type == "service":
            from database.models import ServiceCategory
            from sqlalchemy import select, func
            r = await session.execute(select(func.count()).select_from(ServiceCategory))
            pos = r.scalar() or 0
            cat = await repo.get_or_create_service_category(
                session, slug=slug, name=cat_name, emoji=emoji, position=pos
            )
            await session.commit()
            await state.set_state(AdminAddItem.entering_name)
            await state.update_data(cat_slug=cat.slug)
            await message.answer(
                f'✅ Категория услуг «{cat.name}» создана.\n\nВведите название первой услуги:',
                reply_markup=cancel_kb(),
            )
        else:
            from sqlalchemy import select, func
            from database.models import ProductCategory
            r = await session.execute(select(func.count()).select_from(ProductCategory))
            pos = r.scalar() or 0
            cat = await repo.create_product_category(
                session, slug=slug, name=cat_name, emoji=emoji, position=pos
            )
            await state.set_state(AdminAddItem.entering_name)
            await state.update_data(cat_slug=cat.slug)
            await message.answer(
                f'✅ Категория товаров «{cat.name}» создана.\n\nВведите название первого товара:',
                reply_markup=cancel_kb(),
            )


# ---------------------------------------------------------------------------
# FSM — добавление услуги/товара (общий пайплайн)
# ---------------------------------------------------------------------------

@router.message(AdminAddItem.entering_name)
async def adm_entering_name(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    await state.update_data(item_name=message.text.strip())
    await state.set_state(AdminAddItem.entering_description)
    await message.answer("Введите описание (или «-» чтобы пропустить):", reply_markup=cancel_kb())


@router.message(AdminAddItem.entering_description)
async def adm_entering_description(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    desc = "" if message.text.strip() == "-" else message.text.strip()
    await state.update_data(item_description=desc)
    await state.set_state(AdminAddItem.entering_price)
    await message.answer("Введите стоимость (например: от 1 500 ₽):", reply_markup=cancel_kb())


@router.message(AdminAddItem.entering_price)
async def adm_entering_price(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    await state.update_data(item_price=message.text.strip())
    data = await state.get_data()
    if data["item_type"] == "service":
        await state.set_state(AdminAddItem.entering_duration)
        await message.answer("Введите длительность (например: 45–60 мин):", reply_markup=cancel_kb())
    else:
        await state.set_state(AdminAddItem.entering_photo)
        await message.answer(
            "Отправьте фото товара или «-» чтобы пропустить:", reply_markup=cancel_kb()
        )


@router.message(AdminAddItem.entering_duration)
async def adm_entering_duration(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    await state.update_data(item_duration=message.text.strip())
    await state.set_state(AdminAddItem.entering_photo)
    await message.answer(
        "Отправьте фото услуги или «-» чтобы пропустить:", reply_markup=cancel_kb()
    )


@router.message(AdminAddItem.entering_photo)
async def adm_entering_photo(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    data = await state.get_data()

    photo_file_id = None
    if message.photo:
        photo_file_id = message.photo[-1].file_id
    # если текст «-» или любой другой — фото остаётся None

    name = data["item_name"]
    slug = re.sub(r"[^a-z0-9_]", "_", name.lower())[:50]
    # гарантируем уникальность slug добавлением случайного суффикса
    import random, string
    slug = slug + "_" + "".join(random.choices(string.ascii_lowercase, k=4))

    async with get_session() as session:
        if data["item_type"] == "service":
            svc = await repo.create_service(
                session,
                slug=slug,
                category_id=(await repo.get_service_category(session, data["cat_slug"])).id,
                name=name,
                description=data.get("item_description", ""),
                price=data.get("item_price", ""),
                duration=data.get("item_duration", ""),
                photo_file_id=photo_file_id,
            )
            await state.clear()
            await message.answer(
                f'✅ Услуга <b>{svc.name}</b> добавлена!',
                reply_markup=admin_main_menu(),
            )
        else:
            prod = await repo.create_product(
                session,
                slug=slug,
                category_id=(await repo.get_product_category(session, data["cat_slug"])).id,
                name=name,
                description=data.get("item_description", ""),
                price=data.get("item_price", ""),
                photo_file_id=photo_file_id,
            )
            await state.clear()
            await message.answer(
                f'✅ Товар <b>{prod.name}</b> добавлен!',
                reply_markup=admin_main_menu(),
            )


# ---------------------------------------------------------------------------
# FSM — редактирование поля
# ---------------------------------------------------------------------------

@router.message(AdminEditItem.entering_value)
async def adm_edit_value(message: Message, state: FSMContext) -> None:
    if not _is_master(message.from_user.id):
        return
    data = await state.get_data()
    slug = data["slug"]
    field = data["field"]
    item_type = data["item_type"]

    if field == "photo":
        if not message.photo:
            await message.answer("Пожалуйста, отправьте изображение (или нажмите Отмена).")
            return
        value = message.photo[-1].file_id
        db_field = "photo_file_id"
    else:
        value = message.text.strip()
        db_field = field

    async with get_session() as session:
        if item_type == "service":
            obj = await repo.update_service(session, slug, **{db_field: value})
        else:
            obj = await repo.update_product(session, slug, **{db_field: value})

    await state.clear()
    if obj:
        await message.answer(f'✅ Поле обновлено.', reply_markup=admin_main_menu())
    else:
        await message.answer("Объект не найден.", reply_markup=admin_main_menu())
