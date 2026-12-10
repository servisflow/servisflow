import { request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type AppointmentOut = Schemas["AppointmentOut"];
export type AppointmentIn = Schemas["AppointmentIn"];
export type AppointmentChangeIn = Schemas["AppointmentChangeIn"];
export type AppointmentStatus = AppointmentOut["status"];

const byId = (id: number) => ({ params: { appointment_id: id } });

/** Gün ya da hafta görünümü (S11): `start` İstanbul günü, `days` 1–7. */
export const fetchCalendar = (start: string, days: number) =>
  request<AppointmentOut[]>("GET", "/api/appointments", undefined, {
    query: { start, days: String(days) },
  });

/** Yeni randevu Bekleniyor durumunda (FR-16, BR-19). */
export const createAppointment = (body: AppointmentIn) =>
  request<AppointmentOut>("POST", "/api/appointments", body);

/** Başlamamış randevunun saati ve talebi (UC-08 2c). */
export const updateAppointment = (id: number, body: AppointmentChangeIn) =>
  request<AppointmentOut>(
    "PUT",
    "/api/appointments/{appointment_id}",
    body,
    byId(id),
  );

/** Başlamamış randevuyu siler (BR-16). */
export const deleteAppointment = (id: number) =>
  request<void>(
    "DELETE",
    "/api/appointments/{appointment_id}",
    undefined,
    byId(id),
  );

/** Gelmedi: yalnız başlangıçtan sonra (BR-19). */
export const markNoShow = (id: number) =>
  request<AppointmentOut>(
    "POST",
    "/api/appointments/{appointment_id}/no-show",
    undefined,
    byId(id),
  );

/** Geldi · Kabul başlat: randevu Geldi olur (UC-08 4–5). */
export const arriveAppointment = (id: number) =>
  request<AppointmentOut>(
    "POST",
    "/api/appointments/{appointment_id}/arrive",
    undefined,
    byId(id),
  );
