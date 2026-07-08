from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import engine, Base, get_db
from model import ParkingSlot

Base.metadata.create_all(bind=engine)

app = FastAPI()


# Pydantic Schema
class ParkingSlotCreate(BaseModel):
    slot_code: str
    zone_name: str = Field(..., min_length=3)
    max_weight: int = Field(..., gt=0)


# Response Format
def response_data(statusCode, message, error, data, path):
    return {
        "statusCode": statusCode,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# Exception Handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=response_data(
            exc.status_code,
            exc.detail,
            "Not Found" if exc.status_code == 404 else "Bad Request",
            None,
            request.url.path
        )
    )


# POST /parking-slots
@app.post("/parking-slots", status_code=201)
def create_slot(
        parking: ParkingSlotCreate,
        request: Request,
        db: Session = Depends(get_db)
):

    new_slot = ParkingSlot(
        slot_code=parking.slot_code,
        zone_name=parking.zone_name,
        max_weight=parking.max_weight
    )

    try:
        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)

        return response_data(
            201,
            "Thêm vị trí đỗ xe thành công",
            None,
            {
                "id": new_slot.id,
                "slot_code": new_slot.slot_code,
                "zone_name": new_slot.zone_name,
                "max_weight": new_slot.max_weight,
                "is_available": new_slot.is_available
            },
            request.url.path
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="slot_code already exists"
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error"
        )


# GET /parking-slots
@app.get("/parking-slots")
def get_all_slots(
        request: Request,
        db: Session = Depends(get_db)
):

    slots = db.query(ParkingSlot).all()

    data = []

    for slot in slots:
        data.append({
            "id": slot.id,
            "slot_code": slot.slot_code,
            "zone_name": slot.zone_name,
            "max_weight": slot.max_weight,
            "is_available": slot.is_available
        })

    return response_data(
        200,
        "Lấy danh sách vị trí đỗ xe thành công",
        None,
        data,
        request.url.path
    )


# GET /parking-slots/{id}
@app.get("/parking-slots/{slot_id}")
def get_slot(
        slot_id: int,
        request: Request,
        db: Session = Depends(get_db)
):

    slot = db.query(ParkingSlot).filter(
        ParkingSlot.id == slot_id
    ).first()

    if slot is None:
        raise HTTPException(
            status_code=404,
            detail="Parking slot not found"
        )

    return response_data(
        200,
        "Lấy thông tin vị trí đỗ xe thành công",
        None,
        {
            "id": slot.id,
            "slot_code": slot.slot_code,
            "zone_name": slot.zone_name,
            "max_weight": slot.max_weight,
            "is_available": slot.is_available
        },
        request.url.path
    )