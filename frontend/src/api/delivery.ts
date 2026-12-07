import { buildUrl, request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type DeliveryOut = Schemas["DeliveryOut"];
export type SlipOut = Schemas["SlipOut"];
export type HandoverIn = Schemas["HandoverIn"];

const byId = (id: number | string) => ({ params: { work_order_id: id } });

/** Kapanış ekranı (S6): kontrol bilgisi ve fiş; teslimden sonra kayıtlı fiş. */
export const fetchDelivery = (id: number | string) =>
  request<DeliveryOut>(
    "GET",
    "/api/work-orders/{work_order_id}/delivery",
    undefined,
    byId(id),
  );

/** İşi kapatır ve teslim eder (FR-14); eksik madde 400, teslim edilmişse 409. */
export const closeWorkOrder = (id: number, body: HandoverIn) =>
  request<DeliveryOut>(
    "POST",
    "/api/work-orders/{work_order_id}/close",
    body,
    byId(id),
  );

/** Servis fişindeki teslim alan imzası (FR-19). */
export const slipSignatureUrl = (id: number) =>
  buildUrl("/api/work-orders/{work_order_id}/slip/signature", byId(id));
