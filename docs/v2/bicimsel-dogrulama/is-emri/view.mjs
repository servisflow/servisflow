// Statechart görünümü: danışmanın ve araç sahibinin gördüğü durumlar ve eylemler.

const LABEL = {
  open: "Açık",
  diagnosis: "Teşhis",
  inprogress: "İşlemde",
  parts: "Parça bekliyor",
  ready: "Teslime hazır",
  delivered: "Teslim edildi",
  cancelled: "İptal",
};

const ITEM = {
  none: "kalem yok",
  proposed: "karar bekleniyor",
  approved: "kalem onaylandı",
  deferred: "kalem şimdilik değil",
};

export const title = "İş emri ve ek iş onayı (tasarım modeli)";

export const state = (v) =>
  v.status === "awaiting" ? `Onay bekliyor: ${ITEM[v.item]}` : LABEL[v.status];

export const group = (v) => {
  if (v.status === "open" || v.status === "diagnosis") return "Kabul ve teşhis";
  if (v.status === "awaiting") return "Müşteri onayı";
  if (v.status === "delivered" || v.status === "cancelled") return "Kapandı";
  return "Atölye";
};

export const colors = {
  "Kabul ve teşhis": "blue",
  "Müşteri onayı": "orange",
  Atölye: "teal",
  Kapandı: "tan",
};

const verb = (d) => (d === "approved" ? "Onayla" : "Şimdilik değil");

const writer = (from, to) =>
  from.pc.link === "read" && to.pc.link === "idle" ? "link" : "phone";

export const step = (action, from, to) => {
  switch (action) {
    case "AssignTechnician":
      return "danışman teknisyen atar";
    case "NoDiagnosis":
      return "danışman: teşhis gerekmiyor";
    case "NoExtraWork":
      return "teknisyen: ek iş yok";
    case "ProposeItem":
      return "teknisyen ek iş önerir";
    case "RequestApproval":
      return "danışman onay ister";
    case "Read":
      return "karar seçiliyor";
    case "Write": {
      const c = writer(from, to);
      const d = from.choice[c];
      return c === "link"
        ? `araç sahibi linkte ${verb(d)} der`
        : `danışman telefondaki kararı girer: ${verb(d)}`;
    }
    case "AllAnswered":
      return "kalemler yanıtlandı [en az 1 onay]";
    case "CancelAwaiting":
      return "danışman iptal eder [onaylı kalem yok]";
    case "PartsWait":
      return "parça yok";
    case "PartsArrive":
      return "parça geldi";
    case "WorkDone":
      return "teknisyen: işler bitti";
    case "Close":
      return "danışman kapatır [önerilen kalem yok]";
    case "CustomerQuits":
      return "müşteri vazgeçer";
    case "Done":
      return null;
    default:
      return action;
  }
};
