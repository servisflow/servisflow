import { ArrowLeft, LayoutGrid, Lock } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate, useOutletContext, useParams } from "react-router";
import { errorMessage } from "../../api/client";
import { fetchIntake, photoUrl, type IntakeOut } from "../../api/intake";
import {
  changeStatus,
  fetchWorkOrder,
  type WorkOrderOut,
} from "../../api/workorders";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import {
  PHOTO_ANGLE_LABELS,
  STATUS_LABELS,
  type IntakeAngle,
} from "../../labels";
import { Findings } from "./Findings";
import { LineItems } from "./LineItems";
import type { StaffContext } from "./StaffLayout";
import pageStyles from "./StaffPage.module.css";
import { formatKm } from "./useVehicleCard";
import { formatDateTime } from "./workOrderFormat";
import styles from "./WorkOrderPage.module.css";
import { StatusActions, WorkOrderPlan } from "./WorkOrderPlan";

type Loaded =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; detail: WorkOrderOut; record: IntakeOut }
  | { kind: "failed"; id: string; message: string };

const CLOSED = new Set(["delivered", "cancelled"]);

/** Fotoğrafın adı; birden çok hasar fotoğrafı sırayla numaralanır. */
function photoLabels(photos: IntakeOut["photos"]) {
  const damage = photos.filter((photo) => photo.angle === "damage").length;
  let seen = 0;
  return photos.map((photo) => {
    const label = PHOTO_ANGLE_LABELS[photo.angle as IntakeAngle];
    if (photo.angle !== "damage" || damage < 2) {
      return label;
    }
    seen += 1;
    return `${label} ${seen}`;
  });
}

/**
 * İş emri detayı ve kabul belgesi; değişiklikten sonra detay yanıtla
 * yenilenir. Yanıt yalnız aynı iş emrine uygulanır: kullanıcı beklerken başka
 * iş emrine geçtiyse geç gelen yanıt açık olanın yerine geçmez.
 */
function useWorkOrder(id: string) {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  useEffect(() => {
    let active = true;
    Promise.all([fetchWorkOrder(id), fetchIntake(id)]).then(
      ([detail, record]) =>
        active && setLoaded({ kind: "loaded", id, detail, record }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id]);
  const apply = (detail: WorkOrderOut) =>
    setLoaded((current) =>
      current.kind === "loaded" && current.detail.id === detail.id
        ? { ...current, detail }
        : current,
    );
  const current: Loaded = loaded.id === id ? loaded : { kind: "loading", id };
  return { loaded: current, apply };
}

/**
 * İş emri detayı (S5; UC-04). Danışman teknisyen atar, söz verilen zamanı
 * girer, kalem ekler ve durumu değiştirir (FR-06, FR-07). Her geçiş zamanı ve
 * yapanıyla geçmişte görünür. Kabul belgesi salt okunurdur (BR-08). Fiyatlı
 * detayı yalnız yönetici ve danışman görür; teknisyen aynı bağlantıyla
 * fiyatsız iş ekranına gider (FR-09, FR-10).
 */
export function WorkOrderPage() {
  const { id = "" } = useParams();
  const { me } = useOutletContext<StaffContext>();
  if (!me.permissions.includes("manage_work_order")) {
    return <Navigate to={`/islerim/${id}`} replace />;
  }
  return <DeskWorkOrder id={id} />;
}

function DeskWorkOrder({ id }: { id: string }) {
  const { loaded, apply } = useWorkOrder(id);
  if (loaded.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {loaded.message}
      </p>
    );
  }
  if (loaded.kind === "loading") {
    return <p className={pageStyles.muted}>İş emri yükleniyor…</p>;
  }
  const { detail, record } = loaded;
  return (
    <>
      <WorkOrderHeader detail={detail} />
      {!CLOSED.has(detail.status) && (
        <WorkOrderPlan detail={detail} onChange={apply} />
      )}
      {detail.transitions.length > 0 && (
        <StatusActions
          status={detail.status}
          transitions={detail.transitions}
          onMove={async (to, reason) =>
            apply(await changeStatus(detail.id, { to_status: to, reason }))
          }
        />
      )}
      <Findings findings={detail.findings} lines={detail.lines} />
      <LineItems detail={detail} onChange={apply} />
      <StatusHistory history={detail.history} />
      <IntakeDocument record={record} />
    </>
  );
}

function WorkOrderHeader({ detail }: { detail: WorkOrderOut }) {
  const vehicle = [detail.brand, detail.model, detail.model_year]
    .filter(Boolean)
    .join(" ");
  return (
    <section className={pageStyles.panel} aria-labelledby="work-order-title">
      <div className={styles.header}>
        <LicensePlate
          plate={detail.plate}
          size="lg"
          region={detail.plate_foreign ? "foreign" : "tr"}
        />
        <div className={styles.headerText}>
          <div className={styles.titleRow}>
            <h1 id="work-order-title" className={styles.title}>
              {`İş emri ${detail.number}`}
            </h1>
            <StatusBadge status={detail.status} />
            {detail.late && <span className={styles.late}>Gecikti</span>}
          </div>
          <p className={styles.vehicleText}>
            {`${vehicle} · ${detail.owner_name}`}
          </p>
          <dl className={styles.factsInline}>
            <Fact term="Danışman" value={detail.advisor_name} />
            <Fact
              term="Teknisyen"
              value={detail.technician_name ?? "Atanmadı"}
            />
            <Fact
              term="Söz verilen teslim"
              value={
                detail.promised_at
                  ? `${formatDateTime(detail.promised_at)}${detail.late ? " · gecikti" : ""}`
                  : "Girilmedi"
              }
            />
            <Fact term="Açılış" value={formatDateTime(detail.opened_at)} />
            {detail.cancel_reason && (
              <Fact term="İptal gerekçesi" value={detail.cancel_reason} />
            )}
          </dl>
        </div>
        <div className={styles.headerLinks}>
          <Link to="/" className={pageStyles.linkButton}>
            <LayoutGrid className={pageStyles.linkIcon} aria-hidden />
            Atölye panosu
          </Link>
          <Link
            to={`/araclar/${detail.vehicle_id}`}
            className={pageStyles.linkButton}
          >
            <ArrowLeft className={pageStyles.linkIcon} aria-hidden />
            Araç kartı
          </Link>
        </div>
      </div>
    </section>
  );
}

/** Geçiş geçmişi, zaman sırasıyla; zamanı ve yapanı yazar (FR-07). */
export function StatusHistory({
  history,
}: {
  history: WorkOrderOut["history"];
}) {
  return (
    <section className={pageStyles.panel} aria-labelledby="history-title">
      <h2 id="history-title" className={pageStyles.sectionTitle}>
        Durum geçmişi
      </h2>
      <ol className={styles.history}>
        {history.map((entry, index) => (
          <li key={index} className={styles.historyItem}>
            <span className={styles.historyTime}>
              {formatDateTime(entry.changed_at)}
            </span>
            <span className={styles.value}>
              {entry.from_status
                ? `${STATUS_LABELS[entry.from_status]} → ${STATUS_LABELS[entry.to_status]}`
                : `${STATUS_LABELS[entry.to_status]} (iş emri açıldı)`}
            </span>
            <span className={styles.term}>{entry.staff_name ?? "Sistem"}</span>
            {entry.reason && (
              <span className={styles.term}>{`Gerekçe: ${entry.reason}`}</span>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

export function IntakeDocument({ record }: { record: IntakeOut }) {
  const labels = photoLabels(record.photos);
  return (
    <section className={pageStyles.panel} aria-labelledby="intake-title">
      <div className={styles.header}>
        <h2 id="intake-title" className={pageStyles.sectionTitle}>
          Kabul belgesi
        </h2>
        <span className={styles.locked}>
          <Lock className={pageStyles.linkIcon} aria-hidden />
          Kilitli
        </span>
      </div>
      <dl className={styles.facts}>
        <Fact term="Giriş km" value={formatKm(record.km_in)} />
        {record.km_reason && (
          <Fact term="Düşük km gerekçesi" value={record.km_reason} />
        )}
        <Fact term="Teslim eden" value={record.handed_over_by} />
        <Fact
          term="Teslim zamanı"
          value={formatDateTime(record.handed_over_at)}
        />
        <Fact term="Teslim alan" value={record.received_by} />
        <Fact term="Kabul beyanı" value="Onaylandı" />
      </dl>
      <div className={styles.block}>
        <h3 className={styles.subTitle}>Müşterinin şikâyeti</h3>
        <p className={styles.complaintText}>{record.complaint}</p>
      </div>
      <div className={styles.block}>
        <h3 className={styles.subTitle}>Fotoğraflar</h3>
        <ul className={styles.photos} aria-label="Kabul fotoğrafları">
          {record.photos.map((photo, index) => {
            const label = labels[index];
            return (
              <li key={photo.id} className={styles.photo}>
                <img
                  src={photoUrl(photo.id)}
                  alt={`${label} fotoğrafı`}
                  className={styles.image}
                />
                <span className={styles.caption}>{label}</span>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}

function Fact({ term, value }: { term: string; value: string }) {
  return (
    <div className={styles.fact}>
      <dt className={styles.term}>{term}</dt>
      <dd className={styles.value}>{value}</dd>
    </div>
  );
}
