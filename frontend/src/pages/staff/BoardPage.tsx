import { Clock, Plus, Search, Wrench } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchBoard,
  type BoardCardOut,
  type BoardOut,
} from "../../api/workorders";
import { Button } from "../../components/Button/Button";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import styles from "./BoardPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDateTime } from "./workOrderFormat";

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
  const cards =
    loaded.kind === "loaded"
      ? loaded.board.columns.flatMap((column) => column.cards)
      : [];
  const late = cards.filter((card) => card.late).length;
  return (
    <section className={pageStyles.panel} aria-labelledby="board-title">
      <div className={styles.header}>
        <h1 id="board-title" className={pageStyles.title}>
          Atölye panosu
        </h1>
        {loaded.kind === "loaded" && (
          <p className={pageStyles.muted}>
            {`${cards.length} açık iş · ${late} gecikmede`}
          </p>
        )}
      </div>
      <div className={pageStyles.actions}>
        <Button icon={Search} label="Araç ara" onClick={openSearch} />
        <Link to="/araclar/yeni" className={pageStyles.linkButton}>
          <Plus className={pageStyles.linkIcon} aria-hidden />
          Yeni araç kaydı
        </Link>
      </div>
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
                <span className={styles.count}>{column.cards.length}</span>
              </h2>
              {column.cards.length === 0 ? (
                <p className={styles.empty}>İş yok</p>
              ) : (
                <ul className={styles.cards}>
                  {column.cards.map((card) => (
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

/**
 * Kartın tamamı tıklanır, ama bağlantının adı yalnız iş emri numarasıdır
 * (görünen metinle aynı ad, WCAG 2.5.3). Plaka, araç, teknisyen ve zaman
 * bağlantının açıklamasıdır; "gecikti" de orada okunur.
 */
function BoardCard({ card }: { card: BoardCardOut }) {
  const vehicle = [card.brand, card.model, card.model_year]
    .filter(Boolean)
    .join(" ");
  const details = `card-${card.work_order_id}-details`;
  return (
    <div className={styles.card} data-late={card.late || undefined}>
      <LicensePlate
        plate={card.plate}
        region={card.plate_foreign ? "foreign" : "tr"}
      />
      <span className={styles.vehicle}>{vehicle}</span>
      <Link
        to={`/is-emirleri/${card.work_order_id}`}
        className={styles.cardLink}
        aria-describedby={details}
      >
        {`İş emri ${card.number}`}
      </Link>
      <span id={details} className={styles.details}>
        <span className={styles.visuallyHidden}>
          {`${card.plate}, ${vehicle}.`}
        </span>
        <span className={styles.meta}>
          <Wrench className={styles.icon} aria-hidden />
          {card.technician_name ?? "Teknisyen atanmadı"}
        </span>
        <span className={card.late ? styles.late : styles.meta}>
          <Clock className={styles.icon} aria-hidden />
          {card.promised_at
            ? `Söz: ${formatDateTime(card.promised_at)}`
            : "Söz verilen zaman yok"}
          {card.late && " · gecikti"}
        </span>
      </span>
    </div>
  );
}
