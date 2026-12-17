import { request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type SearchOut = Schemas["SearchOut"];
export type SearchHit = Schemas["SearchHitOut"];
export type MatchReason = SearchHit["reasons"][number];
export type CustomerOut = Schemas["CustomerOut"];
export type CustomerKind = CustomerOut["kind"];
export type VehicleIn = Schemas["VehicleIn"];
export type NewOwnerIn = Schemas["NewOwnerIn"];
export type VehicleCard = Schemas["VehicleCardOut"];
export type CreatedOut = Schemas["CreatedOut"];

export const searchVehicles = (q: string) =>
  request<SearchOut>("GET", "/api/search", undefined, { query: { q } });

export const searchCustomers = (q: string) =>
  request<CustomerOut[]>("GET", "/api/customers", undefined, { query: { q } });

export const registerVehicle = (vehicle: VehicleIn) =>
  request<CreatedOut>("POST", "/api/vehicles", vehicle);

export const fetchVehicleCard = (id: number | string) =>
  request<VehicleCard>("GET", "/api/vehicles/{vehicle_id}", undefined, {
    params: { vehicle_id: id },
  });

export type VehicleHistory = Schemas["VehicleHistoryOut"];
export type OwnerChangeIn = Schemas["OwnerChangeIn"];
const byVehicle = (id: number | string) => ({ params: { vehicle_id: id } });

/** Plaka, sahiplik ve km geçmişi (FR-26). */
export const fetchVehicleHistory = (id: number | string) =>
  request<VehicleHistory>(
    "GET",
    "/api/vehicles/{vehicle_id}/history",
    undefined,
    byVehicle(id),
  );

/** Plaka değişikliği; eski plaka geçmişte kalır (FR-26, BR-04). */
export const changePlate = (id: number, plate: string, plateForeign: boolean) =>
  request<VehicleHistory>(
    "PUT",
    "/api/vehicles/{vehicle_id}/plate",
    { plate, plate_foreign: plateForeign },
    byVehicle(id),
  );

/** Sahip değişikliği; eski sahip geçmişte kalır (FR-26). */
export const changeOwner = (id: number, body: OwnerChangeIn) =>
  request<VehicleHistory>(
    "PUT",
    "/api/vehicles/{vehicle_id}/owner",
    body,
    byVehicle(id),
  );

/** "Yeni teklife ekle": ertelenen kalem açık iş emrine önerildi (FR-26). */
export const copyDeferredLine = (lineId: number) =>
  request<CreatedOut>("POST", "/api/lines/{line_id}/copy", undefined, {
    params: { line_id: lineId },
  });
