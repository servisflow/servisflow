import { ArrowLeft, Lock } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { errorMessage } from "../../api/client";
import { fetchIntake, photoUrl, type IntakeOut } from "../../api/intake";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { PHOTO_ANGLE_LABELS, type IntakeAngle } from "../../labels";
import pageStyles from "./StaffPage.module.css";
import { formatKm } from "./useVehicleCard";
import styles from "./WorkOrderPage.module.css";

type Loaded =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; record: IntakeOut }
  | { kind: "failed"; id: string; message: string };

const DATE_TIME = new Intl.DateTimeFormat("tr-TR", {
  timeZone: "Europe/Istanbul",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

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

function useIntake(id: string): Loaded {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  useEffect(() => {
    let active = true;
    fetchIntake(id).then(
      (record) => active && setLoaded({ kind: "loaded", id, record }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id]);
  return loaded.id === id ? loaded : { kind: "loading", id };
}

/**
 * İş emri (S5'in başlığı) ve kilitli kabul belgesi (UC-03). Kabul belgesi salt
 * okunurdur; değiştiren bir eylem yoktur (BR-08). Kalemler, durum geçişleri ve
 * pano UC-04 ile gelir.
 */
export function WorkOrderPage() {
  const { id = "" } = useParams();
  const loaded = useIntake(id);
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
  const { record } = loaded;
  return (
    <>
      <WorkOrderHeader record={record} />
      <IntakeDocument record={record} />
    </>
  );
}

function WorkOrderHeader({ record }: { record: IntakeOut }) {
  const vehicle = [record.brand, record.model, record.model_year]
    .filter(Boolean)
    .join(" ");
  return (
    <section className={pageStyles.panel} aria-labelledby="work-order-title">
      <div className={styles.header}>
        <h1 id="work-order-title" className={pageStyles.title}>
          {`İş emri ${record.number}`}
        </h1>
        <StatusBadge status={record.status} />
      </div>
      <div className={styles.vehicle}>
        <LicensePlate
          plate={record.plate}
          region={record.plate_foreign ? "foreign" : "tr"}
        />
        <p className={styles.vehicleText}>
          {`${vehicle} · ${record.owner_name}`}
        </p>
      </div>
      <Link to={`/araclar/${record.vehicle_id}`} className={pageStyles.link}>
        <ArrowLeft className={pageStyles.linkIcon} aria-hidden />
        Araç kartı
      </Link>
    </section>
  );
}

function IntakeDocument({ record }: { record: IntakeOut }) {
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
          value={DATE_TIME.format(new Date(record.handed_over_at))}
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
        <ul className={styles.photos}>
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
