from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


DELIVERY_METHODS = ("sea", "land")
EMPLOYEE_ROLES = ("executor", "controller")
MOVEMENT_STATUSES = ("registered", "verified", "completed")


class Warehouse(Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    address = Column(String, nullable=False)

    receipts = relationship("GoodsReceipt", back_populates="warehouse")
    shipments = relationship("GoodsShipment", back_populates="warehouse")


class CargoType(Base):
    __tablename__ = "cargo_types"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    description = Column(Text, default="")
    unit = Column(String, nullable=False, default="шт")

    receipts = relationship("GoodsReceipt", back_populates="cargo_type")
    shipments = relationship("GoodsShipment", back_populates="cargo_type")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    position = Column(String, nullable=False)
    role = Column(String, nullable=False)  # executor или controller
    phone = Column(String, nullable=False)
    email = Column(String, nullable=False)

    executed_receipts = relationship(
        "GoodsReceipt",
        back_populates="executor",
        foreign_keys="GoodsReceipt.executor_id",
    )
    controlled_receipts = relationship(
        "GoodsReceipt",
        back_populates="controller",
        foreign_keys="GoodsReceipt.controller_id",
    )
    executed_shipments = relationship(
        "GoodsShipment",
        back_populates="executor",
        foreign_keys="GoodsShipment.executor_id",
    )
    controlled_shipments = relationship(
        "GoodsShipment",
        back_populates="controller",
        foreign_keys="GoodsShipment.controller_id",
    )


class GoodsReceipt(Base):
    __tablename__ = "goods_receipts"

    id = Column(Integer, primary_key=True, index=True)
    document_number = Column(String, nullable=False, unique=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    cargo_type_id = Column(Integer, ForeignKey("cargo_types.id"), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    delivery_method = Column(String, nullable=False)  # sea или land
    vessel_number = Column(String, nullable=True)
    receipt_date = Column(DateTime, default=utc_now, nullable=False)
    source = Column(String, nullable=False)
    status = Column(String, default="registered", nullable=False)
    notes = Column(Text, default="")
    executor_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    controller_id = Column(Integer, ForeignKey("employees.id"), nullable=False)

    warehouse = relationship("Warehouse", back_populates="receipts")
    cargo_type = relationship("CargoType", back_populates="receipts")
    executor = relationship("Employee", foreign_keys=[executor_id], back_populates="executed_receipts")
    controller = relationship("Employee", foreign_keys=[controller_id], back_populates="controlled_receipts")


class GoodsShipment(Base):
    __tablename__ = "goods_shipments"

    id = Column(Integer, primary_key=True, index=True)
    document_number = Column(String, nullable=False, unique=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    cargo_type_id = Column(Integer, ForeignKey("cargo_types.id"), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    delivery_method = Column(String, nullable=False)  # sea или land
    vessel_number = Column(String, nullable=True)
    shipment_date = Column(DateTime, default=utc_now, nullable=False)
    destination = Column(String, nullable=False)
    status = Column(String, default="registered", nullable=False)
    notes = Column(Text, default="")
    executor_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    controller_id = Column(Integer, ForeignKey("employees.id"), nullable=False)

    warehouse = relationship("Warehouse", back_populates="shipments")
    cargo_type = relationship("CargoType", back_populates="shipments")
    executor = relationship("Employee", foreign_keys=[executor_id], back_populates="executed_shipments")
    controller = relationship("Employee", foreign_keys=[controller_id], back_populates="controlled_shipments")
