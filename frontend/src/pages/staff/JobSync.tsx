import { Clock, Pause, Phone, Play, RotateCcw, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { fetchShopContact } from "../../api/approvals";
import type { JobLineOut, JobOut } from "../../api/jobs";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Chip } from "../../components/Chip/Chip";
import { Dialog } from "../../components/Dialog/Dialog";
import { syncManager } from "../../sync/manager";
import type { QueueItem } from "../../sync/queue";
import { clockOf } from "./appointmentDates";
import styles from "./JobSync.module.css";
import pageStyles from "./StaffPage.module.css";

const REASONS: Record<string, string> = {
  reassigned: "iş emri başka teknisyene atandı",
  status: "iş emrinin durumu izin vermiyor",
  rule: "kural",
};

/** S21: çevrimdışı bandı; ekrandaki durum son eşitlemedeki bilgidir. */
export function OfflineBanner({
  online,
  syncedAt,
}: {
  online: boolean;
  syncedAt: string | null;
}) {
  if (online) return null;
  const last = syncedAt ? `Son eşitleme ${clockOf(syncedAt)}. ` : "";
  return (
    <Banner tone="warning" title="Çevrimdışısınız">
      {`${last}Ekrandaki durum o anki bilgidir; danışman bu arada değiştirmiş olabilir. Yaptıklarınız telefonda saklanıyor; bağlantı gelince kendiliğinden gönderilir.`}
    </Banner>
  );
}

const pad = (n: number) => String(n).padStart(2, "0");
const duration = (seconds: number) =>
  `${pad(Math.floor(seconds / 3600))}:${pad(Math.floor((seconds % 3600) / 60))}`;

/** Bekleyen son sayaç öğesi telefonun görünümünü belirler. */
function localRunning(job: JobOut, items: QueueItem[]) {
  const timers = items
    .filter(
      (item) =>
        item.workOrderId === job.id &&
        item.state === "pending" &&
        item.kind.startsWith("timer"),
    )
    .sort((a, b) => a.order - b.order);
  const last = timers.at(-1);
  if (!last) return job.timer_running_since;
  return last.kind === "timer_start" ? last.clientTime : null;
}

/**
 * Çalışma süresi (FR-27, BR-24): başlat ve duraklat kuyruktan gider; telefon
 * sayar. Süre tutarı değiştirmez.
 */
export function TimerCard({
  job,
  items,
  allowed,
}: {
  job: JobOut;
  items: QueueItem[];
  allowed: boolean;
}) {
  const running = localRunning(job, items);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [running]);
  const serverRunning = job.timer_running_since
    ? (now - Date.parse(job.timer_running_since)) / 1000
    : 0;
  const base = job.timer_seconds - Math.max(0, serverRunning);
  const live = running ? (now - Date.parse(running)) / 1000 : 0;
  const shown = Math.max(0, Math.floor(base + live));
  const enqueue = (kind: "timer_start" | "timer_pause") =>
    void syncManager.enqueue({
      workOrderId: job.id,
      assignmentId: job.assignment_id,
      kind,
      label:
        kind === "timer_start"
          ? `Süre başlatıldı · ${clockOf(new Date())}`
          : `Süre duraklatıldı · ${clockOf(new Date())}`,
    });
  return (
    <section className={pageStyles.panel} aria-labelledby="timer-title">
      <div>
        <h2 id="timer-title" className={pageStyles.sectionTitle}>
          Çalışma süresi
        </h2>
        <p className={pageStyles.muted}>Telefonda sayıyor</p>
      </div>
      <div className={styles.timer}>
        <span className={styles.clock} data-running={Boolean(running)}>
          <Clock className={styles.icon} aria-hidden />
          {`${duration(shown)}${running ? " · çalışıyor" : ""}`}
        </span>
        {running ? (
          <Button
            variant="secondary"
            icon={Pause}
            label="Duraklat"
            onClick={() => enqueue("timer_pause")}
          />
        ) : (
          <Button
            variant="secondary"
            icon={Play}
            label="Başlat"
            disabled={!allowed}
            onClick={() => enqueue("timer_start")}
          />
        )}
      </div>
    </section>
  );
}

/** "Yapıldı" işareti (FR-27): onaylı kalemde, İşlemde ve Onay bekliyor'da. */
export function DoneMark({
  job,
  line,
  items,
}: {
  job: JobOut;
  line: JobLineOut;
  items: QueueItem[];
}) {
  const pending = items.some(
    (item) =>
      item.kind === "done" &&
      item.state === "pending" &&
      item.fields.line_id === String(line.id),
  );
  if (line.approval_status !== "approved") return null;
  if (line.done || pending) {
    return (
      <Chip
        label={line.done ? "Yapıldı" : "Yapıldı · bekliyor"}
        tone="success"
      />
    );
  }
  const allowed = ["in_progress", "awaiting_approval"].includes(job.status);
  return (
    <Button
      variant="ghost"
      label="Yapıldı işaretle"
      disabled={!allowed}
      onClick={() =>
        void syncManager.enqueue({
          workOrderId: job.id,
          assignmentId: job.assignment_id,
          kind: "done",
          label: `İş işaretlendi: ${line.description}`,
          fields: { line_id: String(line.id) },
        })
      }
    />
  );
}

/** S21c: gönderilmeyi bekleyenler; hiçbiri kendiliğinden silinmez. */
export function PendingList({ items }: { items: QueueItem[] }) {
  const pending = items
    .filter((item) => item.state === "pending")
    .sort((a, b) => a.order - b.order);
  if (pending.length === 0) return null;
  return (
    <section className={pageStyles.panel} aria-labelledby="pending-title">
      <div>
        <h2 id="pending-title" className={pageStyles.sectionTitle}>
          {`Gönderilmeyi bekleyen · ${pending.length}`}
        </h2>
        <p className={pageStyles.muted}>
          Sırayla gönderilir; hiçbiri kendiliğinden silinmez
        </p>
      </div>
      <ul className={styles.items}>
        {pending.map((item) => (
          <li key={item.key} className={styles.item}>
            <span>
              <strong>{item.label}</strong>
              <span className={pageStyles.muted}>
                {clockOf(item.clientTime)}
              </span>
            </span>
            <Chip label="Bekliyor" tone="warning" icon={Clock} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function ConfirmDiscard({
  item,
  onClose,
}: {
  item: QueueItem;
  onClose: () => void;
}) {
  return (
    <Dialog
      open
      title="Telefondan sil"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={onClose} />
          <Button
            variant="danger"
            label="Sil"
            onClick={() => {
              void syncManager.discard(item.key);
              onClose();
            }}
          />
        </>
      }
    >
      <p>
        {`"${item.label}" telefondan silinsin mi? Sunucuya gönderilmemiştir; silinince geri gelmez.`}
      </p>
    </Dialog>
  );
}

/**
 * S21e: sunucunun reddettiği öğeler nedeniyle kalır (KT-5). Danışmanı ara,
 * Yeniden dene (iş yenilenir, güncel atama yazılır, öğe sona alınır) ya da
 * onaylı Telefondan sil.
 */
export function RejectedList({
  items,
  onRetry,
}: {
  items: QueueItem[];
  onRetry: (item: QueueItem) => Promise<void>;
}) {
  const rejected = items.filter((item) => item.state === "rejected");
  const [phone, setPhone] = useState<string | null>(null);
  const [discarding, setDiscarding] = useState<QueueItem>();
  useEffect(() => {
    if (rejected.length === 0) return;
    fetchShopContact().then(
      (shop) => setPhone(shop.phone),
      () => setPhone(null),
    );
  }, [rejected.length]);
  if (rejected.length === 0) return null;
  return (
    <section className={pageStyles.panel} aria-labelledby="rejected-title">
      <Banner
        tone="danger"
        title={`${rejected.length} değişiklik gönderilemedi`}
      >
        Değişiklikler telefonda duruyor. Ne yapacağınızı seçin.
      </Banner>
      <h2 id="rejected-title" className={pageStyles.sectionTitle}>
        Gönderilemeyenler
      </h2>
      <ul className={styles.items}>
        {rejected.map((item) => (
          <li key={item.key} className={styles.rejected}>
            <div className={styles.item}>
              <span>
                <strong>{item.label}</strong>
                <span className={pageStyles.muted}>
                  {`Reddedildi: ${item.message || REASONS[item.reason ?? "rule"]}`}
                </span>
              </span>
              <Chip label="Gönderilemedi" tone="danger" />
            </div>
            <div className={pageStyles.actions}>
              {phone && (
                <a className={pageStyles.linkButton} href={`tel:0${phone}`}>
                  <Phone className={pageStyles.linkIcon} aria-hidden />
                  Danışmanı ara
                </a>
              )}
              <Button
                variant="secondary"
                icon={RotateCcw}
                label="Yeniden dene"
                onClick={() => void onRetry(item)}
              />
              <Button
                variant="ghost"
                icon={Trash2}
                label="Telefondan sil"
                onClick={() => setDiscarding(item)}
              />
            </div>
          </li>
        ))}
      </ul>
      <p className={pageStyles.muted}>
        Silmeden önce onay sorulur. Hiçbir kayıt kendiliğinden silinmez.
      </p>
      {discarding && (
        <ConfirmDiscard
          item={discarding}
          onClose={() => setDiscarding(undefined)}
        />
      )}
    </section>
  );
}
