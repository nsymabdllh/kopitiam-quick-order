from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import MenuItem

SQLALCHEMY_TEST_URL = "sqlite://"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

def setup_function():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    db.add_all([
        MenuItem(id=1, name="Nasi Lemak", price=5.50, stock=1, is_available=True),
        MenuItem(id=2, name="Teh Tarik", price=2.50, stock=10, is_available=True),
        MenuItem(id=3, name="Roti Canai", price=2.00, stock=0, is_available=False),
    ])
    db.commit()
    db.close()

def future_pickup_iso() -> str:
    return (datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat()

def test_order_total_calculation():
    response = client.post(
        "/orders",
        json={
            "pickup_time": future_pickup_iso(),
            "items": [
                {"menu_item_id": 1, "quantity": 1},
                {"menu_item_id": 2, "quantity": 2},
            ],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["total_price"] == 10.50

def test_reject_sold_out_item():
    first = client.post(
        "/orders",
        json={"pickup_time": future_pickup_iso(), "items": [{"menu_item_id": 1, "quantity": 1}]},
    )
    assert first.status_code == 201

    second = client.post(
        "/orders",
        json={"pickup_time": future_pickup_iso(), "items": [{"menu_item_id": 1, "quantity": 1}]},
    )
    assert second.status_code == 409
    assert second.json()["detail"] == "Item sold out"

def test_reject_invalid_quantity_and_missing_pickup_time():
    bad_qty = client.post(
        "/orders",
        json={"pickup_time": future_pickup_iso(), "items": [{"menu_item_id": 2, "quantity": 0}]},
    )
    assert bad_qty.status_code == 422

    neg_qty = client.post(
        "/orders",
        json={"pickup_time": future_pickup_iso(), "items": [{"menu_item_id": 2, "quantity": -2}]},
    )
    assert neg_qty.status_code == 422

    missing_pickup = client.post(
        "/orders",
        json={"items": [{"menu_item_id": 2, "quantity": 1}]},
    )
    assert missing_pickup.status_code == 422
