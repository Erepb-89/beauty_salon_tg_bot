from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.models import (
    Product,
    ProductCategory,
    Service,
    ServiceCategory,
)


def admin_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🛠 Услуги", callback_data="adm_services"),
                InlineKeyboardButton(text="🛍 Товары", callback_data="adm_products"),
            ],
            [
                InlineKeyboardButton(text="📅 Записи", callback_data="adm_bookings"),
            ],
        ]
    )


# ---------------------------------------------------------------------------
# Записи
# ---------------------------------------------------------------------------

def admin_bookings_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔔 Новые", callback_data="adm_blist_new")],
            [InlineKeyboardButton(text="📆 За 7 дней", callback_data="adm_blist_7")],
            [InlineKeyboardButton(text="📋 За 30 дней", callback_data="adm_blist_30")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="adm_back")],
        ]
    )


def admin_booking_detail(booking_id: int, status: str) -> InlineKeyboardMarkup:
    buttons = []
    if status != "done":
        buttons.append(
            [InlineKeyboardButton(text="✅ Обработано", callback_data=f"adm_bstatus_{booking_id}_done")]
        )
    if status != "cancelled":
        buttons.append(
            [InlineKeyboardButton(text="❌ Отменить", callback_data=f"adm_bstatus_{booking_id}_cancelled")]
        )
    buttons.append(
        [InlineKeyboardButton(text="◀️ К списку", callback_data="adm_bookings")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ---------------------------------------------------------------------------
# Услуги
# ---------------------------------------------------------------------------

def admin_service_categories(categories: list[ServiceCategory]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"{c.emoji} {c.name}", callback_data=f"adm_scat_{c.slug}")]
        for c in categories
    ]
    buttons.append([InlineKeyboardButton(text="➕ Новая категория", callback_data="adm_scat_new")])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_service_list(services: list[Service], cat_slug: str) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=("🟢 " if s.is_active else "🔴 ") + s.name,
                callback_data=f"adm_svc_{s.slug}",
            )
        ]
        for s in services
    ]
    buttons.append([InlineKeyboardButton(text="➕ Добавить услугу", callback_data=f"adm_sadd_{cat_slug}")])
    buttons.append([InlineKeyboardButton(text="◀️ Категории", callback_data="adm_services")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_service_detail(svc: Service) -> InlineKeyboardMarkup:
    toggle_text = "🔴 Скрыть" if svc.is_active else "🟢 Показать"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить", callback_data=f"adm_sedit_{svc.slug}")],
            [InlineKeyboardButton(text=toggle_text, callback_data=f"adm_stoggle_{svc.slug}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"adm_scat_{svc.category.slug}")],
        ]
    )


def admin_service_edit_fields(svc_slug: str) -> InlineKeyboardMarkup:
    fields = [
        ("Название", "name"),
        ("Описание", "description"),
        ("Цена", "price"),
        ("Длительность", "duration"),
        ("Фото", "photo"),
    ]
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"adm_sefield_{svc_slug}_{key}")]
        for label, key in fields
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data=f"adm_svc_{svc_slug}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ---------------------------------------------------------------------------
# Товары
# ---------------------------------------------------------------------------

def admin_product_categories(categories: list[ProductCategory]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"{c.emoji} {c.name}", callback_data=f"adm_pcat_{c.slug}")]
        for c in categories
    ]
    buttons.append([InlineKeyboardButton(text="➕ Новая категория", callback_data="adm_pcat_new")])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="adm_back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_product_list(products: list[Product], cat_slug: str) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=("🟢 " if p.is_active else "🔴 ") + p.name,
                callback_data=f"adm_prod_{p.slug}",
            )
        ]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="➕ Добавить товар", callback_data=f"adm_padd_{cat_slug}")])
    buttons.append([InlineKeyboardButton(text="◀️ Категории", callback_data="adm_products")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_product_detail(prod: Product) -> InlineKeyboardMarkup:
    toggle_text = "🔴 Скрыть" if prod.is_active else "🟢 Показать"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить", callback_data=f"adm_pedit_{prod.slug}")],
            [InlineKeyboardButton(text=toggle_text, callback_data=f"adm_ptoggle_{prod.slug}")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"adm_pcat_{prod.category.slug}")],
        ]
    )


def admin_product_edit_fields(prod_slug: str) -> InlineKeyboardMarkup:
    fields = [
        ("Название", "name"),
        ("Описание", "description"),
        ("Цена", "price"),
        ("Фото", "photo"),
    ]
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"adm_pefield_{prod_slug}_{key}")]
        for label, key in fields
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data=f"adm_prod_{prod_slug}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="adm_cancel")]]
    )
