from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.dependencies import (
    AppSettings,
    DbSession,
    get_owner_session,
    require_csrf,
    require_fresh_owner,
)
from app.models.accounts import Admin, AdminSession
from app.models.enums import PaymentStatus
from app.models.orders import Payment, PaymentProof
from app.schemas.owner_operations import (
    DeliveryZoneInput,
    DeliveryZoneOwnerResponse,
    OperatingHourResponse,
    OperatingHoursUpdate,
    OwnerOperationsSettings,
    OwnerPaymentResponse,
    PaymentStatusUpdate,
)
from app.services.owner_operations import (
    list_payments,
    operations_settings,
    save_delivery_zone,
    save_operating_hours,
    update_payment_status,
)

router = APIRouter(prefix="/owner", tags=["owner-operations"])
CurrentOwner = Annotated[tuple[Admin, AdminSession], Depends(get_owner_session)]
FreshOwner = Annotated[tuple[Admin, AdminSession], Depends(require_fresh_owner)]
Csrf = Annotated[None, Depends(require_csrf)]


@router.get("/payments", response_model=list[OwnerPaymentResponse])
async def payments(
    _: CurrentOwner,
    db: DbSession,
    payment_status: Annotated[PaymentStatus | None, Query(alias="status")] = None,
) -> list[OwnerPaymentResponse]:
    return await list_payments(db, payment_status)


@router.patch("/payments/{payment_id}", response_model=OwnerPaymentResponse)
async def change_payment_status(
    payment_id: int,
    payload: PaymentStatusUpdate,
    owner: FreshOwner,
    db: DbSession,
    _: Csrf,
) -> OwnerPaymentResponse:
    return await update_payment_status(
        db, owner[0], payment_id, payload.status, payload.rejection_reason
    )


@router.get("/payments/{payment_id}/proof", response_class=FileResponse)
async def payment_proof(
    payment_id: int, _: CurrentOwner, db: DbSession, settings: AppSettings
) -> FileResponse:
    payment = await db.scalar(
        select(Payment)
        .where(Payment.id == payment_id)
        .options(selectinload(Payment.proof))
    )
    if payment is None or payment.proof is None:
        raise HTTPException(status_code=404, detail="Payment proof not found")
    proof: PaymentProof = payment.proof
    root = settings.PRIVATE_UPLOAD_ROOT.resolve()
    path = (root / proof.storage_key).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Payment proof not found")
    return FileResponse(path, media_type=proof.mime_type)


@router.get("/settings/operations", response_model=OwnerOperationsSettings)
async def get_operations_settings(
    _: CurrentOwner, db: DbSession
) -> OwnerOperationsSettings:
    return await operations_settings(db)


@router.post("/settings/delivery-zones", response_model=DeliveryZoneOwnerResponse)
async def add_delivery_zone(
    payload: DeliveryZoneInput, owner: FreshOwner, db: DbSession, _: Csrf
) -> DeliveryZoneOwnerResponse:
    return DeliveryZoneOwnerResponse.model_validate(
        await save_delivery_zone(db, owner[0], payload)
    )


@router.put(
    "/settings/delivery-zones/{zone_id}", response_model=DeliveryZoneOwnerResponse
)
async def edit_delivery_zone(
    zone_id: int,
    payload: DeliveryZoneInput,
    owner: FreshOwner,
    db: DbSession,
    _: Csrf,
) -> DeliveryZoneOwnerResponse:
    return DeliveryZoneOwnerResponse.model_validate(
        await save_delivery_zone(db, owner[0], payload, zone_id)
    )


@router.put("/settings/operating-hours", response_model=list[OperatingHourResponse])
async def edit_operating_hours(
    payload: OperatingHoursUpdate,
    owner: FreshOwner,
    db: DbSession,
    _: Csrf,
) -> list[OperatingHourResponse]:
    values = await save_operating_hours(db, owner[0], payload)
    return [OperatingHourResponse.model_validate(item) for item in values]
