import { buildUrl, request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type IntakeOut = Schemas["IntakeOut"];
export type IntakeCreatedOut = Schemas["IntakeCreatedOut"];
export type PhotoAngle = Schemas["PhotoOut"]["angle"];

/** Kabul formu: metin alanları ve açı başına dosya (multipart, FR-05). */
export const createIntake = (vehicleId: number | string, form: FormData) =>
  request<IntakeCreatedOut>(
    "POST",
    "/api/vehicles/{vehicle_id}/intakes",
    form,
    { params: { vehicle_id: vehicleId } },
  );

export const fetchIntake = (workOrderId: number | string) =>
  request<IntakeOut>(
    "GET",
    "/api/work-orders/{work_order_id}/intake",
    undefined,
    { params: { work_order_id: workOrderId } },
  );

/** Fotoğrafın adresi; tarayıcı oturum çereziyle ister (ADR-012). */
export const photoUrl = (photoId: number) =>
  buildUrl("/api/photos/{photo_id}", { params: { photo_id: photoId } });
