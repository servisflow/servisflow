import { request } from "./client";
import type { components } from "./schema";
import type { WorkOrderOut } from "./workorders";

type Schemas = components["schemas"];
export type PackageOut = Schemas["PackageOut"];
export type PackageIn = Schemas["PackageIn"];
export type CheckItemOut = Schemas["CheckItemOut"];
export type CheckItemIn = Schemas["CheckItemIn"];

/** Paketler; `all` pasifleri de getirir (ayarlar, FR-23). */
export const fetchPackages = (all = false) =>
  request<PackageOut[]>("GET", "/api/packages", undefined, {
    query: all ? { all: "true" } : {},
  });

export const createPackage = (body: PackageIn) =>
  request<PackageOut>("POST", "/api/packages", body);

export const updatePackage = (id: number, body: PackageIn) =>
  request<PackageOut>("PUT", "/api/packages/{package_id}", body, {
    params: { package_id: id },
  });

export const setPackageActive = (id: number, active: boolean) =>
  request<PackageOut>(
    "PUT",
    "/api/packages/{package_id}/active",
    { active },
    { params: { package_id: id } },
  );

/** Paketi iş emrine ekler; her kalem ayrı kalem olur (BR-25, BR-09). */
export const addPackage = (workOrderId: number, packageId: number) =>
  request<WorkOrderOut>(
    "POST",
    "/api/work-orders/{work_order_id}/packages",
    { package_id: packageId },
    { params: { work_order_id: workOrderId } },
  );

/** Kontrol maddeleri; `all` pasifleri de getirir. */
export const fetchCheckItems = (all = false) =>
  request<CheckItemOut[]>("GET", "/api/check-items", undefined, {
    query: all ? { all: "true" } : {},
  });

export const createCheckItem = (body: CheckItemIn) =>
  request<CheckItemOut>("POST", "/api/check-items", body);

export const updateCheckItem = (id: number, body: CheckItemIn) =>
  request<CheckItemOut>("PUT", "/api/check-items/{item_id}", body, {
    params: { item_id: id },
  });
