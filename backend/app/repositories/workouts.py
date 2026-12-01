from sqlalchemy import select


async def list_rows(db, model, order):
    rows = await db.execute(select(model.__table__).order_by(order))
    return [dict(row) for row in rows.mappings()]
