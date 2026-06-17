from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from server import models, schemas
from server.database import Base, engine, get_db
from server.repositories.goods_receipt_repository_orm import GoodsReceiptRepositoryOrm
from server.repositories.goods_receipt_repository_sql import GoodsReceiptRepositorySql
from server.schemas import validate_vessel_for_delivery

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Warehouse Network API")


def create_demo_data():
    db = next(get_db())
    try:
        if db.query(models.Warehouse).count() == 0:
            db.add_all([
                models.Warehouse(name="Склад Север", city="Санкт-Петербург", address="Портовая, 10"),
                models.Warehouse(name="Склад Юг", city="Новороссийск", address="Морская, 5"),
                models.Warehouse(name="Склад Центр", city="Москва", address="Логистическая, 1"),
            ])
            db.commit()

        if db.query(models.CargoType).count() == 0:
            db.add_all([
                models.CargoType(name="Электроника", description="Бытовая и промышленная техника", unit="шт"),
                models.CargoType(name="Продукты", description="Скоропортящиеся и бакалейные товары", unit="кг"),
                models.CargoType(name="Стройматериалы", description="Цемент, металл, лес", unit="м³"),
            ])
            db.commit()

        if db.query(models.Employee).count() == 0:
            db.add_all([
                models.Employee(
                    full_name="Иванов Петр Сергеевич",
                    position="Кладовщик",
                    role="executor",
                    phone="+79001234567",
                    email="ivanov@warehouse.local",
                ),
                models.Employee(
                    full_name="Смирнова Анна Викторовна",
                    position="Старший кладовщик",
                    role="executor",
                    phone="+79007654321",
                    email="smirnova@warehouse.local",
                ),
                models.Employee(
                    full_name="Кузнецов Дмитрий Алексеевич",
                    position="Инспектор склада",
                    role="controller",
                    phone="+79001112233",
                    email="kuznetsov@warehouse.local",
                ),
                models.Employee(
                    full_name="Орлова Елена Игоревна",
                    position="Начальник смены",
                    role="controller",
                    phone="+79004445566",
                    email="orlova@warehouse.local",
                ),
            ])
            db.commit()
    finally:
        db.close()


create_demo_data()


def crud_list(db, model, filters: dict):
    query = db.query(model)
    for field, value in filters.items():
        if value is not None:
            query = query.filter(getattr(model, field) == value)
    return query.order_by(model.id.desc()).all()


def crud_create(db, model, data):
    item = model(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def crud_update(db, model, item_id, data):
    item = db.query(model).filter(model.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


def crud_delete(db, model, item_id):
    item = db.query(model).filter(model.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(item)
    db.commit()
    return {"message": "deleted"}


def ensure_warehouse(db: Session, warehouse_id: int):
    warehouse = db.query(models.Warehouse).filter(models.Warehouse.id == warehouse_id).first()
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return warehouse


def ensure_cargo_type(db: Session, cargo_type_id: int):
    cargo_type = db.query(models.CargoType).filter(models.CargoType.id == cargo_type_id).first()
    if not cargo_type:
        raise HTTPException(status_code=404, detail="Cargo type not found")
    return cargo_type


def ensure_employee_bindings(db: Session, executor_id: int, controller_id: int):
    executor = db.query(models.Employee).filter(models.Employee.id == executor_id).first()
    if not executor:
        raise HTTPException(status_code=404, detail="Executor not found")
    if executor.role != "executor":
        raise HTTPException(status_code=400, detail="Указанный сотрудник не является исполнителем")

    controller = db.query(models.Employee).filter(models.Employee.id == controller_id).first()
    if not controller:
        raise HTTPException(status_code=404, detail="Controller not found")
    if controller.role != "controller":
        raise HTTPException(status_code=400, detail="Указанный сотрудник не является контролирующим лицом")

    return executor, controller


def validate_movement_references(db: Session, data: schemas.GoodsReceiptCreate | schemas.GoodsShipmentCreate):
    ensure_warehouse(db, data.warehouse_id)
    ensure_cargo_type(db, data.cargo_type_id)
    ensure_employee_bindings(db, data.executor_id, data.controller_id)


def validate_partial_vessel(
    delivery_method: str,
    vessel_number: str | None,
    current_delivery_method: str | None = None,
    current_vessel_number: str | None = None,
):
    effective_method = delivery_method if delivery_method is not None else current_delivery_method
    effective_vessel = vessel_number if vessel_number is not None else current_vessel_number
    try:
        return validate_vessel_for_delivery(effective_method, effective_vessel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def get_receipt_repo(mode: str, db: Session):
    if mode == "sql":
        return GoodsReceiptRepositorySql(db)
    return GoodsReceiptRepositoryOrm(db)


@app.get("/")
def root():
    return {"message": "Warehouse Network API работает. Документация: /docs"}


@app.get("/warehouses", response_model=list[schemas.WarehouseRead])
def list_warehouses(city: str | None = None, db: Session = Depends(get_db)):
    query = db.query(models.Warehouse)
    if city:
        query = query.filter(models.Warehouse.city.ilike(f"%{city}%"))
    return query.order_by(models.Warehouse.id.desc()).all()


@app.post("/warehouses", response_model=schemas.WarehouseRead)
def create_warehouse(data: schemas.WarehouseCreate, db: Session = Depends(get_db)):
    return crud_create(db, models.Warehouse, data)


@app.put("/warehouses/{warehouse_id}", response_model=schemas.WarehouseRead)
def update_warehouse(warehouse_id: int, data: schemas.WarehouseCreate, db: Session = Depends(get_db)):
    return crud_update(db, models.Warehouse, warehouse_id, data)


@app.delete("/warehouses/{warehouse_id}")
def delete_warehouse(warehouse_id: int, db: Session = Depends(get_db)):
    return crud_delete(db, models.Warehouse, warehouse_id)


@app.get("/cargo-types", response_model=list[schemas.CargoTypeRead])
def list_cargo_types(name: str | None = None, db: Session = Depends(get_db)):
    query = db.query(models.CargoType)
    if name:
        query = query.filter(models.CargoType.name.ilike(f"%{name}%"))
    return query.order_by(models.CargoType.id.desc()).all()


@app.post("/cargo-types", response_model=schemas.CargoTypeRead)
def create_cargo_type(data: schemas.CargoTypeCreate, db: Session = Depends(get_db)):
    return crud_create(db, models.CargoType, data)


@app.put("/cargo-types/{cargo_type_id}", response_model=schemas.CargoTypeRead)
def update_cargo_type(cargo_type_id: int, data: schemas.CargoTypeCreate, db: Session = Depends(get_db)):
    return crud_update(db, models.CargoType, cargo_type_id, data)


@app.delete("/cargo-types/{cargo_type_id}")
def delete_cargo_type(cargo_type_id: int, db: Session = Depends(get_db)):
    return crud_delete(db, models.CargoType, cargo_type_id)


@app.get("/employees", response_model=list[schemas.EmployeeRead])
def list_employees(role: str | None = None, db: Session = Depends(get_db)):
    return crud_list(db, models.Employee, {"role": role})


@app.post("/employees", response_model=schemas.EmployeeRead)
def create_employee(data: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    return crud_create(db, models.Employee, data)


@app.put("/employees/{employee_id}", response_model=schemas.EmployeeRead)
def update_employee(employee_id: int, data: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    return crud_update(db, models.Employee, employee_id, data)


@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    return crud_delete(db, models.Employee, employee_id)


@app.post("/receipts", response_model=schemas.GoodsReceiptRead)
def create_receipt(
    data: schemas.GoodsReceiptCreate,
    mode: str = Query("orm", pattern="^(orm|sql)$"),
    db: Session = Depends(get_db),
):
    validate_movement_references(db, data)
    repo = get_receipt_repo(mode, db)
    return repo.add(data)


@app.get("/receipts", response_model=list[schemas.GoodsReceiptRead])
def list_receipts(
    warehouse_id: int | None = None,
    cargo_type_id: int | None = None,
    delivery_method: str | None = None,
    mode: str = Query("orm", pattern="^(orm|sql)$"),
    db: Session = Depends(get_db),
):
    repo = get_receipt_repo(mode, db)
    return repo.search(warehouse_id=warehouse_id, cargo_type_id=cargo_type_id, delivery_method=delivery_method)


@app.get("/receipts/{receipt_id}", response_model=schemas.GoodsReceiptRead)
def get_receipt(
    receipt_id: int,
    mode: str = Query("orm", pattern="^(orm|sql)$"),
    db: Session = Depends(get_db),
):
    repo = get_receipt_repo(mode, db)
    receipt = repo.get(receipt_id)
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return receipt


@app.put("/receipts/{receipt_id}", response_model=schemas.GoodsReceiptRead)
def update_receipt(
    receipt_id: int,
    data: schemas.GoodsReceiptUpdate,
    mode: str = Query("orm", pattern="^(orm|sql)$"),
    db: Session = Depends(get_db),
):
    repo = get_receipt_repo(mode, db)
    receipt = repo.get(receipt_id)
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")

    updates = data.model_dump(exclude_unset=True)
    current = receipt if isinstance(receipt, models.GoodsReceipt) else schemas.GoodsReceiptRead.model_validate(receipt)

    delivery_method = updates.get("delivery_method", current.delivery_method)
    vessel_number = validate_partial_vessel(
        updates.get("delivery_method"),
        updates.get("vessel_number"),
        current.delivery_method,
        current.vessel_number,
    )
    updates["delivery_method"] = delivery_method
    updates["vessel_number"] = vessel_number

    executor_id = updates.get("executor_id", current.executor_id)
    controller_id = updates.get("controller_id", current.controller_id)
    ensure_employee_bindings(db, executor_id, controller_id)

    if isinstance(receipt, models.GoodsReceipt):
        for key, value in updates.items():
            setattr(receipt, key, value)
        db.commit()
        db.refresh(receipt)
        return receipt

    full_data = current.model_dump()
    full_data.update(updates)
    updated = repo.update(receipt_id, schemas.GoodsReceiptCreate(**full_data))
    if not updated:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return updated


@app.delete("/receipts/{receipt_id}")
def delete_receipt(
    receipt_id: int,
    mode: str = Query("orm", pattern="^(orm|sql)$"),
    db: Session = Depends(get_db),
):
    repo = get_receipt_repo(mode, db)
    if not repo.delete(receipt_id):
        raise HTTPException(status_code=404, detail="Receipt not found")
    return {"message": "deleted"}


@app.post("/shipments", response_model=schemas.GoodsShipmentRead)
def create_shipment(data: schemas.GoodsShipmentCreate, db: Session = Depends(get_db)):
    validate_movement_references(db, data)
    shipment = models.GoodsShipment(**data.model_dump())
    db.add(shipment)
    db.commit()
    db.refresh(shipment)
    return shipment


@app.get("/shipments", response_model=list[schemas.GoodsShipmentRead])
def list_shipments(
    warehouse_id: int | None = None,
    cargo_type_id: int | None = None,
    delivery_method: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.GoodsShipment)
    if warehouse_id is not None:
        query = query.filter(models.GoodsShipment.warehouse_id == warehouse_id)
    if cargo_type_id is not None:
        query = query.filter(models.GoodsShipment.cargo_type_id == cargo_type_id)
    if delivery_method:
        query = query.filter(models.GoodsShipment.delivery_method == delivery_method)
    return query.order_by(models.GoodsShipment.id.desc()).all()


@app.get("/shipments/{shipment_id}", response_model=schemas.GoodsShipmentRead)
def get_shipment(shipment_id: int, db: Session = Depends(get_db)):
    shipment = db.query(models.GoodsShipment).filter(models.GoodsShipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@app.put("/shipments/{shipment_id}", response_model=schemas.GoodsShipmentRead)
def update_shipment(shipment_id: int, data: schemas.GoodsShipmentUpdate, db: Session = Depends(get_db)):
    shipment = db.query(models.GoodsShipment).filter(models.GoodsShipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    updates = data.model_dump(exclude_unset=True)
    vessel_number = validate_partial_vessel(
        updates.get("delivery_method"),
        updates.get("vessel_number"),
        shipment.delivery_method,
        shipment.vessel_number,
    )
    updates["vessel_number"] = vessel_number

    executor_id = updates.get("executor_id", shipment.executor_id)
    controller_id = updates.get("controller_id", shipment.controller_id)
    ensure_employee_bindings(db, executor_id, controller_id)

    for key, value in updates.items():
        setattr(shipment, key, value)
    db.commit()
    db.refresh(shipment)
    return shipment


@app.delete("/shipments/{shipment_id}")
def delete_shipment(shipment_id: int, db: Session = Depends(get_db)):
    return crud_delete(db, models.GoodsShipment, shipment_id)


@app.get("/stats")
def stats(db: Session = Depends(get_db)):
    popular_receipt = (
        db.query(models.CargoType.name, func.sum(models.GoodsReceipt.quantity).label("total_quantity"))
        .join(models.GoodsReceipt, models.GoodsReceipt.cargo_type_id == models.CargoType.id, isouter=True)
        .group_by(models.CargoType.id)
        .order_by(func.sum(models.GoodsReceipt.quantity).desc())
        .first()
    )
    sea_receipts = db.query(models.GoodsReceipt).filter(models.GoodsReceipt.delivery_method == "sea").count()
    land_receipts = db.query(models.GoodsReceipt).filter(models.GoodsReceipt.delivery_method == "land").count()

    return {
        "warehouses": db.query(models.Warehouse).count(),
        "cargo_types": db.query(models.CargoType).count(),
        "employees": db.query(models.Employee).count(),
        "receipts": db.query(models.GoodsReceipt).count(),
        "shipments": db.query(models.GoodsShipment).count(),
        "sea_receipts": sea_receipts,
        "land_receipts": land_receipts,
        "popular_cargo_type": popular_receipt[0] if popular_receipt else "нет данных",
        "popular_cargo_quantity": float(popular_receipt[1]) if popular_receipt and popular_receipt[1] else 0,
    }
