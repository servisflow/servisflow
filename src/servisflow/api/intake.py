"""Araç kabulü ve fotoğraf yolları (UC-03; FR-05, ADR-012).

Kabul `multipart/form-data` ile gelir: metin alanları ve açı başına bir dosya
(`photo_front`, `photo_rear`, `photo_left`, `photo_right`), isteğe bağlı
birden çok `photo_damage`. Dosyalar burada okunmaz; servis yetki ve açı
sayısı denetiminden sonra okur. Tür, boyut ve zorunlu açı kuralları servis
katmanındadır ve alan hatası olarak döner.
Kabulü değiştiren yol yoktur (BR-08).
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, File, Form, Response, UploadFile
from pydantic import BaseModel

from servisflow.api.deps import ClockDep, CurrentActor, DbSession, RecordId
from servisflow.services import intake, photos
from servisflow.services.intake import PhotoAngle, PhotoUpload, Status
from servisflow.services.vehicles import format_plate

router = APIRouter(prefix="/api", tags=["intake"])

# Asıl uzunluk kuralları servis katmanındadır; bu sınırlar aşırı büyük alanı keser.
# Servis sınırının en az iki katıdır; sınırı biraz aşan alan servisin alan
# hatasını alır (ör. 201 karakterlik km gerekçesi).
TEXT_LIMIT = 400
COMPLAINT_LIMIT = 2000
PHOTO_HEADERS = {"Cache-Control": "private, no-store"}

Photo = Annotated[UploadFile | None, File()]


class IntakeCreatedOut(BaseModel):
    work_order_id: int
    number: str


class PhotoOut(BaseModel):
    id: int
    angle: PhotoAngle


class IntakeOut(BaseModel):
    """Kilitli kabul belgesi ve açtığı iş emrinin başlığı."""

    work_order_id: int
    number: str
    status: Status
    opened_at: datetime
    vehicle_id: int
    plate: str
    plate_foreign: bool
    brand: str
    model: str
    model_year: int | None
    owner_name: str
    km_in: int
    km_reason: str | None
    complaint: str
    handed_over_by: str
    handed_over_at: datetime
    received_by: str
    photos: list[PhotoOut]


@router.post("/vehicles/{vehicle_id}/intakes", status_code=201)
def create_intake(
    vehicle_id: RecordId,
    session: DbSession,
    clock: ClockDep,
    actor: CurrentActor,
    km_in: Annotated[int | None, Form()] = None,
    complaint: Annotated[str, Form(max_length=COMPLAINT_LIMIT)] = "",
    handed_over_by: Annotated[str, Form(max_length=TEXT_LIMIT)] = "",
    declaration_accepted: Annotated[bool, Form()] = False,
    km_reason: Annotated[str | None, Form(max_length=TEXT_LIMIT)] = None,
    appointment_id: Annotated[int | None, Form(ge=1)] = None,
    photo_front: Photo = None,
    photo_rear: Photo = None,
    photo_left: Photo = None,
    photo_right: Photo = None,
    photo_damage: Annotated[list[UploadFile] | None, File()] = None,
) -> IntakeCreatedOut:
    by_angle = {
        PhotoAngle.FRONT: photo_front,
        PhotoAngle.REAR: photo_rear,
        PhotoAngle.LEFT: photo_left,
        PhotoAngle.RIGHT: photo_right,
    }
    uploads = [PhotoUpload(a, f.file) for a, f in by_angle.items() if f is not None]
    uploads += [PhotoUpload(PhotoAngle.DAMAGE, f.file) for f in photo_damage or []]
    work_order = intake.create_intake(
        session,
        clock,
        actor,
        vehicle_id,
        km_in=km_in,
        complaint=complaint,
        photos=uploads,
        handed_over_by=handed_over_by,
        declaration_accepted=declaration_accepted,
        km_reason=km_reason,
        appointment_id=appointment_id,
    )
    return IntakeCreatedOut(work_order_id=work_order.id, number=work_order.number)


@router.get("/work-orders/{work_order_id}/intake")
def intake_record(
    work_order_id: RecordId, session: DbSession, actor: CurrentActor
) -> IntakeOut:
    record = intake.intake_record(session, actor, work_order_id)
    work_order, saved, vehicle = record.work_order, record.intake, record.vehicle
    return IntakeOut(
        work_order_id=work_order.id,
        number=work_order.number,
        status=Status(work_order.status),
        opened_at=work_order.opened_at,
        vehicle_id=vehicle.id,
        plate=format_plate(vehicle.plate_normalized, vehicle.plate_foreign),
        plate_foreign=vehicle.plate_foreign,
        brand=vehicle.brand,
        model=vehicle.model,
        model_year=vehicle.model_year,
        owner_name=record.owner.full_name,
        km_in=saved.km_in,
        km_reason=saved.km_reason,
        complaint=saved.complaint,
        handed_over_by=saved.handed_over_by,
        handed_over_at=saved.handed_over_at,
        received_by=record.received_by,
        photos=[PhotoOut(id=ref.id, angle=ref.angle) for ref in record.photos],
    )


@router.get(
    "/photos/{photo_id}",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}},
)
def photo(photo_id: RecordId, session: DbSession, actor: CurrentActor) -> Response:
    """Temizlenmiş JPEG; tarayıcı ve ara sunucular saklamaz (ADR-012)."""
    data = photos.photo_bytes(session, actor, photo_id)
    return Response(data, media_type="image/jpeg", headers=PHOTO_HEADERS)
