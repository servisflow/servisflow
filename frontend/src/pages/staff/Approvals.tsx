import { Copy, Link2, MessageCircle, Phone } from "lucide-react";
import { useId, useState } from "react";
import { useOutletContext } from "react-router";
import {
  recordPhoneDecision,
  requestApproval,
  showApprovalLink,
  type ApprovalRequestOut,
  type DecisionIn,
} from "../../api/approvals";
import { errorMessage } from "../../api/client";
import type { LineOut, WorkOrderOut } from "../../api/workorders";
import { Button } from "../../components/Button/Button";
import { Dialog } from "../../components/Dialog/Dialog";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { TextField } from "../../components/TextField/TextField";
import { Toast, ToastRegion } from "../../components/Toast/Toast";
import { APPROVAL_CHANNEL_LABELS, type Decision } from "../../labels";
import styles from "./OrderSummary.module.css";
import type { StaffContext } from "./StaffLayout";
import pageStyles from "./StaffPage.module.css";
import { formatDateTime, formatKurus } from "./workOrderFormat";
import historyStyles from "./WorkOrderPage.module.css";

// Onay istenebilen durumlar; Onay bekliyor'da istek aynı linki yeniden verir.
const REQUEST_STATUSES = new Set([
  "diagnosis",
  "in_progress",
  "awaiting_approval",
]);

type Prepared = Omit<ApprovalRequestOut, "work_order"> & { title: string };
const CLOSED_STATUSES = new Set(["delivered", "cancelled"]);
type Notice = { message: string; tone: "success" | "danger" };

const priceOf = (line: LineOut) =>
  line.amounts ? formatKurus(line.amounts.total_kurus) : "Fiyat yok";

/**
 * Özet kartındaki onay eylemleri (S5, S5b; UC-06 2, 3a). "Onay iste
 * (WhatsApp)" iş emrini Onay bekliyor'a geçirir ve hazır mesajı pencerede
 * gösterir; mesajı danışman kendi WhatsApp'ından gönderir, uygulama mesaj
 * göndermez (K2). Fiyatı girilmemiş kalem varken düğme kilitlidir (2a).
 * Onay bekliyor'da telefonla alınan karar da buradan yazılır. Onay
 * istenecek kalem yokken linki olan açık iş emrinde "Linki göster" güncel linki
 * verir; sunucu anahtarı değiştiyse link yenilenmiştir (ADR-011).
 */
export function ApprovalActions({
  detail,
  onChange,
}: {
  detail: WorkOrderOut;
  onChange: (detail: WorkOrderOut) => void;
}) {
  const { me } = useOutletContext<StaffContext>();
  const [prepared, setPrepared] = useState<Prepared>();
  const [phoneOpen, setPhoneOpen] = useState(false);
  const [notice, setNotice] = useState<Notice>();
  const proposed = detail.lines.filter(
    (line) => line.approval_status === "proposed",
  );
  const mode = me.permissions.includes("request_approval")
    ? approvalMode(detail, proposed.length)
    : undefined;
  return (
    <>
      {mode === "request" && (
        <RequestBlock
          detail={detail}
          onRequested={(result) => {
            onChange(result.work_order);
            setPrepared({ ...result, title: "Onay iste" });
          }}
          onPhone={() => setPhoneOpen(true)}
        />
      )}
      {mode === "link" && (
        <ShowLinkButton
          detail={detail}
          onShown={(result) => {
            onChange(result.work_order);
            setPrepared({ ...result, title: "Müşteri linki" });
          }}
        />
      )}
      {prepared && (
        <RequestDialog
          prepared={prepared}
          onClose={() => setPrepared(undefined)}
          onNotice={(next) => {
            setPrepared(undefined);
            setNotice(next);
          }}
        />
      )}
      {phoneOpen && (
        <PhoneDecisionDialog
          detail={detail}
          lines={proposed}
          onClose={() => setPhoneOpen(false)}
          onSaved={(next) => {
            onChange(next);
            setPhoneOpen(false);
            setNotice({
              message: "Telefon kararı kaydedildi.",
              tone: "success",
            });
          }}
        />
      )}
      <ToastRegion>
        {notice && (
          <Toast
            message={notice.message}
            tone={notice.tone}
            onClose={() => setNotice(undefined)}
          />
        )}
      </ToastRegion>
    </>
  );
}

/** Onay istenecek kalem varsa "Onay iste"; yoksa açık iş emrinde "Durum linki" (FR-29). */
function approvalMode(detail: WorkOrderOut, proposedCount: number) {
  if (proposedCount > 0 && REQUEST_STATUSES.has(detail.status)) {
    return "request";
  }
  if (!CLOSED_STATUSES.has(detail.status)) {
    return "link";
  }
  return undefined;
}

function RequestBlock({
  detail,
  onRequested,
  onPhone,
}: {
  detail: WorkOrderOut;
  onRequested: (result: ApprovalRequestOut) => void;
  onPhone: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const helpId = useId();
  const { unpriced } = detail.totals;

  async function ask() {
    setBusy(true);
    setError(undefined);
    try {
      onRequested(await requestApproval(detail.id));
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={styles.approval}>
      <Button
        size="lg"
        icon={MessageCircle}
        label="Onay iste (WhatsApp)"
        loading={busy}
        disabled={unpriced > 0}
        aria-describedby={helpId}
        onClick={ask}
      />
      <div id={helpId} className={styles.helper}>
        {unpriced > 0 && (
          <p className={styles.warning}>
            {`Fiyatı girilmemiş ${unpriced} kalem var. Önce fiyatları girin.`}
          </p>
        )}
        <p className={styles.helperText}>
          Müşteri, kalemleri fotoğraflarıyla görüp tek tek onaylar ya da
          erteler.
        </p>
      </div>
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
      {detail.status === "awaiting_approval" && (
        <Button
          variant="secondary"
          icon={Phone}
          label="Telefonla karar gir"
          onClick={onPhone}
        />
      )}
    </div>
  );
}

function ShowLinkButton({
  detail,
  onShown,
}: {
  detail: WorkOrderOut;
  onShown: (result: ApprovalRequestOut) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function show() {
    setBusy(true);
    setError(undefined);
    try {
      onShown(await showApprovalLink(detail.id));
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={styles.approval}>
      <Button
        variant="secondary"
        icon={Link2}
        label={detail.has_approval_link ? "Linki göster" : "Durum linki"}
        loading={busy}
        onClick={show}
      />
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
    </div>
  );
}

/**
 * Hazır mesaj penceresi. "WhatsApp'ta aç" mesajı yeni sekmede WhatsApp'a
 * taşır; göndermeyi danışman yapar. Link düz metindir: personelin tıklaması
 * müşterinin açılışı gibi kaydedilmesin (BR-11).
 */
function RequestDialog({
  prepared,
  onClose,
  onNotice,
}: {
  prepared: Prepared;
  onClose: () => void;
  onNotice: (notice: Notice) => void;
}) {
  async function copy() {
    try {
      await navigator.clipboard.writeText(prepared.message);
      onNotice({ message: "Mesaj metni kopyalandı.", tone: "success" });
    } catch {
      onNotice({
        message: "Metin kopyalanamadı. Metni seçip kendiniz kopyalayın.",
        tone: "danger",
      });
    }
  }
  return (
    <Dialog
      open
      title={prepared.title}
      onClose={onClose}
      footer={
        <>
          <Button
            variant="secondary"
            icon={Copy}
            label="Metni kopyala"
            onClick={copy}
          />
          <a
            href={prepared.whatsapp_url}
            target="_blank"
            rel="noopener noreferrer"
            className={`${pageStyles.linkButton} ${pageStyles.linkButtonPrimary}`}
            onClick={() =>
              onNotice({
                message:
                  "Onay mesajı WhatsApp'ta açıldı. Göndermeyi siz yapın.",
                tone: "success",
              })
            }
          >
            <MessageCircle className={pageStyles.linkIcon} aria-hidden />
            {"WhatsApp'ta aç"}
          </a>
        </>
      }
    >
      <div className={styles.dialogBody}>
        <p className={pageStyles.muted}>
          {"Mesajı WhatsApp'ta açın ya da kopyalayın; göndermeyi siz yapın."}
        </p>
        <p className={styles.message}>{prepared.message}</p>
        <p className={styles.linkLine}>
          <span className={pageStyles.muted}>Onay linki</span>
          <span className={styles.url}>{prepared.url}</span>
        </p>
      </div>
    </Dialog>
  );
}

type Choice = Decision | "none";
const CHOICES = [
  { value: "approved", label: "Onayla" },
  { value: "deferred", label: "Şimdilik değil" },
] as const;

/**
 * Telefonla karar (UC-06 3a): danışman her önerilen kalem için müşterinin
 * kararını ve kararı verenin adını yazar. Kayıt imzasızdır; kaydeden danışman
 * onay kaydında görünür (FR-13).
 */
function PhoneDecisionDialog({
  detail,
  lines,
  onClose,
  onSaved,
}: {
  detail: WorkOrderOut;
  lines: LineOut[];
  onClose: () => void;
  onSaved: (detail: WorkOrderOut) => void;
}) {
  const [choices, setChoices] = useState<Partial<Record<number, Decision>>>({});
  const [name, setName] = useState(detail.owner_name);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string>();
  const decisions: DecisionIn[] = lines.flatMap((line) => {
    const decision = choices[line.id];
    return decision ? [{ line_id: line.id, decision }] : [];
  });
  const ready = decisions.length === lines.length && name.trim() !== "";

  async function save() {
    setSaving(true);
    setError(undefined);
    try {
      onSaved(
        await recordPhoneDecision(detail.id, {
          decisions,
          approver_name: name.trim(),
          offer_round: detail.offer_round ?? 0,
        }),
      );
    } catch (failure) {
      setError(errorMessage(failure));
      setSaving(false);
    }
  }

  return (
    <Dialog
      open
      title="Telefonla karar gir"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={onClose} />
          <Button
            label="Kararları kaydet"
            loading={saving}
            disabled={!ready}
            onClick={save}
          />
        </>
      }
    >
      <div className={styles.dialogBody}>
        <p className={pageStyles.muted}>
          Müşterinin telefonda verdiği kararı her kalem için seçin.
        </p>
        {lines.map((line) => (
          <SegmentedControl<Choice>
            key={line.id}
            legend={`${line.description} · ${priceOf(line)}`}
            name={`phone-decision-${line.id}`}
            options={CHOICES}
            value={choices[line.id] ?? "none"}
            onChange={(value) =>
              value !== "none" &&
              setChoices((current) => ({ ...current, [line.id]: value }))
            }
            fullWidth
          />
        ))}
        <TextField
          label="Kararı veren"
          required
          maxLength={100}
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
        {!ready && (
          <p className={pageStyles.muted}>
            Kaydetmek için her kalemde bir karar seçin ve kararı verenin adını
            yazın.
          </p>
        )}
        {error && (
          <p role="alert" className={pageStyles.alert}>
            {error}
          </p>
        )}
      </div>
    </Dialog>
  );
}

/** Onay kayıtları (Geçmiş sekmesi): zaman, kanal, karar veren, onaylanan toplam (FR-13). */
export function ApprovalRecords({
  approvals,
}: {
  approvals: WorkOrderOut["approvals"];
}) {
  return (
    <section className={pageStyles.panel} aria-labelledby="approvals-title">
      <h2 id="approvals-title" className={pageStyles.sectionTitle}>
        Onay kayıtları
      </h2>
      {approvals.length === 0 ? (
        <p className={pageStyles.muted}>Henüz onay kaydı yok.</p>
      ) : (
        <ol className={historyStyles.history}>
          {approvals.map((record) => (
            <li key={record.id} className={historyStyles.historyItem}>
              <span className={historyStyles.historyTime}>
                {formatDateTime(record.decided_at)}
              </span>
              <span className={historyStyles.value}>
                {`${APPROVAL_CHANNEL_LABELS[record.channel]} · ${record.approver_name}`}
              </span>
              <span className={historyStyles.term}>
                {`Onaylanan: ${formatKurus(record.approved_total_kurus)}`}
              </span>
              <span className={historyStyles.term}>
                {record.signed
                  ? "İmzalı"
                  : `Kaydeden: ${record.recorded_by_name ?? "—"}`}
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
