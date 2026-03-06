"""
CRUD-функции для работы с БД.
Все функции принимают AsyncSession и возвращают ORM-объекты.
"""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import (
    Booking,
    Product,
    ProductCategory,
    Service,
    ServiceCategory,
)


# ---------------------------------------------------------------------------
# Категории услуг
# ---------------------------------------------------------------------------

async def get_service_categories(session: AsyncSession) -> list[ServiceCategory]:
    result = await session.execute(
        select(ServiceCategory).order_by(ServiceCategory.position, ServiceCategory.id)
    )
    return list(result.scalars().all())


async def get_service_category(session: AsyncSession, slug: str) -> ServiceCategory | None:
    result = await session.execute(
        select(ServiceCategory)
        .where(ServiceCategory.slug == slug)
        .options(selectinload(ServiceCategory.services))
    )
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Услуги
# ---------------------------------------------------------------------------

async def get_services_by_category(session: AsyncSession, category_slug: str) -> list[Service]:
    result = await session.execute(
        select(Service)
        .join(ServiceCategory)
        .where(ServiceCategory.slug == category_slug, Service.is_active == True)
        .order_by(Service.id)
    )
    return list(result.scalars().all())


async def get_service(session: AsyncSession, slug: str) -> Service | None:
    result = await session.execute(
        select(Service)
        .where(Service.slug == slug)
        .options(selectinload(Service.category))
    )
    return result.scalar_one_or_none()


async def create_service(session: AsyncSession, **kwargs) -> Service:
    obj = Service(**kwargs)
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def update_service(session: AsyncSession, slug: str, **kwargs) -> Service | None:
    obj = await get_service(session, slug)
    if not obj:
        return None
    for k, v in kwargs.items():
        setattr(obj, k, v)
    await session.commit()
    await session.refresh(obj)
    return obj


async def toggle_service(session: AsyncSession, slug: str) -> Service | None:
    obj = await get_service(session, slug)
    if not obj:
        return None
    obj.is_active = not obj.is_active
    await session.commit()
    return obj


# ---------------------------------------------------------------------------
# Категории товаров
# ---------------------------------------------------------------------------

async def get_product_categories(session: AsyncSession) -> list[ProductCategory]:
    result = await session.execute(
        select(ProductCategory).order_by(ProductCategory.position, ProductCategory.id)
    )
    return list(result.scalars().all())


async def get_product_category(session: AsyncSession, slug: str) -> ProductCategory | None:
    result = await session.execute(
        select(ProductCategory)
        .where(ProductCategory.slug == slug)
        .options(selectinload(ProductCategory.products))
    )
    return result.scalar_one_or_none()


async def create_product_category(session: AsyncSession, **kwargs) -> ProductCategory:
    obj = ProductCategory(**kwargs)
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


# ---------------------------------------------------------------------------
# Товары
# ---------------------------------------------------------------------------

async def get_products_by_category(session: AsyncSession, category_slug: str) -> list[Product]:
    result = await session.execute(
        select(Product)
        .join(ProductCategory)
        .where(ProductCategory.slug == category_slug, Product.is_active == True)
        .order_by(Product.id)
    )
    return list(result.scalars().all())


async def get_product(session: AsyncSession, slug: str) -> Product | None:
    result = await session.execute(
        select(Product)
        .where(Product.slug == slug)
        .options(selectinload(Product.category))
    )
    return result.scalar_one_or_none()


async def create_product(session: AsyncSession, **kwargs) -> Product:
    obj = Product(**kwargs)
    session.add(obj)
    await session.commit()
    await session.refresh(obj)
    return obj


async def update_product(session: AsyncSession, slug: str, **kwargs) -> Product | None:
    obj = await get_product(session, slug)
    if not obj:
        return None
    for k, v in kwargs.items():
        setattr(obj, k, v)
    await session.commit()
    await session.refresh(obj)
    return obj


async def toggle_product(session: AsyncSession, slug: str) -> Product | None:
    obj = await get_product(session, slug)
    if not obj:
        return None
    obj.is_active = not obj.is_active
    await session.commit()
    return obj


# ---------------------------------------------------------------------------
# Записи клиентов
# ---------------------------------------------------------------------------

async def create_booking(
    session: AsyncSession,
    user_id: int,
    full_name: str,
    username: str | None = None,
    phone: str | None = None,
    message: str | None = None,
) -> Booking:
    obj = Booking(
        user_id=user_id,
        full_name=full_name,
        username=username,
        phone=phone,
        message=message,
        created_at=datetime.utcnow(),
    )
    session.add(obj)
    await session.commit()
    return obj


async def get_bookings_new(session: AsyncSession) -> list[Booking]:
    """Все необработанные записи (status='new'), сначала свежие."""
    result = await session.execute(
        select(Booking)
        .where(Booking.status == "new")
        .order_by(Booking.created_at.desc())
    )
    return list(result.scalars().all())


async def get_bookings_period(session: AsyncSession, days: int) -> list[Booking]:
    """Записи за последние N дней, сначала свежие."""
    since = datetime.utcnow() - timedelta(days=days)
    result = await session.execute(
        select(Booking)
        .where(Booking.created_at >= since)
        .order_by(Booking.created_at.desc())
    )
    return list(result.scalars().all())


async def get_booking(session: AsyncSession, booking_id: int) -> Booking | None:
    result = await session.execute(
        select(Booking).where(Booking.id == booking_id)
    )
    return result.scalar_one_or_none()


async def set_booking_status(
    session: AsyncSession, booking_id: int, status: str
) -> Booking | None:
    obj = await get_booking(session, booking_id)
    if not obj:
        return None
    obj.status = status
    await session.commit()
    return obj


# ---------------------------------------------------------------------------
# Вспомогательное
# ---------------------------------------------------------------------------

async def get_or_create_service_category(
    session: AsyncSession, slug: str, name: str, emoji: str = "", position: int = 0
) -> ServiceCategory:
    result = await session.execute(
        select(ServiceCategory).where(ServiceCategory.slug == slug)
    )
    obj = result.scalar_one_or_none()
    if obj is None:
        obj = ServiceCategory(slug=slug, name=name, emoji=emoji, position=position)
        session.add(obj)
        await session.flush()
    return obj
