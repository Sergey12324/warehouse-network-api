from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from server import schemas


class GoodsReceiptRepositorySql:
    """Repository pattern: CRUD и поиск поступлений через прямые SQL-запросы."""

    RECEIPT_COLUMNS = (
        "id, document_number, warehouse_id, cargo_type_id, quantity, "
        "delivery_method, vessel_number, receipt_date, source, status, notes, "
        "executor_id, controller_id"
    )

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_sql_params(receipt: schemas.GoodsReceiptCreate) -> dict:
        data = receipt.model_dump()
        if isinstance(data["quantity"], Decimal):
            data["quantity"] = float(data["quantity"])
        return data

    def add(self, receipt: schemas.GoodsReceiptCreate):
        sql = text("""
            INSERT INTO goods_receipts(
                document_number, warehouse_id, cargo_type_id, quantity,
                delivery_method, vessel_number, source, notes,
                executor_id, controller_id
            )
            VALUES (
                :document_number, :warehouse_id, :cargo_type_id, :quantity,
                :delivery_method, :vessel_number, :source, :notes,
                :executor_id, :controller_id
            )
        """)
        result = self.db.execute(sql, self._to_sql_params(receipt))
        self.db.commit()
        return self.get(result.lastrowid)

    def delete(self, receipt_id: int) -> bool:
        result = self.db.execute(
            text("DELETE FROM goods_receipts WHERE id = :id"),
            {"id": receipt_id},
        )
        self.db.commit()
        return result.rowcount > 0

    def update(self, receipt_id: int, receipt: schemas.GoodsReceiptCreate):
        params = self._to_sql_params(receipt)
        params["id"] = receipt_id
        result = self.db.execute(
            text("""
                UPDATE goods_receipts
                SET document_number = :document_number,
                    warehouse_id = :warehouse_id,
                    cargo_type_id = :cargo_type_id,
                    quantity = :quantity,
                    delivery_method = :delivery_method,
                    vessel_number = :vessel_number,
                    source = :source,
                    notes = :notes,
                    executor_id = :executor_id,
                    controller_id = :controller_id
                WHERE id = :id
            """),
            params,
        )
        self.db.commit()
        if result.rowcount == 0:
            return None
        return self.get(receipt_id)

    def get(self, receipt_id: int):
        row = self.db.execute(
            text(f"SELECT {self.RECEIPT_COLUMNS} FROM goods_receipts WHERE id = :id"),
            {"id": receipt_id},
        ).mappings().first()
        return dict(row) if row else None

    def search(
        self,
        warehouse_id: int | None = None,
        cargo_type_id: int | None = None,
        delivery_method: str | None = None,
    ):
        sql = f"SELECT {self.RECEIPT_COLUMNS} FROM goods_receipts WHERE 1=1"
        params: dict = {}
        if warehouse_id is not None:
            sql += " AND warehouse_id = :warehouse_id"
            params["warehouse_id"] = warehouse_id
        if cargo_type_id is not None:
            sql += " AND cargo_type_id = :cargo_type_id"
            params["cargo_type_id"] = cargo_type_id
        if delivery_method:
            sql += " AND delivery_method = :delivery_method"
            params["delivery_method"] = delivery_method
        sql += " ORDER BY id DESC"
        rows = self.db.execute(text(sql), params).mappings().all()
        return [dict(row) for row in rows]
