from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)


def booking_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📅 Записаться самостоятельно",
                    callback_data="booking_self",
                )
            ],
            [
                InlineKeyboardButton(
                    text="⚡ Запрос на ближайшее время",
                    callback_data="booking_request",
                )
            ],
            [InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_main")],
        ]
    )


def contact_request_kb() -> ReplyKeyboardMarkup:
    """Reply-клавиатура для шага сбора контакта."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Поделиться номером телефона", request_contact=True)],
            [KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )
