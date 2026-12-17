import type { IntakeOut } from "../api/intake";
import type { FindingOut, JobLineOut, JobOut } from "../api/jobs";

// Teknisyen ekranlarının sentetik verisi; kişi ve plaka uydurmadır (NFR-12).

/** Teşhis'teki iş: teknisyen "Ek iş yok" diyebilir, bulgu ekleyebilir. */
export const JOB: JobOut = {
  id: 7,
  number: "2026-0001",
  status: "diagnosis",
  promised_at: "2026-10-22T14:30:00Z",
  late: false,
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  advisor_name: "Murat Kaya",
  findings: [],
  lines: [],
  history: [
    {
      from_status: null,
      to_status: "open",
      changed_at: "2026-10-22T07:00:00Z",
      staff_name: "Murat Kaya",
      reason: null,
    },
    {
      from_status: "open",
      to_status: "diagnosis",
      changed_at: "2026-10-22T07:30:00Z",
      staff_name: "Murat Kaya",
      reason: null,
    },
  ],
  transitions: ["in_progress"],
  findings_open: true,
  assignment_id: 1,
  timer_running_since: null,
  timer_seconds: 0,
};

/** Kırmızı bulgu: not ve iki fotoğrafla (KT-2 kural 2). */
export const URGENT: FindingOut = {
  id: 41,
  color: "urgent",
  note: "Ön balatalar 2 mm kaldı.",
  staff_name: "Hasan Usta",
  created_at: "2026-10-22T08:00:00Z",
  photo_ids: [51, 52],
};

/** Bulguya bağlı fiyatsız öneri: 1,5 saat işçilik. */
export const PROPOSED: JobLineOut = {
  id: 61,
  finding_id: 41,
  kind: "labor",
  description: "Fren diski değişimi",
  quantity_x100: 150,
  unit: "saat",
  approval_status: "proposed",
  done: false,
};

/** Sentetik kabul kaydı. */
export const JOB_RECORD: IntakeOut = {
  work_order_id: 7,
  number: "2026-0001",
  status: "diagnosis",
  opened_at: "2026-10-22T07:00:00Z",
  vehicle_id: 5,
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  owner_name: "Elif Örnek",
  km_in: 84300,
  km_reason: null,
  complaint: "Frenlerden ses geliyor.",
  handed_over_by: "Elif Örnek",
  handed_over_at: "2026-10-22T07:00:00Z",
  received_by: "Murat Kaya",
  photos: [{ id: 11, angle: "front" }],
};
