import { buildUrl, request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type InvoiceOut = Schemas["InvoiceOut"];
export type InvoiceStateOut = Schemas["InvoiceStateOut"];
export type BuyerIn = Schemas["BuyerIn"];
export type InvoiceKind = InvoiceOut["kind"];
export type InvoiceStatus = InvoiceOut["status"];

const byOrder = (id: number) => ({ params: { work_order_id: id } });
const byInvoice = (id: number) => ({ params: { invoice_id: id } });

/** İş emrinin fatura kartı: fatura, kayıtlı alıcı ve engel (UC-09 4). */
export const fetchInvoiceState = (workOrderId: number) =>
  request<InvoiceStateOut>(
    "GET",
    "/api/work-orders/{work_order_id}/invoice",
    undefined,
    byOrder(workOrderId),
  );

/** Taslak fatura; alıcı boşsa müşterinin kayıtlı fatura kimliği (FR-18). */
export const createInvoice = (workOrderId: number, buyer: BuyerIn | null) =>
  request<InvoiceStateOut>(
    "POST",
    "/api/work-orders/{work_order_id}/invoice",
    { buyer },
    byOrder(workOrderId),
  );

export const fetchInvoices = () =>
  request<InvoiceOut[]>("GET", "/api/invoices");

export const fetchInvoice = (invoiceId: number) =>
  request<InvoiceOut>(
    "GET",
    "/api/invoices/{invoice_id}",
    undefined,
    byInvoice(invoiceId),
  );

/** Test modunda gönderim: Gönderildi (test) ya da Hata (BR-21). */
export const sendInvoice = (invoiceId: number) =>
  request<InvoiceOut>(
    "POST",
    "/api/invoices/{invoice_id}/send",
    undefined,
    byInvoice(invoiceId),
  );

/** Taslak ya da Hata'daki faturanın alıcısını düzeltir (UC-09 7a). */
export const correctInvoice = (invoiceId: number, buyer: BuyerIn) =>
  request<InvoiceOut>(
    "POST",
    "/api/invoices/{invoice_id}/correction",
    buyer,
    byInvoice(invoiceId),
  );

export const invoicePdfUrl = (invoiceId: number) =>
  buildUrl("/api/invoices/{invoice_id}/pdf", byInvoice(invoiceId));

export const invoiceUblUrl = (invoiceId: number) =>
  buildUrl("/api/invoices/{invoice_id}/ubl", byInvoice(invoiceId));

/** Müşteri linkinden gönderilmiş faturanın PDF'i (FR-30). */
export const customerInvoiceUrl = (token: string) =>
  buildUrl("/api/public/links/{token}/invoice", { params: { token } });
