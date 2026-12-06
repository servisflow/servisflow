import { ArrowLeft } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { errorMessage } from "../../api/client";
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

type Loaded =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; job: JobOut; record: IntakeOut }
  | { kind: "failed"; id: string; message: string };

/**
 * İş ve kabul belgesi; değişiklikten sonra iş yanıtla yenilenir. Yanıt yalnız
 * aynı işe uygulanır: kullanıcı beklerken başka işe geçtiyse geç gelen yanıt
 * açık işin yerine geçmez.
 */
function useJob(id: string) {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  useEffect(() => {
    let active = true;
    Promise.all([fetchJob(id), fetchIntake(id)]).then(
      ([job, record]) =>
        active && setLoaded({ kind: "loaded", id, job, record }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id]);
  const apply = (job: JobOut) =>
    setLoaded((current) =>
      current.kind === "loaded" && current.job.id === job.id
        ? { ...current, job }
        : current,
    );
  const current: Loaded = loaded.id === id ? loaded : { kind: "loading", id };
  return { loaded: current, apply };
}

/**
 * Teknisyenin iş detayı (A2) ve bulgu ekleme (S8; UC-05). Teknisyen şikâyeti
 * ve kabul fotoğraflarını görür, bulgu ekler, bulguya fiyatsız kalem önerir
 * ve kendi geçişlerini yapar: "Ek iş yok", "Parça bekliyor", "Parça geldi",
 * "İşler bitti" (FR-09, FR-10, BR-12). Ekranda fiyat yoktur.
 */
export function JobPage() {
  const { id = "" } = useParams();
  const { loaded, apply } = useJob(id);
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
  return (
    <>
      <JobHeader job={job} />
      {job.transitions.length > 0 && (
        <StatusActions
          status={job.status}
          transitions={job.transitions}
          onMove={async (to, reason) =>
            apply(await changeJobStatus(job.id, { to_status: to, reason }))
          }
        />
      )}
      <WorkLines lines={job.lines.filter((line) => line.finding_id === null)} />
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
    <section className={pageStyles.panel} aria-labelledby="job-title">
      <div className={styles.header}>
        <h1 id="job-title" className={pageStyles.title}>
          {`İş emri ${job.number}`}
        </h1>
        <StatusBadge status={job.status} />
        {job.late && <span className={styles.late}>Gecikti</span>}
      </div>
      <div className={styles.vehicle}>
        <LicensePlate
          plate={job.plate}
          region={job.plate_foreign ? "foreign" : "tr"}
        />
        <p className={styles.vehicleText}>{vehicle}</p>
      </div>
      <dl className={styles.facts}>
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
function WorkLines({ lines }: { lines: JobLineOut[] }) {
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
          </li>
        ))}
      </ul>
    </section>
  );
}
