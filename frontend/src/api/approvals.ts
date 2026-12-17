import { buildUrl, request } from "./client";
import type { components } from "./schema";
import type { WorkOrderOut } from "./workorders";

type Schemas = components["schemas"];
export type ApprovalRequestOut = Schemas["ApprovalRequestOut"];
export type ApprovalRecordOut = Schemas["ApprovalRecordOut"];
export type PhoneDecisionIn = Schemas["PhoneDecisionIn"];
export type DecisionIn = Schemas["DecisionIn"];
export type CustomerView = Schemas["CustomerViewOut"];
export type CustomerLine = Schemas["CustomerLineOut"];
export type CustomerFinding = Schemas["CustomerFindingOut"];
export type CustomerDecisionIn = Schemas["CustomerDecisionIn"];
export type CustomerDecisionOut = Schemas["CustomerDecisionOut"];
export type ShopContact = Schemas["ShopContactOut"];

const byId = (id: number) => ({ params: { work_order_id: id } });
const byToken = (token: string) => ({ params: { token } });

// Personel yolları (UC-06 2, 3a): oturum ve CSRF başlığı gerekir.

/** "Onay iste": iş emri Onay bekliyor'a geçer; link, mesaj ve WhatsApp adresi döner. */
export const requestApproval = (id: number) =>
  request<ApprovalRequestOut>(
    "POST",
    "/api/work-orders/{work_order_id}/approval-request",
    undefined,
    byId(id),
  );

/** "Durum linki" ya da "Linki göster": açık iş emrinin tek linki (yoksa üretilir) ve hazır mesaj; durum değişmez (FR-29). */
export const showApprovalLink = (id: number) =>
  request<ApprovalRequestOut>(
    "POST",
    "/api/work-orders/{work_order_id}/approval-link",
    undefined,
    byId(id),
  );

/** Telefonla alınan kararı danışman yazar (UC-06 3a). */
export const recordPhoneDecision = (id: number, body: PhoneDecisionIn) =>
  request<WorkOrderOut>(
    "POST",
    "/api/work-orders/{work_order_id}/phone-decision",
    body,
    byId(id),
  );

// Müşteri yolları: oturum yok, yalnız link anahtarı (ADR-016).

export const fetchCustomerView = (token: string) =>
  request<CustomerView>(
    "GET",
    "/api/public/links/{token}",
    undefined,
    byToken(token),
  );

export const submitCustomerDecision = (
  token: string,
  body: CustomerDecisionIn,
) =>
  request<CustomerDecisionOut>(
    "POST",
    "/api/public/links/{token}/decision",
    body,
    byToken(token),
  );

/** Geçersiz linkte gösterilen servis adı ve telefonu (UC-06 4a). */
export const fetchShopContact = () =>
  request<ShopContact>("GET", "/api/public/shop");

export const customerPhotoUrl = (token: string, photoId: number) =>
  buildUrl("/api/public/links/{token}/photos/{photo_id}", {
    params: { token, photo_id: photoId },
  });
