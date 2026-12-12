import { request } from "./client";
import type { components } from "./schema";

type Schemas = components["schemas"];
export type WorkOrderOut = Schemas["WorkOrderOut"];
export type LineOut = Schemas["LineOut"];
export type LineIn = Schemas["LineIn"];
export type AmountsOut = Schemas["AmountsOut"];
export type BoardOut = Schemas["BoardOut"];
export type BoardCardOut = Schemas["BoardCardOut"];
export type WorkshopBoardOut = Schemas["WorkshopBoardOut"];
export type WorkshopCardOut = Schemas["WorkshopCardOut"];
export type TechnicianOut = Schemas["TechnicianOut"];
export type AssignIn = Schemas["AssignIn"];
export type ScheduleIn = Schemas["ScheduleIn"];
export type TransitionIn = Schemas["TransitionIn"];

const byId = (id: number | string) => ({ params: { work_order_id: id } });
const byLine = (id: number) => ({ params: { line_id: id } });

/** Atölye panosu: kapanmamış iş emirleri durum kolonlarında (FR-08). */
export const fetchBoard = () => request<BoardOut>("GET", "/api/board");

/** Fiyatsız pano: TV modu ve teknisyen (FR-08, FR-24). */
export const fetchWorkshopBoard = () =>
  request<WorkshopBoardOut>("GET", "/api/workshop-board");

export const fetchTechnicians = () =>
  request<TechnicianOut[]>("GET", "/api/technicians");

export const fetchWorkOrder = (id: number | string) =>
  request<WorkOrderOut>(
    "GET",
    "/api/work-orders/{work_order_id}",
    undefined,
    byId(id),
  );

// Durumu değiştiren her yol iş emrinin güncel detayını döner.

export const assignWorkOrder = (id: number, body: AssignIn) =>
  request<WorkOrderOut>(
    "POST",
    "/api/work-orders/{work_order_id}/assign",
    body,
    byId(id),
  );

export const saveSchedule = (id: number, body: ScheduleIn) =>
  request<WorkOrderOut>(
    "PUT",
    "/api/work-orders/{work_order_id}/schedule",
    body,
    byId(id),
  );

export const changeStatus = (id: number, body: TransitionIn) =>
  request<WorkOrderOut>(
    "POST",
    "/api/work-orders/{work_order_id}/transitions",
    body,
    byId(id),
  );

export const addLine = (id: number, body: LineIn) =>
  request<WorkOrderOut>(
    "POST",
    "/api/work-orders/{work_order_id}/lines",
    body,
    byId(id),
  );

export const updateLine = (lineId: number, body: LineIn) =>
  request<WorkOrderOut>("PUT", "/api/lines/{line_id}", body, byLine(lineId));

export const deleteLine = (lineId: number) =>
  request<WorkOrderOut>(
    "DELETE",
    "/api/lines/{line_id}",
    undefined,
    byLine(lineId),
  );
