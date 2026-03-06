"""
Разовый перенос статических услуг из data/services.py в БД.
Вызывается при старте, если таблицы пустые.
"""
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from data.services import SERVICES
from .models import Service, ServiceCategory

log = logging.getLogger(__name__)


async def seed_services(session: AsyncSession) -> None:
    count_result = await session.execute(select(ServiceCategory))
    if count_result.scalars().first() is not None:
        return  # уже заполнено

    log.info("Seeding services from static data...")
    for pos, (cat_slug, cat_data) in enumerate(SERVICES.items()):
        category = ServiceCategory(
            slug=cat_slug,
            name=cat_data["name"],
            emoji=cat_data.get("emoji", ""),
            position=pos,
        )
        session.add(category)
        await session.flush()

        for svc_slug, svc in cat_data["items"].items():
            service = Service(
                slug=svc_slug,
                category_id=category.id,
                name=svc["name"],
                description=svc.get("description", ""),
                price=svc.get("price", ""),
                duration=svc.get("duration", ""),
                photo_file_id=svc.get("photo_file_id"),
            )
            session.add(service)

    await session.commit()
    log.info("Services seeded successfully.")
