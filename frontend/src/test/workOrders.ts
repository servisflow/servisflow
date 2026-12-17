import type { LineOut, WorkOrderOut } from "../api/workorders";

// Testlerin sentetik iş emri verisi; kişi ve plaka uydurmadır (NFR-12).

const ZERO = { net_kurus: 0, vat_kurus: 0, total_kurus: 0 };

export const DETAIL: WorkOrderOut = {
  id: 7,
  number: "2026-0001",
  status: "open",
  opened_at: "2026-10-22T07:00:00Z",
  closed_at: null,
  cancel_reason: null,
  promised_at: null,
  late: false,
  vehicle_id: 5,
  plate: "34 ABC 123",
  plate_foreign: false,
  brand: "Fiat",
  model: "Egea",
  model_year: 2019,
  owner_name: "Elif Örnek",
  advisor_name: "Murat Kaya",
  technician_id: null,
  technician_name: null,
  findings: [],
  lines: [],
  totals: { approved: ZERO, proposed: ZERO, deferred: ZERO, unpriced: 0 },
  history: [
    {
      from_status: null,
      to_status: "open",
      changed_at: "2026-10-22T07:00:00Z",
      staff_name: "Murat Kaya",
      reason: null,
    },
  ],
  transitions: ["cancelled"],
  approvals: [],
  lines_open: true,
  offer_round: null,
  has_approval_link: false,
  defaults: { hourly_rate_try: 1500, vat_rate: 20 },
};

/** 1 × 2.400 TL parça, %20 KDV: 2.880,00 TL. */
export const PART_LINE: LineOut = {
  id: 31,
  finding_id: null,
  kind: "part",
  description: "Ön balata takımı",
  quantity_x100: 100,
  unit: "takım",
  unit_price_kurus: 240_000,
  vat_rate: 20,
  approval_status: "approved",
  approval_channel: "in_person",
  amounts: { net_kurus: 240_000, vat_kurus: 48_000, total_kurus: 288_000 },
};

/** 1,5 saat × 1.500 TL işçilik, %20 KDV: 2.700,00 TL. */
export const LABOR_LINE: LineOut = {
  id: 32,
  finding_id: null,
  kind: "labor",
  description: "Fren bakımı işçiliği",
  quantity_x100: 150,
  unit: "saat",
  unit_price_kurus: 150_000,
  vat_rate: 20,
  approval_status: "proposed",
  approval_channel: null,
  amounts: { net_kurus: 225_000, vat_kurus: 45_000, total_kurus: 270_000 },
};

/** Atanmış iş emri: Teşhis'te, teknisyen ve söz verilen zamanla. */
export const ASSIGNED: WorkOrderOut = {
  ...DETAIL,
  status: "diagnosis",
  technician_id: 9,
  technician_name: "Hasan Usta",
  promised_at: "2026-10-22T14:30:00Z",
  history: [
    ...DETAIL.history,
    {
      from_status: "open",
      to_status: "diagnosis",
      changed_at: "2026-10-22T07:30:00Z",
      staff_name: "Murat Kaya",
      reason: null,
    },
  ],
};
