import { Plus, Search, Tv, Wrench } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchBoard,
  type BoardCardOut,
  type BoardOut,
} from "../../api/workorders";
import { Button } from "../../components/Button/Button";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { Select } from "../../components/Select/Select";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { TextField } from "../../components/TextField/TextField";
import { clockOf } from "./appointmentDates";
import { matches, type BoardFilters, type DateFilter } from "./boardFilter";
import { PAYMENT_STATUS } from "./PaymentCard";
import { formatKurus } from "./workOrderFormat";
import styles from "./BoardPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { WorkOrderCard } from "./WorkOrderCard";

type Loaded =
  | { kind: "loading" }
  | { kind: "loaded"; board: BoardOut }
  | { kind: "failed"; message: string };

function useBoard(): Loaded {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading" });
  useEffect(() => {
    let active = true;
    fetchBoard().then(
      (board) => active && setLoaded({ kind: "loaded", board }),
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
 * Atölye panosu (S1): yönetici ve danışmanın ilk ekranı (FR-01, FR-08).
 * Kapanmamış iş emirleri durum kolonlarındadır. Söz verilen zamanı geçen
 * kart "gecikti" metniyle de yazılır; renk tek bilgi kaynağı değildir (BR-15,
 * NFR-10).
 */
export function BoardPage({ openSearch }: { openSearch: () => void }) {
  const loaded = useBoard();
  const [filters, setFilters] = useState<BoardFilters>({
    plate: "",
    technician: "",
    date: "all",
  });
  const now = new Date();
  const allCards =
    loaded.kind === "loaded"
      ? loaded.board.columns.flatMap((column) => column.cards)
      : [];
  const cards = allCards.filter((card) => matches(card, filters, now));
  const late = cards.filter((card) => card.late).length;
  const visible = (list: BoardCardOut[]) =>
    list.filter((card) => matches(card, filters, now));
  return (
    <section className={pageStyles.body} aria-labelledby="board-title">
      <h1 id="board-title" className={pageStyles.pageTitle}>
        Atölye panosu
      </h1>
      <div className={pageStyles.toolbar}>
        <Button
          icon={Search}
          label="Araç ara"
          variant="secondary"
          onClick={openSearch}
        />
        <Link to="/araclar/yeni" className={pageStyles.linkButton}>
          <Plus className={pageStyles.linkIcon} aria-hidden />
          Yeni araç kaydı
        </Link>
        {loaded.kind === "loaded" && (
          <p className={pageStyles.summary}>
            {`${cards.length} açık iş · ${late} gecikmede`}
          </p>
        )}
        <Link to="/pano/tv" className={pageStyles.linkButton}>
          <Tv className={pageStyles.linkIcon} aria-hidden />
          TV modu
        </Link>
      </div>
      <BoardFilterBar
        filters={filters}
        technicians={technicianNames(allCards)}
        onChange={(change) =>
          setFilters((current) => ({ ...current, ...change }))
        }
      />
      {loaded.kind === "failed" && (
        <p role="alert" className={pageStyles.alert}>
          {loaded.message}
        </p>
      )}
      {loaded.kind === "loading" && (
        <p className={pageStyles.muted}>Pano yükleniyor…</p>
      )}
      {loaded.kind === "loaded" && (
        <div className={styles.columns}>
          {loaded.board.columns.map((column) => (
            <section
              key={column.status}
              className={styles.column}
              aria-labelledby={`column-${column.status}`}
            >
              <h2 id={`column-${column.status}`} className={styles.columnTitle}>
                <StatusBadge status={column.status} />
                <span className={styles.count}>
                  {visible(column.cards).length}
                </span>
              </h2>
              {visible(column.cards).length === 0 ? (
                <p className={styles.empty}>İş yok</p>
              ) : (
                <ul className={styles.cards}>
                  {visible(column.cards).map((card) => (
                    <li key={card.work_order_id}>
                      <BoardCard card={card} />
                    </li>
                  ))}
                </ul>
              )}
            </section>
          ))}
        </div>
      )}
    </section>
  );
}

/** Kartın alt satırı: link durumu, onay bekleyen kalem ya da ödeme (FR-24). */
function cardState(card: BoardCardOut) {
  if (card.link_opened_at) {
    return `Link açıldı ${clockOf(card.link_opened_at)}`;
  }
  if (card.proposed_count > 0 && card.link_sent) return "Link gönderildi";
  if (card.approved_total_kurus === 0) return "Teklif yok";
  return PAYMENT_STATUS[card.payment_status].label;
}

function BoardCard({ card }: { card: BoardCardOut }) {
  return (
    <WorkOrderCard card={card} to={`/is-emirleri/${card.work_order_id}`}>
      <span className={styles.meta}>{card.customer_name}</span>
      <span className={styles.meta}>
        <Wrench className={styles.icon} aria-hidden />
        {card.proposed_count > 0
          ? `${card.proposed_count} kalem onay bekliyor`
          : card.technician_name
            ? `Usta: ${card.technician_name}`
            : "Usta atanmadı"}
      </span>
      <span className={styles.money}>
        <strong>
          {card.approved_total_kurus > 0
            ? formatKurus(card.approved_total_kurus)
            : "—"}
        </strong>
        <span>{cardState(card)}</span>
      </span>
    </WorkOrderCard>
  );
}

const technicianNames = (cards: BoardCardOut[]) =>
  [...new Set(cards.flatMap((card) => card.technician_name ?? []))].sort(
    (a, b) => a.localeCompare(b, "tr"),
  );

const DATE_OPTIONS = [
  { value: "all", label: "Tümü" },
  { value: "today", label: "Bugün" },
  { value: "week", label: "Bu hafta" },
] as const;

/** Plaka, usta ve gün süzgeci (Figma S1); süzgeç ekranda uygulanır. */
function BoardFilterBar({
  filters,
  technicians,
  onChange,
}: {
  filters: BoardFilters;
  technicians: string[];
  onChange: (change: Partial<BoardFilters>) => void;
}) {
  return (
    <div className={styles.filters}>
      <TextField
        label="Plaka ile filtrele"
        type="search"
        leadingIcon={Search}
        value={filters.plate}
        onChange={(event) => onChange({ plate: event.target.value })}
      />
      <Select
        label="Usta"
        options={[
          { value: "", label: "Tümü" },
          ...technicians.map((name) => ({ value: name, label: name })),
          { value: "-", label: "Atanmamış" },
        ]}
        value={filters.technician}
        onChange={(event) => onChange({ technician: event.target.value })}
      />
      <SegmentedControl<DateFilter>
        legend="Söz verilen gün"
        name="board-date"
        options={DATE_OPTIONS}
        value={filters.date}
        onChange={(date) => onChange({ date })}
      />
    </div>
  );
}
