import { request } from "./client";
import type { components } from "./schema";

export type StaffOut = components["schemas"]["StaffOut"];
export type StaffIn = components["schemas"]["StaffIn"];

// Yol parametreli istekler için: request() yolu OpenAPI'deki kalıptan denetler.
type StaffPath = "/api/staff/{staff_id}" | "/api/staff/{staff_id}/deactivate";
const staffPath = (pattern: StaffPath, id: number) =>
  pattern.replace("{staff_id}", String(id)) as StaffPath;

export const listStaff = () => request<StaffOut[]>("GET", "/api/staff");

export const addStaff = (body: StaffIn) =>
  request<StaffOut>("POST", "/api/staff", body);

export const changeRole = (id: number, role: StaffOut["role"]) =>
  request<StaffOut>("PATCH", staffPath("/api/staff/{staff_id}", id), { role });

export const deactivateStaff = (id: number) =>
  request<StaffOut>("POST", staffPath("/api/staff/{staff_id}/deactivate", id));
