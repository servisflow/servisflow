import type { components } from "./api/schema";

// Ekranda görünen Türkçe adlar gereksinimlerdeki adlarla aynıdır (ADR-015).
// Anahtarlar arka ucun kod değerleridir; tasarım sistemindeki değerin alt çizgili hâli.

export const STATUS_LABELS = {
  open: "Açık",
  diagnosis: "Teşhis",
  awaiting_approval: "Onay bekliyor",
  in_progress: "İşlemde",
  awaiting_parts: "Parça bekliyor",
  ready: "Teslime hazır",
  delivered: "Teslim edildi",
  cancelled: "İptal",
} as const;
export type Status = keyof typeof STATUS_LABELS;

// Tasarım sistemindeki "declined" MVP'de kullanılmaz (veri-semasi.md).
export const APPROVAL_LABELS = {
  proposed: "Önerildi",
  approved: "Onaylandı",
  deferred: "Ertelendi",
} as const;
export type ApprovalStatus = keyof typeof APPROVAL_LABELS;
/** Ek iş için verilen karar: Onayla ya da Şimdilik değil (FR-12). */
export type Decision = Exclude<ApprovalStatus, "proposed">;

// Onayın geldiği kanal (FR-12, FR-13).
export const APPROVAL_CHANNEL_LABELS: Record<
  components["schemas"]["ApprovalChannel"],
  string
> = {
  in_person: "Yüz yüze",
  link: "Link",
  phone: "Telefon",
};

// Bulgu rengi ve anlamı (BR-13); renk her yerde anlamıyla birlikte yazılır.
export const FINDING_COLOR_LABELS = {
  ok: "Yeşil",
  soon: "Sarı",
  urgent: "Kırmızı",
} as const;
export type FindingColor = keyof typeof FINDING_COLOR_LABELS;
export const FINDING_LABELS: Record<FindingColor, string> = {
  ok: "sorun yok",
  soon: "yakında",
  urgent: "hemen",
};
export const findingLabel = (color: FindingColor) =>
  `${FINDING_COLOR_LABELS[color]} · ${FINDING_LABELS[color]}`;

// Rol API'de var; tür OpenAPI'den gelir, arka uçta değişen bir rol burada tür hatası olur (ADR-018).
export type Role = components["schemas"]["MeOut"]["role"];
export const ROLE_LABELS: Record<Role, string> = {
  manager: "Servis sahibi",
  advisor: "Danışman",
  technician: "Teknisyen",
};

type Schemas = components["schemas"];

// Aramada aracın listelenme nedeni (FR-03).
export const MATCH_REASON_LABELS: Record<
  Schemas["SearchHitOut"]["reasons"][number],
  string
> = {
  plate: "plaka",
  vin: "şasi",
  phone: "telefon",
  name: "müşteri adı",
};

// Müşteri türü (BR-07).
export const CUSTOMER_KIND_LABELS: Record<
  Schemas["CustomerOut"]["kind"],
  string
> = {
  person: "Kişi",
  company: "Şirket",
};

export const LINE_KIND_LABELS: Record<
  Schemas["DeferredLineOut"]["kind"],
  string
> = {
  labor: "İşçilik",
  part: "Parça",
};

// Kabul fotoğrafının açısı (BR-08); bulgu fotoğrafı kabul belgesinde yer almaz.
export type IntakeAngle = Exclude<Schemas["PhotoOut"]["angle"], "finding">;
export const PHOTO_ANGLE_LABELS: Record<IntakeAngle, string> = {
  front: "Ön",
  rear: "Arka",
  left: "Sol",
  right: "Sağ",
  damage: "Hasar",
};
