from datetime import datetime, timedelta

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from database.models import Product, ProductCategory

_NEW_THRESHOLD = timedelta(days=60)


def _is_new(created_at: datetime) -> bool:
    return datetime.utcnow() - created_at <= _NEW_THRESHOLD


def product_categories(categories: list[ProductCategory]) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=f"{cat.emoji} {cat.name}",
                callback_data=f"pcat_{cat.slug}",
            )
        ]
        for cat in categories
    ]
    buttons.append(
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_main")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_items(cat: ProductCategory, products: list[Product]) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=("🆕 " if _is_new(p.created_at) else "") + p.name,
                callback_data=f"prod_{p.slug}",
            )
        ]
        for p in products
    ]
    buttons.append(
        [InlineKeyboardButton(text="◀️ Категории", callback_data="products_list")]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_detail_kb(cat_slug: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Записаться", callback_data="booking_start")],
            [
                InlineKeyboardButton(
                    text="◀️ Назад к товарам", callback_data=f"pcat_{cat_slug}"
                )
            ],
        ]
    )
