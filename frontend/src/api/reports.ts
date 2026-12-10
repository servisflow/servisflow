import { request } from "./client";
import type { components } from "./schema";

export type DashboardOut = components["schemas"]["DashboardOut"];

/** Raporlar ve yönetici panosu (FR-20): `start`–`end` İstanbul günleri. */
export const fetchDashboard = (start: string, end: string) =>
  request<DashboardOut>("GET", "/api/reports/dashboard", undefined, {
    query: { start, end },
  });
