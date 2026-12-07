import { Plus, Search, Wrench } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchBoard,
  type BoardCardOut,
  type BoardOut,
} from "../../api/workorders";
import { Button } from "../../components/Button/Button";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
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
  const cards =
    loaded.kind === "loaded"
      ? loaded.board.columns.flatMap((column) => column.cards)
      : [];
  const late = cards.filter((card) => card.late).length;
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

function BoardCard({ card }: { card: BoardCardOut }) {
  return (
    <WorkOrderCard card={card} to={`/is-emirleri/${card.work_order_id}`}>
      <span className={styles.meta}>
        <Wrench className={styles.icon} aria-hidden />
        {card.technician_name ?? "Teknisyen atanmadı"}
      </span>
    </WorkOrderCard>
  );
}
