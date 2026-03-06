from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

import config


def channel_button() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔔 Подписаться на акции и новости",
                    url=config.CHANNEL_INVITE_LINK,
                )
            ]
        ]
    )


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📋 Наши услуги", callback_data="services_list"
                ),
                InlineKeyboardButton(
                    text="🛍 Товары", callback_data="products_list"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📝 Записаться", callback_data="booking_start"
                ),
            ],
        ]
    )
