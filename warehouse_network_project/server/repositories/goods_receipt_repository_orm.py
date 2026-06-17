from sqlalchemy.orm import Session

from server import models, schemas


class GoodsReceiptRepositoryOrm:
    """Repository pattern: CRUD и поиск поступлений через SQLAlchemy ORM."""

    def __init__(self, db: Session):
        self.db = db

    def add(self, receipt: schemas.GoodsReceiptCreate) -> models.GoodsReceipt:
        db_receipt = models.GoodsReceipt(**receipt.model_dump())
        self.db.add(db_receipt)
        self.db.commit()
        self.db.refresh(db_receipt)
        return db_receipt

    def get(self, receipt_id: int):
        return (
            self.db.query(models.GoodsReceipt)
            .filter(models.GoodsReceipt.id == receipt_id)
            .first()
        )

    def delete(self, receipt_id: int) -> bool:
        receipt = self.get(receipt_id)
        if not receipt:
            return False
        self.db.delete(receipt)
        self.db.commit()
        return True

    def update(self, receipt_id: int, data: schemas.GoodsReceiptCreate):
        receipt = self.get(receipt_id)
        if not receipt:
            return None
        for key, value in data.model_dump().items():
            setattr(receipt, key, value)
        self.db.commit()
        self.db.refresh(receipt)
        return receipt

    def search(
        self,
        warehouse_id: int | None = None,
        cargo_type_id: int | None = None,
        delivery_method: str | None = None,
    ):
        query = self.db.query(models.GoodsReceipt)
        if warehouse_id is not None:
            query = query.filter(models.GoodsReceipt.warehouse_id == warehouse_id)
        if cargo_type_id is not None:
            query = query.filter(models.GoodsReceipt.cargo_type_id == cargo_type_id)
        if delivery_method:
            query = query.filter(models.GoodsReceipt.delivery_method == delivery_method)
        return query.order_by(models.GoodsReceipt.id.desc()).all()
