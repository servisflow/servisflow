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

export const FINDING_LABELS = {
  ok: "Sorun yok",
  soon: "Yakında",
  urgent: "Hemen",
} as const;
export type FindingColor = keyof typeof FINDING_LABELS;

export const ROLE_LABELS = {
  manager: "Yönetici",
  advisor: "Danışman",
  technician: "Teknisyen",
} as const;
export type Role = keyof typeof ROLE_LABELS;
