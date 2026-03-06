from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove

import config
from keyboards.main_menu import main_menu, channel_button

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    # Сбрасываем любое активное состояние
    await state.clear()

    await message.answer(
        f"Добро пожаловать в чат-бот салона красоты <b>{config.SALON_NAME}</b>!\n\n"
        f"Мы находимся по адресу:\n"
        f"📍 {config.SALON_ADDRESS}",
        reply_markup=ReplyKeyboardRemove(),
    )

    if config.CHANNEL_INVITE_LINK:
        await message.answer(
            "🔔 Подпишитесь на наш закрытый канал — первыми узнавайте об акциях и новинках:",
            reply_markup=channel_button(),
        )

    await message.answer(
        "Чем могу помочь?",
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "Чем могу помочь?",
        reply_markup=main_menu(),
    )
    await callback.answer()
