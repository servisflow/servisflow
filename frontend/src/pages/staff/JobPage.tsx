import { ArrowLeft } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link, useOutletContext, useParams } from "react-router";
import { ApiError, errorMessage } from "../../api/client";
import { fetchIntake, type IntakeOut } from "../../api/intake";
import {
  changeJobStatus,
  fetchJob,
  type JobLineOut,
  type JobOut,
} from "../../api/jobs";
import { ApprovalBadge } from "../../components/ApprovalBadge/ApprovalBadge";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { LINE_KIND_LABELS } from "../../labels";
import { FindingForm, ProposeLine } from "./FindingForm";
import { Findings } from "./Findings";
import findingStyles from "./Findings.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDateTime, formatQuantity } from "./workOrderFormat";
import styles from "./WorkOrderPage.module.css";
import { IntakeDocument, StatusHistory } from "./WorkOrderPage";
import { StatusActions } from "./WorkOrderPlan";
import {
  cacheJob,
  readCachedJob,
  syncManager,
  useOnSaved,
  useSync,
} from "../../sync/manager";
import type { QueueItem } from "../../sync/queue";
import {
  DoneMark,
  OfflineBanner,
  PendingList,
  RejectedList,
  TimerCard,
} from "./JobSync";
import type { StaffContext } from "./StaffLayout";

// Sayacın başlatılabildiği durumlar (KT-5a); sunucu yeniden denetler.
const TIMER_STATUSES: string[] = [
  "diagnosis",
  "in_progress",
  "awaiting_approval",
];

type Loaded =
  | { kind: "loading"; id: string }
  | {
      kind: "loaded";
      id: string;
      job: JobOut;
      record: IntakeOut;
      syncedAt: string;
    }
  | { kind: "failed"; id: string; message: string };

type Cached = { job: JobOut; record: IntakeOut; syncedAt: string };

/**
 * İş ve kabul belgesi; değişiklikten sonra iş yanıtla yenilenir. Yanıt yalnız
 * aynı işe uygulanır: kullanıcı beklerken başka işe geçtiyse geç gelen yanıt
 * açık işin yerine geçmez.
 */
function useJob(id: string) {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    const show = (value: Cached) =>
      active && setLoaded({ kind: "loaded", id, ...value });
    const fail = (error: unknown) =>
      active && setLoaded({ kind: "failed", id, message: errorMessage(error) });
    Promise.all([fetchJob(id), fetchIntake(id)]).then(
      ([job, record]) => {
        const value = { job, record, syncedAt: new Date().toISOString() };
        void cacheJob(id, value);
        show(value);
      },
      // Çevrimdışıyken son görülen iş açılır (S21, BR-23).
      (error: unknown) =>
        error instanceof ApiError && error.status === 0
          ? readCachedJob<Cached>(id).then(
              (cached) => (cached ? show(cached) : fail(error)),
              () => fail(error),
            )
          : fail(error),
    );
    return () => {
      active = false;
    };
  }, [id, version]);
  const apply = (job: JobOut) =>
    setLoaded((current) =>
      current.kind === "loaded" && current.job.id === job.id
        ? { ...current, job }
        : current,
    );
  const current: Loaded = loaded.id === id ? loaded : { kind: "loading", id };
  return { loaded: current, apply, reload: () => setVersion((n) => n + 1) };
}

/**
 * Teknisyenin iş detayı (A2) ve bulgu ekleme (S8; UC-05). Teknisyen şikâyeti
 * ve kabul fotoğraflarını görür, bulgu ekler, bulguya fiyatsız kalem önerir
 * ve kendi geçişlerini yapar: "Ek iş yok", "Parça bekliyor", "Parça geldi",
 * "İşler bitti" (FR-09, FR-10, BR-12). Ekranda fiyat yoktur.
 */
export function JobPage() {
  const { id = "" } = useParams();
  const { me } = useOutletContext<StaffContext>();
  const { loaded, apply, reload } = useJob(id);
  const sync = useSync(me.id);
  useOnSaved(Number(id), reload);
  if (loaded.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {loaded.message}
      </p>
    );
  }
  if (loaded.kind === "loading") {
    return <p className={pageStyles.muted}>İş yükleniyor…</p>;
  }
  const { job, record } = loaded;
  const titles = new Map(job.findings.map((f, i) => [f.id, `Bulgu ${i + 1}`]));
  const items = sync.items.filter((item) => item.workOrderId === job.id);
  const retry = async (item: QueueItem) => {
    // "Yeniden dene": iş yenilenir, güncel atama yazılır, öğe sona alınır.
    const fresh = await fetchJob(job.id).catch(() => job);
    apply(fresh);
    await syncManager.retry(item.key, fresh.assignment_id);
  };
  return (
    <>
      <OfflineBanner
        online={sync.online}
        syncedAt={sync.lastSync ?? loaded.syncedAt}
      />
      <JobHeader job={job} />
      <RejectedList items={items} onRetry={retry} />
      {job.transitions.length > 0 && (
        <StatusActions
          status={job.status}
          transitions={job.transitions}
          offline={!sync.online}
          onMove={async (to, reason) =>
            apply(await changeJobStatus(job.id, { to_status: to, reason }))
          }
        />
      )}
      <TimerCard
        job={job}
        items={items}
        allowed={TIMER_STATUSES.includes(job.status)}
      />
      <PendingList items={items} />
      <WorkLines
        lines={job.lines.filter((line) => line.finding_id === null)}
        action={(line) => <DoneMark job={job} line={line} items={items} />}
      />
      <Findings
        findings={job.findings}
        lines={job.lines}
        action={
          job.findings_open
            ? (finding) => (
                <ProposeLine
                  finding={finding}
                  title={titles.get(finding.id) ?? ""}
                  onSaved={apply}
                />
              )
            : undefined
        }
      />
      {job.findings_open && <FindingForm job={job} onSaved={apply} />}
      <IntakeDocument record={record} />
      <StatusHistory history={job.history} />
    </>
  );
}

function JobHeader({ job }: { job: JobOut }) {
  const vehicle = [job.brand, job.model, job.model_year]
    .filter(Boolean)
    .join(" ");
  return (
    <section className={styles.jobHeader} aria-labelledby="job-title">
      <LicensePlate
        plate={job.plate}
        size="lg"
        region={job.plate_foreign ? "foreign" : "tr"}
      />
      <div className={styles.titleRow}>
        <h1 id="job-title" className={styles.jobTitle}>
          {`İş emri ${job.number}`}
        </h1>
        <StatusBadge status={job.status} />
        {job.late && <span className={styles.late}>Gecikti</span>}
      </div>
      <p className={styles.vehicleText}>{vehicle}</p>
      <dl className={styles.factsInline}>
        <div className={styles.fact}>
          <dt className={styles.term}>Danışman</dt>
          <dd className={styles.value}>{job.advisor_name}</dd>
        </div>
        <div className={styles.fact}>
          <dt className={styles.term}>Söz verilen teslim</dt>
          <dd className={styles.value}>
            {job.promised_at
              ? `${formatDateTime(job.promised_at)}${job.late ? " · gecikti" : ""}`
              : "Girilmedi"}
          </dd>
        </div>
      </dl>
      <div className={pageStyles.links}>
        <Link to="/" className={pageStyles.link}>
          <ArrowLeft className={pageStyles.linkIcon} aria-hidden />
          İşlerim
        </Link>
      </div>
    </section>
  );
}

/** Danışmanın eklediği kalemler: yapılacak işler, fiyatsız (FR-10). */
function WorkLines({
  lines,
  action,
}: {
  lines: JobLineOut[];
  action: (line: JobLineOut) => ReactNode;
}) {
  if (lines.length === 0) {
    return null;
  }
  return (
    <section className={pageStyles.panel} aria-labelledby="work-lines-title">
      <h2 id="work-lines-title" className={pageStyles.sectionTitle}>
        İş emrindeki kalemler
      </h2>
      <ul className={findingStyles.lines} aria-label="İş emrindeki kalemler">
        {lines.map((line) => (
          <li key={line.id} className={findingStyles.line}>
            <span className={findingStyles.lineText}>
              <span className={findingStyles.description}>
                {line.description}
              </span>
              <span className={pageStyles.muted}>
                {`${LINE_KIND_LABELS[line.kind]} · ${formatQuantity(line.quantity_x100)} ${line.unit}`}
              </span>
            </span>
            <ApprovalBadge status={line.approval_status} />
            {action(line)}
          </li>
        ))}
      </ul>
    </section>
  );
}
