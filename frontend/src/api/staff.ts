import { request } from "./client";
import type { components } from "./schema";

export type StaffOut = components["schemas"]["StaffOut"];
export type StaffIn = components["schemas"]["StaffIn"];

// Yol parametreli istekler için: request() yolu OpenAPI'deki kalıptan denetler.
type StaffPath =
  | "/api/staff/{staff_id}"
  | "/api/staff/{staff_id}/deactivate"
  | "/api/staff/{staff_id}/activate";
const staffPath = (pattern: StaffPath, id: number) =>
  pattern.replace("{staff_id}", String(id)) as StaffPath;

export const listStaff = () => request<StaffOut[]>("GET", "/api/staff");

export const addStaff = (body: StaffIn) =>
  request<StaffOut>("POST", "/api/staff", body);

/** Rol ve teknisyenin uzmanlığı; boş uzmanlık silinir (FR-02). */
export const changeRole = (
  id: number,
  role: StaffOut["role"],
  specialty: string,
) =>
  request<StaffOut>("PATCH", staffPath("/api/staff/{staff_id}", id), {
    role,
    specialty,
  });

export const deactivateStaff = (id: number) =>
  request<StaffOut>("POST", staffPath("/api/staff/{staff_id}/deactivate", id));

/** Pasif personeli yeniden etkinleştirir (BR-16). */
export const activateStaff = (id: number) =>
  request<StaffOut>("POST", staffPath("/api/staff/{staff_id}/activate", id));
