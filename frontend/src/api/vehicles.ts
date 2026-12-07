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
