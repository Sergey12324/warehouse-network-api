from typing import Protocol

from server import schemas


class GoodsReceiptRepository(Protocol):
    """Интерфейс шаблона Repository для работы с поступлениями товаров."""

    def add(self, receipt: schemas.GoodsReceiptCreate): ...
    def get(self, receipt_id: int): ...
    def update(self, receipt_id: int, receipt: schemas.GoodsReceiptCreate): ...
    def delete(self, receipt_id: int) -> bool: ...
    def search(
        self,
        warehouse_id: int | None = None,
        cargo_type_id: int | None = None,
        delivery_method: str | None = None,
    ): ...
