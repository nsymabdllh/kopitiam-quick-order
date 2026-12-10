from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine, get_db
from app.models import MenuItem, Order, OrderItem
from app.schemas import AvailabilityUpdate, MenuItemOut, OrderCreate, OrderOut


def seed_menu():
    db = SessionLocal()
    try:
        if db.query(MenuItem).count() == 0:
            db.add_all([
                MenuItem(name="Nasi Lemak Ayam", price=6.50, stock=15, is_available=True),
                MenuItem(name="Teh Tarik", price=2.50, stock=30, is_available=True),
                MenuItem(name="Kaya Butter Toast", price=3.20, stock=20, is_available=True),
                MenuItem(name="Kopi O Kosong", price=2.00, stock=25, is_available=True),
            ])
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_menu()
    yield


app = FastAPI(title="Kopitiam Quick Order API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database check failed: {exc}",
        )


@app.get("/menu", response_model=list[MenuItemOut])
def list_menu(db: Session = Depends(get_db)):
    return db.query(MenuItem).order_by(MenuItem.id).all()


@app.patch("/menu/{item_id}/availability", response_model=MenuItemOut)
def update_availability(item_id: int, payload: AvailabilityUpdate, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    item.is_available = payload.is_available
    db.commit()
    db.refresh(item)
    return item


@app.get("/orders", response_model=list[OrderOut])
def list_orders(db: Session = Depends(get_db)):
    return db.query(Order).order_by(Order.id.desc()).all()


@app.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(order_in: OrderCreate, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    pickup = order_in.pickup_time if order_in.pickup_time.tzinfo else order_in.pickup_time.replace(tzinfo=timezone.utc)
    if pickup <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pickup time must be in the future",
        )

    total_price = 0.0
    line_items: list[OrderItem] = []

    try:
        for req_item in order_in.items:
            if req_item.quantity <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Quantity must be greater than 0",
                )

            menu_item = (
                db.query(MenuItem)
                .filter(MenuItem.id == req_item.menu_item_id)
                .with_for_update()
                .first()
            )
            if not menu_item:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Menu item {req_item.menu_item_id} not found",
                )
            if not menu_item.is_available or menu_item.stock < req_item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Item sold out",
                )

            menu_item.stock -= req_item.quantity
            line_total = round(menu_item.price * req_item.quantity, 2)
            total_price = round(total_price + line_total, 2)
            line_items.append(
                OrderItem(
                    menu_item_id=menu_item.id,
                    quantity=req_item.quantity,
                    unit_price=menu_item.price,
                )
            )

        order = Order(pickup_time=pickup, total_price=total_price, items=line_items)
        db.add(order)
        db.commit()
        db.refresh(order)
        return order
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
