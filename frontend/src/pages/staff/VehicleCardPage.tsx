import {
  CalendarDays,
  ClipboardPlus,
  FileText,
  MessageCircle,
  Plus,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { errorMessage } from "../../api/client";
import {
  copyDeferredLine,
  type VehicleCard,
  type VehicleHistory,
} from "../../api/vehicles";
import { Button } from "../../components/Button/Button";
import { Tabs } from "../../components/Tabs/Tabs";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { Table, TableCell } from "../../components/Table/Table";
import { CUSTOMER_KIND_LABELS, LINE_KIND_LABELS } from "../../labels";
import pageStyles from "./StaffPage.module.css";
import { formatDate, formatKm, useVehicleCardState } from "./useVehicleCard";
import {
  KmHistory,
  OwnerHistory,
  PlateHistory,
  useVehicleHistory,
} from "./VehicleHistory";
import styles from "./VehicleCardPage.module.css";

/**
 * Araç kartı (S3, FR-15): araç bilgisi, sahibi, geçmiş iş emirleri (yeniden
 * eskiye) ve ertelenen kalemler ayrı listede. "Kabul başlat" kabul formunu
 * açar (UC-03); aracın açık iş emri varsa onun yerine açık iş emrine
 * bağlantı görünür (BR-08).
 */
export function VehicleCardPage() {
  const { id = "" } = useParams();
  const { loaded, reload } = useVehicleCardState(id);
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
        <CardTabs card={card} onChanged={reload} />
        <DeferredLines card={card} />
      </div>
    </>
  );
}

const TABS = [
  { id: "service", label: "Servis geçmişi" },
  { id: "plates", label: "Plaka geçmişi" },
  { id: "owners", label: "Sahiplik" },
  { id: "km", label: "Km geçmişi" },
] as const;
type CardTab = (typeof TABS)[number]["id"];

/** Kartın sekmeleri (Figma S3, FR-26). */
function CardTabs({
  card,
  onChanged,
}: {
  card: VehicleCard;
  onChanged: () => void;
}) {
  const [tab, setTab] = useState<CardTab>("service");
  const [version, setVersion] = useState(0);
  const { history, error, setHistory } = useVehicleHistory(
    String(card.id),
    version,
  );
  const changed = (next: VehicleHistory) => {
    setHistory(next);
    setVersion((n) => n + 1);
    onChanged();
  };
  const body = () => {
    if (tab === "service") return <WorkOrderHistory card={card} />;
    if (error) return <p role="alert">{error}</p>;
    if (!history) return <p className={pageStyles.muted}>Yükleniyor…</p>;
    if (tab === "plates") {
      return (
        <PlateHistory
          vehicleId={card.id}
          history={history}
          onChanged={changed}
        />
      );
    }
    if (tab === "owners") {
      return (
        <OwnerHistory
          vehicleId={card.id}
          history={history}
          onChanged={changed}
        />
      );
    }
    return <KmHistory history={history} />;
  };
  return (
    <div className={styles.history}>
      <Tabs label="Araç geçmişi" tabs={TABS} value={tab} onChange={setTab}>
        {body()}
      </Tabs>
    </div>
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
        <div className={styles.headerText}>
          <h1 id="vehicle-card-title" className={styles.title}>
            {title}
          </h1>
          <dl className={styles.facts}>
            <Fact term="Sahibi" value={owner.full_name} />
            <Fact term="Telefon" value={owner.phone} />
            <Fact
              term="Müşteri türü"
              value={CUSTOMER_KIND_LABELS[owner.kind]}
            />
            <Fact
              term="İletişim izni"
              value={owner.contact_consent ? "Var" : "Yok"}
            />
            <Fact term="Şasi numarası" value={card.vin ?? "Girilmedi"} />
            <Fact term="Renk" value={card.color ?? "Girilmedi"} />
            <Fact
              term="Son km"
              value={
                card.last_reading
                  ? `${formatKm(card.last_reading.km)} (${formatDate(card.last_reading.read_at)})`
                  : "Kayıt yok"
              }
            />
            <Fact term="Sonraki bakım" value={nextService(card)} />
          </dl>
        </div>
        <div className={styles.headerButtons}>
          <IntakeAction card={card} />
          <Link to="/randevular" className={pageStyles.linkButton}>
            <CalendarDays className={pageStyles.linkIcon} aria-hidden />
            Randevu
          </Link>
          <a
            className={pageStyles.linkButton}
            href={`https://wa.me/90${owner.phone.replace(/\D/g, "").replace(/^0/, "")}`}
            target="_blank"
            rel="noopener noreferrer"
          >
            <MessageCircle className={pageStyles.linkIcon} aria-hidden />
            Mesaj
          </a>
        </div>
      </div>
    </section>
  );
}

/** Son teslimde girilen sonraki bakım km'si ve tarihi (BR-26, FR-32). */
function nextService(card: VehicleCard) {
  const parts = [
    card.next_service_km !== null && formatKm(card.next_service_km),
    card.next_service_date !== null &&
      card.next_service_date.split("-").reverse().join("."),
  ].filter((part) => part !== false);
  return parts.length > 0 ? parts.join(" ya da ") : "Girilmedi";
}

/** Kabul başlatma; açık iş emri varken ikinci kabul açılmaz (BR-08). */
function IntakeAction({ card }: { card: VehicleCard }) {
  const open = card.open_work_order;
  if (open) {
    return (
      <div className={styles.headerAction}>
        <Link to={`/is-emirleri/${open.id}`} className={pageStyles.linkButton}>
          <FileText className={pageStyles.linkIcon} aria-hidden />
          Açık iş emrini aç
        </Link>
        <p className={styles.note}>
          {`Açık iş emri ${open.number} varken yeni kabul başlatılamaz.`}
        </p>
      </div>
    );
  }
  return (
    <div className={styles.headerAction}>
      <Link
        to={`/araclar/${card.id}/kabul`}
        className={`${pageStyles.linkButton} ${pageStyles.linkButtonPrimary}`}
      >
        <ClipboardPlus className={pageStyles.linkIcon} aria-hidden />
        Kabul başlat
      </Link>
    </div>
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
    <section aria-labelledby="history-title">
      <h2 id="history-title" className={styles.visuallyHidden}>
        Servis geçmişi
      </h2>
      {card.work_orders.length === 0 ? (
        <p className={pageStyles.muted}>Bu aracın servis kaydı yok.</p>
      ) : (
        <Table caption="Aracın iş emirleri" hideCaption>
          <thead>
            <tr>
              <TableCell kind="header">Tarih</TableCell>
              <TableCell kind="header">İş emri</TableCell>
              <TableCell kind="header" align="end">
                Km
              </TableCell>
              <TableCell kind="header">Şikâyet</TableCell>
              <TableCell kind="header">Durum</TableCell>
            </tr>
          </thead>
          <tbody>
            {card.work_orders.map((row) => (
              <tr key={row.id}>
                <TableCell>{formatDate(row.opened_at)}</TableCell>
                <TableCell>
                  <Link
                    to={`/is-emirleri/${row.id}`}
                    className={pageStyles.link}
                  >
                    {row.number}
                  </Link>
                </TableCell>
                <TableCell align="end">{formatKm(row.km_in)}</TableCell>
                <TableCell>{row.complaint}</TableCell>
                <TableCell>
                  <StatusBadge status={row.status} />
                </TableCell>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </section>
  );
}

function DeferredLines({ card }: { card: VehicleCard }) {
  const navigate = useNavigate();
  const [error, setError] = useState<string>();
  const copy = async (lineId: number) => {
    setError(undefined);
    try {
      const created = await copyDeferredLine(lineId);
      await navigate(`/is-emirleri/${created.id}`);
    } catch (failure) {
      setError(errorMessage(failure));
    }
  };
  return (
    <section className={pageStyles.panel} aria-labelledby="deferred-title">
      <h2 id="deferred-title" className={pageStyles.heading}>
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
              <Button
                variant="ghost"
                icon={Plus}
                label="Yeni teklife ekle"
                disabled={!card.open_work_order}
                onClick={() => void copy(line.id)}
              />
            </li>
          ))}
        </ul>
      )}
      {card.deferred_lines.length > 0 && !card.open_work_order && (
        <p className={pageStyles.muted}>
          Yeni teklife eklemek için önce kabul açın.
        </p>
      )}
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
    </section>
  );
}
