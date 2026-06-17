from datetime import datetime
from decimal import Decimal
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EMAIL_RE = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$")
PHONE_RE = re.compile(r"^\+?\d{10,15}$")

DELIVERY_METHODS = ("sea", "land")
EMPLOYEE_ROLES = ("executor", "controller")
MOVEMENT_STATUSES = ("registered", "verified", "completed")


def validate_email_value(value: str) -> str:
    value = value.strip()
    if not EMAIL_RE.match(value):
        raise ValueError("Введите корректный email")
    return value


def validate_phone_value(value: str) -> str:
    value = value.strip().replace(" ", "").replace("-", "")
    if not PHONE_RE.match(value):
        raise ValueError("Телефон должен содержать 10-15 цифр")
    return value


def validate_full_name_value(value: str) -> str:
    value = value.strip()
    if len(value) < 3:
        raise ValueError("ФИО должно быть не короче 3 символов")
    return value


def validate_delivery_method(value: str) -> str:
    value = value.strip().lower()
    if value not in DELIVERY_METHODS:
        raise ValueError("Способ доставки должен быть sea или land")
    return value


def validate_employee_role(value: str) -> str:
    value = value.strip().lower()
    if value not in EMPLOYEE_ROLES:
        raise ValueError("Роль сотрудника должна быть executor или controller")
    return value


def validate_movement_status(value: str) -> str:
    value = value.strip().lower()
    if value not in MOVEMENT_STATUSES:
        raise ValueError("Статус должен быть registered, verified или completed")
    return value


def normalize_vessel_number(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def validate_vessel_for_delivery(delivery_method: str, vessel_number: str | None) -> str | None:
    vessel_number = normalize_vessel_number(vessel_number)
    if delivery_method == "sea" and not vessel_number:
        raise ValueError("Для морской доставки номер судна обязателен")
    return vessel_number


class WarehouseBase(BaseModel):
    name: str
    city: str
    address: str

    @field_validator("name", "city", "address")
    @classmethod
    def validate_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Поле не может быть пустым")
        return value


class WarehouseCreate(WarehouseBase):
    pass


class WarehouseRead(WarehouseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class CargoTypeBase(BaseModel):
    name: str
    description: str = ""
    unit: str = "шт"

    @field_validator("name", "unit")
    @classmethod
    def validate_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Поле не может быть пустым")
        return value


class CargoTypeCreate(CargoTypeBase):
    pass


class CargoTypeRead(CargoTypeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class EmployeeBase(BaseModel):
    full_name: str
    position: str
    role: str = Field(description="executor — исполнитель, controller — контролирующее лицо")
    phone: str
    email: str

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        return validate_full_name_value(value)

    @field_validator("position")
    @classmethod
    def validate_position(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Должность должна быть не короче 2 символов")
        return value

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        return validate_employee_role(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return validate_phone_value(value)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return validate_email_value(value)


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeRead(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class GoodsReceiptBase(BaseModel):
    document_number: str
    warehouse_id: int
    cargo_type_id: int
    quantity: Decimal = Field(gt=0, description="Количество груза")
    delivery_method: str = Field(description="sea — морской, land — сухопутный")
    vessel_number: str | None = None
    source: str
    executor_id: int
    controller_id: int
    notes: str = ""

    @field_validator("document_number", "source")
    @classmethod
    def validate_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Поле не может быть пустым")
        return value

    @field_validator("delivery_method")
    @classmethod
    def validate_delivery_method(cls, value: str) -> str:
        return validate_delivery_method(value)

    @field_validator("warehouse_id", "cargo_type_id", "executor_id", "controller_id")
    @classmethod
    def validate_positive_id(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Идентификатор должен быть положительным числом")
        return value

    @model_validator(mode="after")
    def validate_vessel_number(self):
        self.vessel_number = validate_vessel_for_delivery(self.delivery_method, self.vessel_number)
        return self


class GoodsReceiptCreate(GoodsReceiptBase):
    pass


class GoodsReceiptUpdate(BaseModel):
    quantity: Decimal | None = Field(default=None, gt=0)
    delivery_method: str | None = None
    vessel_number: str | None = None
    source: str | None = None
    status: str | None = None
    notes: str | None = None
    executor_id: int | None = None
    controller_id: int | None = None

    @field_validator("delivery_method")
    @classmethod
    def validate_delivery_method(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return validate_delivery_method(value)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return validate_movement_status(value)


class GoodsReceiptRead(GoodsReceiptBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    receipt_date: datetime
    status: str


class GoodsShipmentBase(BaseModel):
    document_number: str
    warehouse_id: int
    cargo_type_id: int
    quantity: Decimal = Field(gt=0, description="Количество груза")
    delivery_method: str = Field(description="sea — морской, land — сухопутный")
    vessel_number: str | None = None
    destination: str
    executor_id: int
    controller_id: int
    notes: str = ""

    @field_validator("document_number", "destination")
    @classmethod
    def validate_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Поле не может быть пустым")
        return value

    @field_validator("delivery_method")
    @classmethod
    def validate_delivery_method(cls, value: str) -> str:
        return validate_delivery_method(value)

    @field_validator("warehouse_id", "cargo_type_id", "executor_id", "controller_id")
    @classmethod
    def validate_positive_id(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Идентификатор должен быть положительным числом")
        return value

    @model_validator(mode="after")
    def validate_vessel_number(self):
        self.vessel_number = validate_vessel_for_delivery(self.delivery_method, self.vessel_number)
        return self


class GoodsShipmentCreate(GoodsShipmentBase):
    pass


class GoodsShipmentUpdate(BaseModel):
    quantity: Decimal | None = Field(default=None, gt=0)
    delivery_method: str | None = None
    vessel_number: str | None = None
    destination: str | None = None
    status: str | None = None
    notes: str | None = None
    executor_id: int | None = None
    controller_id: int | None = None

    @field_validator("delivery_method")
    @classmethod
    def validate_delivery_method(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return validate_delivery_method(value)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return validate_movement_status(value)


class GoodsShipmentRead(GoodsShipmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shipment_date: datetime
    status: str
