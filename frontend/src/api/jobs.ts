import { request } from "./client";
import type { components } from "./schema";

// Teknisyenin yolları (UC-05). Yanıtlarda fiyat alanı yoktur (FR-10).

type Schemas = components["schemas"];
export type JobCardOut = Schemas["JobCardOut"];
export type JobOut = Schemas["JobOut"];
export type JobLineOut = Schemas["JobLineOut"];
export type FindingOut = Schemas["FindingOut"];
export type ProposalIn = Schemas["ProposalIn"];
export type TransitionIn = Schemas["TransitionIn"];

const byId = (id: number | string) => ({ params: { work_order_id: id } });

/** İşlerim: atanmış, kapanmamış işler söz verilen zamana göre (FR-09). */
export const fetchMyJobs = () => request<JobCardOut[]>("GET", "/api/my-jobs");

export const fetchJob = (id: number | string) =>
  request<JobOut>("GET", "/api/my-jobs/{work_order_id}", undefined, byId(id));

// Durumu değiştiren her yol işin güncel görünümünü döner.

export const changeJobStatus = (id: number, body: TransitionIn) =>
  request<JobOut>(
    "POST",
    "/api/my-jobs/{work_order_id}/transitions",
    body,
    byId(id),
  );

/** Bulgu: renk, not ve fotoğraflar (multipart, FR-10, BR-13). */
export const addFinding = (id: number, form: FormData) =>
  request<JobOut>(
    "POST",
    "/api/work-orders/{work_order_id}/findings",
    form,
    byId(id),
  );

/** Bulguya bağlı fiyatsız kalem önerisi (FR-10). */
export const proposeLine = (findingId: number, body: ProposalIn) =>
  request<JobOut>("POST", "/api/findings/{finding_id}/lines", body, {
    params: { finding_id: findingId },
  });
