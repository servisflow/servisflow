import { request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type WorkOrderPage = Schemas["OrderListPageOut"];
export type WorkOrderRow = Schemas["OrderListRowOut"];
export type VehiclePage = Schemas["VehiclePageOut"];
export type CustomerPage = Schemas["CustomerPageOut"];
export type CustomerCard = Schemas["CustomerCardOut"];
export type CustomerIn = Schemas["CustomerIn"];

/** Boş değerleri atar; sorgu dizesi yalnız dolu süzgeçleri taşır. */
const query = (values: Record<string, string | number | undefined>) =>
  Object.fromEntries(
    Object.entries(values)
      .filter(([, value]) => value !== undefined && value !== "")
      .map(([key, value]) => [key, String(value)]),
  );

export type WorkOrderFilters = {
  q?: string;
  status?: string;
  date_from?: string;
  date_to?: string;
  paid?: string;
  page?: number;
};

/** S14: iş emirleri; durum, açılış günü ve ödeme durumu süzgeci (FR-21). */
export const fetchWorkOrderList = (filters: WorkOrderFilters) =>
  request<WorkOrderPage>("GET", "/api/lists/work-orders", undefined, {
    query: query(filters),
  });

/** S15: araçlar (FR-21). */
export const fetchVehicleList = (q: string, page: number) =>
  request<VehiclePage>("GET", "/api/lists/vehicles", undefined, {
    query: query({ q, page }),
  });

/** S16: müşteriler (FR-21). */
export const fetchCustomerList = (q: string, page: number) =>
  request<CustomerPage>("GET", "/api/lists/customers", undefined, {
    query: query({ q, page }),
  });

/** S16b: müşteri kartı (FR-22). */
export const fetchCustomerCard = (id: string) =>
  request<CustomerCard>("GET", "/api/customers/{customer_id}", undefined, {
    params: { customer_id: id },
  });

/** Müşteri bilgisi ve izinleri; izin değişimi zamanıyla kaydedilir (UC-11 4a). */
export const updateCustomer = (id: number, body: CustomerIn) =>
  request<CustomerCard>("PUT", "/api/customers/{customer_id}", body, {
    params: { customer_id: id },
  });
