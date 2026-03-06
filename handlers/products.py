from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.types import CallbackQuery

from database import get_session
from database import repo
from keyboards.products_kb import product_categories, product_items, product_detail_kb

router = Router()

_NEW_THRESHOLD = timedelta(days=60)


@router.callback_query(F.data == "products_list")
async def show_product_categories(callback: CallbackQuery) -> None:
    async with get_session() as session:
        categories = await repo.get_product_categories(session)

    if not categories:
        await callback.answer("Товары пока не добавлены.", show_alert=True)
        return

    await callback.message.edit_text(
        "Выберите категорию товаров:",
        reply_markup=product_categories(categories),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("pcat_"))
async def show_product_category(callback: CallbackQuery) -> None:
    cat_slug = callback.data[5:]

    async with get_session() as session:
        cat = await repo.get_product_category(session, cat_slug)
        if not cat:
            await callback.answer("Категория не найдена", show_alert=True)
            return
        products = await repo.get_products_by_category(session, cat_slug)

    await callback.message.edit_text(
        f"{cat.emoji} <b>{cat.name}</b>\n\nВыберите товар:",
        reply_markup=product_items(cat, products),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("prod_"))
async def show_product_detail(callback: CallbackQuery) -> None:
    prod_slug = callback.data[5:]

    async with get_session() as session:
        product = await repo.get_product(session, prod_slug)

    if not product:
        await callback.answer("Товар не найден", show_alert=True)
        return

    is_new = datetime.utcnow() - product.created_at <= _NEW_THRESHOLD
    new_badge = "🆕 <b>Новинка</b>\n\n" if is_new else ""

    text = (
        f"{new_badge}<b>{product.name}</b>\n\n"
        f"{product.description}\n\n"
        f"💰 Стоимость: <b>{product.price}</b>"
    )

    if product.photo_file_id:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=product.photo_file_id,
            caption=text,
            reply_markup=product_detail_kb(product.category.slug),
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=product_detail_kb(product.category.slug),
        )

    await callback.answer()
