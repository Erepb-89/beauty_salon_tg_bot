import logging

from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    Message,
    ReplyKeyboardRemove,
)

import config
from database import get_session
from database import repo
from keyboards.booking_kb import booking_menu, contact_request_kb
from keyboards.main_menu import main_menu
from states import BookingRequest

log = logging.getLogger(__name__)
router = Router()


# ---------------------------------------------------------------------------
# Меню записи
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "booking_start")
async def booking_start(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "Выберите удобный способ записи:",
        reply_markup=booking_menu(),
    )
    await callback.answer()


# ---------------------------------------------------------------------------
# Вариант А — заглушка (будет в Этапе 3)
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "booking_self")
async def booking_self_stub(callback: CallbackQuery) -> None:
    await callback.answer(
        "⏳ Онлайн-запись с календарём пока в разработке.\n"
        "Воспользуйтесь «Запросом на ближайшее время» — мастер сам подберёт слот.",
        show_alert=True,
    )


# ---------------------------------------------------------------------------
# Вариант Б — запрос на ближайшее время
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "booking_request")
async def booking_request_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BookingRequest.waiting_for_message)

    await callback.message.answer(
        "Оставьте контакт или пожелание — мастер свяжется с вами для подбора времени.\n\n"
        "Вы можете:\n"
        "• Написать своё <b>имя, номер телефона</b> и интересующую услугу\n"
        "• В мобильном приложении — нажать кнопку ниже для автоматической отправки номера",
        reply_markup=contact_request_kb(),
    )
    await callback.answer()


@router.message(BookingRequest.waiting_for_message, F.text == "❌ Отмена")
async def booking_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Запрос отменён.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer("Чем ещё могу помочь?", reply_markup=main_menu())


@router.message(BookingRequest.waiting_for_message, F.contact)
async def booking_request_with_contact(
    message: Message, state: FSMContext, bot: Bot
) -> None:
    user = message.from_user
    contact = message.contact

    master_text = (
        f"📥 <b>Новый запрос на запись!</b>\n\n"
        f"👤 Клиент: {user.full_name}"
        + (f" (@{user.username})" if user.username else "")
        + f"\n📱 Телефон: <code>{contact.phone_number}</code>\n"
        f"🆔 Telegram ID: <code>{user.id}</code>"
    )
    await _notify_master(bot, master_text)

    async with get_session() as session:
        await repo.create_booking(
            session,
            user_id=user.id,
            full_name=user.full_name,
            username=user.username,
            phone=contact.phone_number,
        )

    await state.clear()
    await message.answer(
        "✅ Готово! Мастер получил ваш контакт и свяжется с вами в ближайшее время.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer("Чем ещё могу помочь?", reply_markup=main_menu())


@router.message(BookingRequest.waiting_for_message, F.text)
async def booking_request_with_text(
    message: Message, state: FSMContext, bot: Bot
) -> None:
    user = message.from_user

    master_text = (
        f"📥 <b>Новый запрос на запись!</b>\n\n"
        f"👤 Клиент: {user.full_name}"
        + (f" (@{user.username})" if user.username else "")
        + f"\n🆔 Telegram ID: <code>{user.id}</code>\n\n"
        f"💬 Сообщение:\n{message.text}"
    )
    await _notify_master(bot, master_text)

    async with get_session() as session:
        await repo.create_booking(
            session,
            user_id=user.id,
            full_name=user.full_name,
            username=user.username,
            message=message.text,
        )

    await state.clear()
    await message.answer(
        "✅ Запрос отправлен! Мастер свяжется с вами для подбора удобного времени.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer("Чем ещё могу помочь?", reply_markup=main_menu())


# ---------------------------------------------------------------------------
# Вспомогательная функция
# ---------------------------------------------------------------------------

async def _notify_master(bot: Bot, text: str) -> None:
    try:
        await bot.send_message(config.MASTER_CHAT_ID, text)
    except Exception:
        log.exception("Не удалось отправить уведомление мастеру (chat_id=%s)", config.MASTER_CHAT_ID)
