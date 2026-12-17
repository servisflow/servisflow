import { Clock, Wrench } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ApiError, errorMessage } from "../../api/client";
import {
  fetchWorkshopBoard,
  type WorkshopBoardOut,
  type WorkshopCardOut,
} from "../../api/workorders";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { clockOf } from "./appointmentDates";
import styles from "./BoardPage.module.css";
import tvStyles from "./WorkshopBoard.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDateTime } from "./workOrderFormat";

type Loaded =
  | { kind: "loading" }
  | { kind: "loaded"; board: WorkshopBoardOut; at: Date }
  | { kind: "failed"; message: string; signedOut: boolean };

/** Fiyatsız pano; `refreshMs` verilirse kendiliğinden yenilenir (TV modu). */
function useWorkshopBoard(refreshMs?: number): Loaded {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading" });
  useEffect(() => {
    let active = true;
    const load = () =>
      fetchWorkshopBoard().then(
        (board) =>
          active && setLoaded({ kind: "loaded", board, at: new Date() }),
        (error: unknown) =>
          active &&
          setLoaded({
            kind: "failed",
            message: errorMessage(error),
            signedOut: error instanceof ApiError && error.status === 401,
          }),
      );
    void load();
    const timer = refreshMs ? setInterval(load, refreshMs) : undefined;
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [refreshMs]);
  return loaded;
}

/** Fiyatsız kart: tutar, ödeme ve müşteri yok. Teknisyenin kendi işi açılır. */
function WorkshopCard({
  card,
  linked,
}: {
  card: WorkshopCardOut;
  linked: boolean;
}) {
  const vehicle = [card.brand, card.model, card.model_year]
    .filter(Boolean)
    .join(" ");
  return (
    <div className={styles.card} data-late={card.late || undefined}>
      <LicensePlate
        plate={card.plate}
        region={card.plate_foreign ? "foreign" : "tr"}
      />
      <span className={styles.vehicle}>{vehicle}</span>
      <span className={card.late ? styles.late : styles.time}>
        <Clock className={styles.icon} aria-hidden />
        {card.promised_at
          ? `Söz: ${formatDateTime(card.promised_at)}`
          : "Söz verilen zaman yok"}
        {card.late && " · gecikti"}
      </span>
      <span className={styles.meta}>
        <Wrench className={styles.icon} aria-hidden />
        {card.technician_name
          ? `Usta: ${card.technician_name}`
          : "Usta atanmadı"}
      </span>
      {linked ? (
        <Link to={`/islerim/${card.work_order_id}`} className={styles.cardLink}>
          {`İş emri ${card.number}`}
        </Link>
      ) : (
        <span className={pageStyles.muted}>{`İş emri ${card.number}`}</span>
      )}
    </div>
  );
}

function Columns({
  board,
  linkMine,
}: {
  board: WorkshopBoardOut;
  linkMine: boolean;
}) {
  return (
    <div className={styles.columns}>
      {board.columns.map((column) => (
        <section
          key={column.status}
          className={styles.column}
          aria-labelledby={`workshop-${column.status}`}
        >
          <h2 id={`workshop-${column.status}`} className={styles.columnTitle}>
            <StatusBadge status={column.status} />
            <span className={styles.count}>{column.cards.length}</span>
          </h2>
          {column.cards.length === 0 ? (
            <p className={styles.empty}>İş yok</p>
          ) : (
            <ul className={styles.cards}>
              {column.cards.map((card) => (
                <li key={card.work_order_id}>
                  <WorkshopCard card={card} linked={linkMine && card.mine} />
                </li>
              ))}
            </ul>
          )}
        </section>
      ))}
    </div>
  );
}

const summary = (board: WorkshopBoardOut) => {
  const cards = board.columns.flatMap((column) => column.cards);
  return `${cards.length} açık iş · ${cards.filter((c) => c.late).length} gecikmede`;
};

/**
 * Teknisyenin panosu (FR-08; kullanıcı kararı 07.12.2026): salt okunur ve
 * fiyatsız. Teknisyen yalnız kendi işini açar.
 */
export function TechnicianBoardPage() {
  const loaded = useWorkshopBoard();
  return (
    <section className={pageStyles.body} aria-labelledby="workshop-title">
      <h1 id="workshop-title" className={pageStyles.pageTitle}>
        Atölye panosu
      </h1>
      {loaded.kind === "loading" && (
        <p className={pageStyles.muted}>Pano yükleniyor…</p>
      )}
      {loaded.kind === "failed" && (
        <p role="alert" className={pageStyles.alert}>
          {loaded.message}
        </p>
      )}
      {loaded.kind === "loaded" && (
        <>
          <p className={pageStyles.summary}>{summary(loaded.board)}</p>
          <Columns board={loaded.board} linkMine />
        </>
      )}
    </section>
  );
}

/**
 * TV modu (FR-24): atölyedeki ekran için salt okunur pano. Tutar ve düğme
 * yoktur; 30 saniyede bir yenilenir. Esc panoya döner.
 */
export function TvBoardPage() {
  const loaded = useWorkshopBoard(30_000);
  const navigate = useNavigate();
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") void navigate("/");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navigate]);
  useEffect(() => {
    if (loaded.kind === "failed" && loaded.signedOut) {
      void navigate("/giris", { replace: true });
    }
  }, [loaded, navigate]);
  return (
    <main className={tvStyles.tv}>
      <header className={tvStyles.header}>
        <h1 className={tvStyles.title}>Atölye panosu</h1>
        {loaded.kind === "loaded" && (
          <p className={tvStyles.meta}>
            {`${summary(loaded.board)} · son yenileme ${clockOf(loaded.at)}`}
          </p>
        )}
      </header>
      {loaded.kind === "loading" && (
        <p className={pageStyles.muted}>Pano yükleniyor…</p>
      )}
      {loaded.kind === "failed" && !loaded.signedOut && (
        <p role="alert" className={pageStyles.alert}>
          {loaded.message}
        </p>
      )}
      {loaded.kind === "loaded" && (
        <Columns board={loaded.board} linkMine={false} />
      )}
    </main>
  );
}
