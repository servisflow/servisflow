import { request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type PaymentsOut = Schemas["PaymentsOut"];
export type PaymentOut = Schemas["PaymentOut"];
export type PaymentIn = Schemas["PaymentIn"];
export type PaymentMethod = PaymentOut["method"];
export type PaymentStatus = Schemas["BalanceOut"]["status"];

/** İş emrinin ödeme özeti ve tahsilatları (FR-17, KT-4). */
export const fetchPayments = (workOrderId: number) =>
  request<PaymentsOut>(
    "GET",
    "/api/work-orders/{work_order_id}/payments",
    undefined,
    { params: { work_order_id: workOrderId } },
  );

/** Tahsilat kaydeder; bakiyeyi aşan tutar alan hatası alır (BR-17). */
export const recordPayment = (workOrderId: number, body: PaymentIn) =>
  request<PaymentsOut>(
    "POST",
    "/api/work-orders/{work_order_id}/payments",
    body,
    { params: { work_order_id: workOrderId } },
  );

/** Yanlış tahsilatın ters kaydı; yalnız servis sahibi (BR-18). */
export const reversePayment = (paymentId: number, reason: string) =>
  request<PaymentsOut>(
    "POST",
    "/api/payments/{payment_id}/reversal",
    { reason },
    { params: { payment_id: paymentId } },
  );
