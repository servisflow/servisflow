import { ClipboardPlus } from "lucide-react";
import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { errorMessage } from "../../api/client";
import { fetchVehicleCard, type VehicleCard } from "../../api/vehicles";
import { Button } from "../../components/Button/Button";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { CUSTOMER_KIND_LABELS, LINE_KIND_LABELS } from "../../labels";
import pageStyles from "./StaffPage.module.css";
import styles from "./VehicleCardPage.module.css";

type Loaded =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; card: VehicleCard }
  | { kind: "failed"; id: string; message: string };

const DATE = new Intl.DateTimeFormat("tr-TR", {
  timeZone: "Europe/Istanbul",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});
const NUMBER = new Intl.NumberFormat("tr-TR");
const INTAKE_PENDING = "Araç kabulü bir sonraki sürümde açılacak.";

export const formatDate = (iso: string) => DATE.format(new Date(iso));

function useVehicleCard(id: string): Loaded {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  useEffect(() => {
    let active = true;
    fetchVehicleCard(id).then(
      (card) => active && setLoaded({ kind: "loaded", id, card }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id]);
  // Başka bir araca geçilince eski kart gösterilmez.
  return loaded.id === id ? loaded : { kind: "loading", id };
}

/**
 * Araç kartı (S3, FR-15): araç bilgisi, sahibi, geçmiş iş emirleri (yeniden
 * eskiye) ve ertelenen kalemler ayrı listede. "Kabul başlat" UC-03 gelene kadar
 * kapalıdır ve nedeni düğmenin açıklamasıdır.
 */
export function VehicleCardPage() {
  const { id = "" } = useParams();
  const loaded = useVehicleCard(id);
  if (loaded.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {loaded.message}
      </p>
    );
  }
  if (loaded.kind === "loading") {
    return <p className={pageStyles.muted}>Araç kartı yükleniyor…</p>;
  }
  const { card } = loaded;
  return (
    <>
      <CardHeader card={card} />
      <div className={styles.columns}>
        <WorkOrderHistory card={card} />
        <DeferredLines card={card} />
      </div>
    </>
  );
}

function CardHeader({ card }: { card: VehicleCard }) {
  const title = [card.brand, card.model, card.model_year]
    .filter(Boolean)
    .join(" ");
  const owner = card.owner;
  return (
    <section className={pageStyles.panel} aria-labelledby="vehicle-card-title">
      <div className={styles.header}>
        <LicensePlate
          plate={card.plate}
          size="lg"
          region={card.plate_foreign ? "foreign" : "tr"}
        />
        <h1 id="vehicle-card-title" className={pageStyles.title}>
          {title}
        </h1>
        <div className={styles.headerAction}>
          <Button
            icon={ClipboardPlus}
            label="Kabul başlat"
            disabled
            aria-describedby="intake-pending"
          />
          <p id="intake-pending" className={styles.note}>
            {INTAKE_PENDING}
          </p>
        </div>
      </div>
      <dl className={styles.facts}>
        <Fact term="Sahibi" value={owner.full_name} />
        <Fact term="Telefon" value={owner.phone} />
        <Fact term="Müşteri türü" value={CUSTOMER_KIND_LABELS[owner.kind]} />
        <Fact
          term="İletişim izni"
          value={owner.contact_consent ? "Var" : "Yok"}
        />
        <Fact term="Şasi numarası" value={card.vin ?? "Girilmedi"} />
        <Fact term="Renk" value={card.color ?? "Girilmedi"} />
      </dl>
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

function WorkOrderHistory({ card }: { card: VehicleCard }) {
  return (
    <section className={pageStyles.panel} aria-labelledby="history-title">
      <h2 id="history-title" className={pageStyles.sectionTitle}>
        Servis geçmişi
      </h2>
      {card.work_orders.length === 0 ? (
        <p className={pageStyles.muted}>Bu aracın servis kaydı yok.</p>
      ) : (
        <div className={styles.tableScroll}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Tarih</th>
                <th scope="col">İş emri</th>
                <th scope="col">Km</th>
                <th scope="col">Şikâyet</th>
                <th scope="col">Durum</th>
              </tr>
            </thead>
            <tbody>
              {card.work_orders.map((row) => (
                <tr key={row.id}>
                  <td>{formatDate(row.opened_at)}</td>
                  <td>{row.number}</td>
                  <td>{NUMBER.format(row.km_in)} km</td>
                  <td>{row.complaint}</td>
                  <td>
                    <StatusBadge status={row.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function DeferredLines({ card }: { card: VehicleCard }) {
  return (
    <section className={pageStyles.panel} aria-labelledby="deferred-title">
      <h2 id="deferred-title" className={pageStyles.sectionTitle}>
        Ertelenen işler
      </h2>
      {card.deferred_lines.length === 0 ? (
        <p className={pageStyles.muted}>Ertelenen iş yok.</p>
      ) : (
        <ul className={styles.deferred}>
          {card.deferred_lines.map((line) => (
            <li key={line.id} className={styles.deferredItem}>
              <span className={styles.value}>{line.description}</span>
              <span className={pageStyles.muted}>
                {LINE_KIND_LABELS[line.kind]} · {line.work_order_number}
                {line.deferred_at &&
                  ` · Ertelendi: ${formatDate(line.deferred_at)}`}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
