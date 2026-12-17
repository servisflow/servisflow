import { KeyRound, LogOut } from "lucide-react";
import { useEffect, useId, useRef, useState, type FocusEvent } from "react";
import { Link } from "react-router";
import { Button } from "../Button/Button";
import styles from "./AccountMenu.module.css";

/** Oturumdaki personel ve hesap eylemleri; kabuklar bunu üst çubukta ya da alt menüde gösterir. */
export type ShellAccount = {
  name: string;
  role: string;
  passwordHref: string;
  onLogout: () => void;
  loggingOut: boolean;
  /** Çıkış başarısız olduysa mesajı; "Çıkış yap" düğmesinin altında okunur. */
  logoutError?: string;
};

/** Ad soyadın baş harfleri: "Murat Kaya" -> "MK" (Türkçe büyük harf). */
export function initials(name: string) {
  const words = name.trim().split(/\s+/);
  const letters = [words[0], words.length > 1 ? words.at(-1) : undefined]
    .map((word) => word?.charAt(0) ?? "")
    .join("");
  return letters.toLocaleUpperCase("tr");
}

/**
 * Hesap eylemleri: personelin adı ve rolü, "Parolayı değiştir" ve "Çıkış yap".
 * Masaüstü kabuğu bunu açılır panelde, mobil kabuk alt sayfada gösterir.
 * Çıkış hatası eylemin yanında, panelin ya da pencerenin içinde görünür; kip
 * pencere açıkken sayfanın geri kalanı etkisizdir ve orada okunmaz.
 */
export function AccountActions({ account }: { account: ShellAccount }) {
  return (
    <>
      <p className={styles.identity}>
        <span className={styles.name}>{account.name}</span>
        <span className={styles.role}>{account.role}</span>
      </p>
      <Link to={account.passwordHref} className={styles.item}>
        <KeyRound className={styles.itemIcon} aria-hidden />
        Parolayı değiştir
      </Link>
      <Button
        variant="ghost"
        icon={LogOut}
        label="Çıkış yap"
        loading={account.loggingOut}
        onClick={account.onLogout}
      />
      {account.logoutError && (
        <p role="alert" className={styles.error}>
          {account.logoutError}
        </p>
      )}
    </>
  );
}

/**
 * Üst çubuktaki kullanıcı menüsü (Figma TopBar "initials"). Düğme açılır paneli
 * açar ve kapatır (aria-expanded). Esc paneli kapatır ve odağı düğmeye verir;
 * panelin dışına tıklamak ya da odağın dışarı çıkması (Tab, Ctrl K) da kapatır. Panel bir menü değil, bağlantı ve düğme
 * listesidir; Tab ile gezilir.
 */
export function AccountMenu({ account }: { account: ShellAccount }) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    function onPointerDown(event: PointerEvent) {
      if (!root.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        trigger.current?.focus();
      }
    }
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  // Odak hiçbir öğeye geçmiyorsa (panelin yazısına tıklama) panel açık kalır;
  // dışarı tıklamayı pointerdown dinleyicisi kapatır.
  function onBlur(event: FocusEvent<HTMLDivElement>) {
    const next = event.relatedTarget;
    if (next && !event.currentTarget.contains(next)) {
      setOpen(false);
    }
  }

  const letters = initials(account.name);
  return (
    <div ref={root} className={styles.root} onBlur={onBlur}>
      {/* Ad görünen baş harfleri de içerir; sesle kumanda eden kullanıcı "MK" diyebilir (WCAG 2.5.3). */}
      <button
        ref={trigger}
        type="button"
        className={styles.trigger}
        aria-label={`Hesap: ${account.name}, ${letters}`}
        title={account.name}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
      >
        <span aria-hidden>{letters}</span>
      </button>
      <div id={panelId} className={styles.panel} hidden={!open}>
        <AccountActions account={account} />
      </div>
    </div>
  );
}
