from datetime import datetime
from typing import List
from pydantic import BaseModel, ConfigDict, Field


class MenuItemOut(BaseModel):
    id: int
    name: str
    price: float
    stock: int
    is_available: bool

    model_config = ConfigDict(from_attributes=True)


class AvailabilityUpdate(BaseModel):
    is_available: bool


class OrderItemInput(BaseModel):
    menu_item_id: int
    quantity: int = Field(..., gt=0, description="Quantity must be greater than 0")


class OrderCreate(BaseModel):
    pickup_time: datetime
    items: List[OrderItemInput] = Field(..., min_length=1)


class OrderItemOut(BaseModel):
    menu_item_id: int
    quantity: int
    unit_price: float

    model_config = ConfigDict(from_attributes=True)


class OrderOut(BaseModel):
    id: int
    pickup_time: datetime
    total_price: float
    items: List[OrderItemOut]

    model_config = ConfigDict(from_attributes=True)