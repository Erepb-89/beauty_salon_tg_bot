from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.types import CallbackQuery

from database import get_session
from database import repo
from keyboards.services_kb import services_categories, service_items, service_detail_kb

router = Router()

_NEW_THRESHOLD = timedelta(days=60)


@router.callback_query(F.data == "services_list")
async def show_categories(callback: CallbackQuery) -> None:
    async with get_session() as session:
        categories = await repo.get_service_categories(session)

    await callback.message.edit_text(
        "Выберите категорию услуг:",
        reply_markup=services_categories(categories),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cat_"))
async def show_category_services(callback: CallbackQuery) -> None:
    cat_slug = callback.data[4:]

    async with get_session() as session:
        cat = await repo.get_service_category(session, cat_slug)
        if not cat:
            await callback.answer("Категория не найдена", show_alert=True)
            return
        services = await repo.get_services_by_category(session, cat_slug)

    await callback.message.edit_text(
        f"{cat.emoji} <b>{cat.name}</b>\n\nВыберите услугу:",
        reply_markup=service_items(cat, services),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("svc_"))
async def show_service_detail(callback: CallbackQuery) -> None:
    svc_slug = callback.data[4:]

    async with get_session() as session:
        svc = await repo.get_service(session, svc_slug)

    if not svc:
        await callback.answer("Услуга не найдена", show_alert=True)
        return

    is_new = datetime.utcnow() - svc.created_at <= _NEW_THRESHOLD
    new_badge = "🆕 <b>Новинка</b>\n\n" if is_new else ""

    text = (
        f"{new_badge}<b>{svc.name}</b>\n\n"
        f"{svc.description}\n\n"
        f"⏱ Продолжительность: <b>{svc.duration}</b>\n"
        f"💰 Стоимость: <b>{svc.price}</b>"
    )

    if svc.photo_file_id:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=svc.photo_file_id,
            caption=text,
            reply_markup=service_detail_kb(svc.category.slug),
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=service_detail_kb(svc.category.slug),
        )

    await callback.answer()
