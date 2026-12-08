import { useEffect, useState } from "react";
import { errorMessage } from "../../api/client";
import { fetchMyJobs, type JobCardOut } from "../../api/jobs";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import styles from "./BoardPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { WorkOrderCard } from "./WorkOrderCard";

type Loaded =
  | { kind: "loading" }
  | { kind: "loaded"; jobs: JobCardOut[] }
  | { kind: "failed"; message: string };

function useMyJobs(): Loaded {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading" });
  useEffect(() => {
    let active = true;
    fetchMyJobs().then(
      (jobs) => active && setLoaded({ kind: "loaded", jobs }),
      (error: unknown) =>
        active && setLoaded({ kind: "failed", message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, []);
  return loaded;
}

/**
 * İşlerim (S7): teknisyenin ilk ekranı (FR-09). Kendisine atanmış, kapanmamış
 * iş emirleri söz verilen zamana göre sıralıdır; sıralamayı sunucu yapar.
 * Başka teknisyenin işi listede yoktur. Gecikme metinle de yazılır (NFR-10).
 */
export function MyJobsPage() {
  const loaded = useMyJobs();
  const jobs = loaded.kind === "loaded" ? loaded.jobs : [];
  const late = jobs.filter((job) => job.late).length;
  return (
    <section className={pageStyles.panel} aria-labelledby="jobs-title">
      <div className={styles.header}>
        <h1 id="jobs-title" className={pageStyles.title}>
          İşlerim
        </h1>
        {loaded.kind === "loaded" && (
          <p className={pageStyles.muted}>
            {`${jobs.length} iş · ${late} gecikmede`}
          </p>
        )}
      </div>
      {loaded.kind === "failed" && (
        <p role="alert" className={pageStyles.alert}>
          {loaded.message}
        </p>
      )}
      {loaded.kind === "loading" && (
        <p className={pageStyles.muted}>İşler yükleniyor…</p>
      )}
      {loaded.kind === "loaded" && jobs.length === 0 && (
        <p className={pageStyles.muted}>Size atanmış açık iş yok.</p>
      )}
      {jobs.length > 0 && (
        <ul className={styles.cards} aria-label="İş listesi">
          {jobs.map((job) => (
            <li key={job.work_order_id}>
              <WorkOrderCard card={job} to={`/islerim/${job.work_order_id}`}>
                <StatusBadge status={job.status} />
              </WorkOrderCard>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
