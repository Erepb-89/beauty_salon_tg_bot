from datetime import datetime, timedelta

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.models import Service, ServiceCategory

_NEW_THRESHOLD = timedelta(days=60)


def _is_new(created_at: datetime) -> bool:
    return datetime.utcnow() - created_at <= _NEW_THRESHOLD


def services_categories(categories: list[ServiceCategory]) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=f"{cat.emoji} {cat.name}",
                callback_data=f"cat_{cat.slug}",
            )
        ]
        for cat in categories
    ]
    buttons.append(
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_main")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def service_items(cat: ServiceCategory, services: list[Service]) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=("🆕 " if _is_new(svc.created_at) else "") + svc.name,
                callback_data=f"svc_{svc.slug}",
            )
        ]
        for svc in services
    ]
    buttons.append(
        [InlineKeyboardButton(text="◀️ Категории", callback_data="services_list")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def service_detail_kb(cat_slug: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Записаться", callback_data="booking_start")],
            [
                InlineKeyboardButton(
                    text="◀️ Назад к услугам", callback_data=f"cat_{cat_slug}"
                )
            ],
        ]
    )
