import { CarFront, Plus, Search } from "lucide-react";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Link, useNavigate } from "react-router";
import {
  searchVehicles,
  type SearchHit,
  type SearchOut,
} from "../../api/vehicles";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { MATCH_REASON_LABELS } from "../../labels";
import styles from "./SearchDialog.module.css";
import { useDebouncedSearch, type SearchState } from "./useDebouncedSearch";

type Results = SearchState<SearchOut>;

/**
 * Yeni araç kaydı adresi; girdi plaka biçimindeyse plaka alanı dolu, yabancı
 * plakada "Yabancı plaka" işaretli gelir (FR-03).
 */
export function newVehiclePath(result: SearchOut | undefined) {
  const plate = result?.plate_candidate;
  if (!plate) {
    return "/araclar/yeni";
  }
  const params = new URLSearchParams({ plaka: plate });
  if (result.plate_candidate_foreign) {
    params.set("yabanci", "1");
  }
  return `/araclar/yeni?${params}`;
}

/** Sonuç listesinde ok tuşlarıyla bir sonraki ya da önceki bağlantıya geçer. */
function moveFocus(list: HTMLElement | null, step: 1 | -1) {
  const links = Array.from(list?.querySelectorAll("a") ?? []);
  const index = links.indexOf(document.activeElement as HTMLAnchorElement);
  links[index + step]?.focus();
}

/**
 * Genel arama penceresi (S2, FR-03). Plaka, şasinin son 6 hanesi, telefon ya da
 * müşteri adıyla arar; her sonuç eşleşme nedenini yazar. Enter ilk sonucu açar,
 * ↓ ve ↑ sonuçlar arasında gezer, Esc pencereyi kapatır (yerel `dialog`).
 */
export function SearchDialog({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const navigate = useNavigate();
  const dialog = useRef<HTMLDialogElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [text, setText] = useState("");
  const results = useDebouncedSearch(open ? text : "", searchVehicles);
  const hits = results.kind === "done" ? results.result.hits : [];
  const result = results.kind === "done" ? results.result : undefined;

  useEffect(() => {
    const element = dialog.current;
    if (open && !element?.open) {
      element?.showModal();
      input.current?.focus();
    } else if (!open && element?.open) {
      element.close();
    }
  }, [open]);

  function close() {
    setText("");
    onClose();
  }

  function onInputKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    const first = hits[0];
    if (event.key === "Enter" && first) {
      event.preventDefault();
      close();
      void navigate(`/araclar/${first.vehicle_id}`);
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      moveFocus(list.current, 1);
    }
  }

  function onListKeyDown(event: KeyboardEvent<HTMLUListElement>) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      moveFocus(list.current, event.key === "ArrowDown" ? 1 : -1);
    }
  }

  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-label="Genel arama"
      onClose={close}
    >
      <div className={styles.field}>
        <Search className={styles.icon} aria-hidden />
        <input
          ref={input}
          type="search"
          className={styles.input}
          aria-label="Araç ara"
          placeholder="Plaka, şasi, telefon veya müşteri ara"
          autoComplete="off"
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onInputKeyDown}
        />
        <kbd className={styles.kbd}>Esc</kbd>
      </div>
      <p className={styles.status} role="status">
        <StatusText results={results} />
      </p>
      {hits.length > 0 && (
        <ul
          ref={list}
          className={styles.results}
          aria-label="Arama sonuçları"
          onKeyDown={onListKeyDown}
        >
          {hits.map((hit) => (
            <li key={hit.vehicle_id}>
              <HitLink hit={hit} onOpen={close} />
            </li>
          ))}
        </ul>
      )}
      <footer className={styles.footer}>
        <span className={styles.hint} aria-hidden>
          ↑↓ gez · Enter aç · Esc kapat
        </span>
        <Link
          to={newVehiclePath(result)}
          className={styles.newLink}
          onClick={close}
        >
          <Plus className={styles.icon} aria-hidden />
          Yeni araç olarak kaydet
        </Link>
      </footer>
    </dialog>
  );
}

function StatusText({ results }: { results: Results }) {
  switch (results.kind) {
    case "idle":
      return "En az 2 karakter yazın.";
    case "loading":
      return "Aranıyor…";
    case "failed":
      return results.message;
    case "done":
      return doneText(results.result, results.text);
  }
}

/** Sonuç sınırda kesildiyse bunu söyler ve aramayı daraltmayı önerir. */
function doneText({ hits, truncated }: SearchOut, text: string) {
  if (truncated) {
    return `İlk ${hits.length} araç gösteriliyor; daha fazla sonuç var. Aramayı daraltın: tam plaka, şasinin son 6 hanesi ya da telefon.`;
  }
  return hits.length > 0
    ? `${hits.length} araç bulundu.`
    : `“${text}” için kayıtlı araç yok. Yeni araç olarak kaydedebilirsiniz.`;
}

function HitLink({ hit, onOpen }: { hit: SearchHit; onOpen: () => void }) {
  const vehicle = [hit.brand, hit.model, hit.model_year]
    .filter(Boolean)
    .join(" ");
  const reasons = hit.reasons.map((reason) => MATCH_REASON_LABELS[reason]);
  return (
    <Link
      to={`/araclar/${hit.vehicle_id}`}
      className={styles.hit}
      onClick={onOpen}
    >
      <CarFront className={styles.hitIcon} aria-hidden />
      <span className={styles.hitBody}>
        <span className={styles.hitTitle}>
          <LicensePlate
            plate={hit.plate}
            region={hit.plate_foreign ? "foreign" : "tr"}
          />
          <span>{vehicle}</span>
        </span>
        <span className={styles.hitMeta}>
          {hit.owner_name} · {hit.owner_phone_masked} · eşleşen:{" "}
          {reasons.join(", ")}
        </span>
      </span>
    </Link>
  );
}
