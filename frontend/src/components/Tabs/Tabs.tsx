import { useId, type KeyboardEvent, type ReactNode } from "react";
import styles from "./Tabs.module.css";

type Tab<T extends string> = { id: T; label: string; count?: number };

type TabsProps<T extends string> = {
  label: string;
  tabs: readonly Tab<T>[];
  value: T;
  onChange: (id: T) => void;
  /** Seçili sekmenin içeriği. */
  children: ReactNode;
};

/** Tuş -> gidilecek sekmenin sırası (n sekme, i odaktaki sekme). */
const KEY_TARGETS: Record<string, (i: number, n: number) => number> = {
  ArrowRight: (i, n) => (i + 1) % n,
  ArrowLeft: (i, n) => (i - 1 + n) % n,
  Home: () => 0,
  End: (_, n) => n - 1,
};

/**
 * Sekmeler (alt çizgili): uzun bir kaydı bölümlere ayırır, ör. iş emrinde
 * Kalemler · Bulgular · Fotoğraflar · Geçmiş. Erişilebilirlik: WAI-ARIA sekme
 * deseni, otomatik etkinleştirme. Sekme listesinde Tab ile yalnız seçili sekmeye
 * gelinir; ← → (başa sarar), Home ve End sekmeyi hem odaklar hem seçer. Sayı
 * sekmenin adına dahildir ("Kalemler 6"). Tek içerik paneli seçili sekmenin
 * adını taşır.
 */
export function Tabs<T extends string>({
  label,
  tabs,
  value,
  onChange,
  children,
}: TabsProps<T>) {
  const baseId = useId();
  const panelId = `${baseId}-panel`;
  const tabId = (id: T) => `${baseId}-tab-${id}`;

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const target = KEY_TARGETS[event.key];
    const buttons = Array.from(
      event.currentTarget.querySelectorAll<HTMLButtonElement>('[role="tab"]'),
    );
    const index = buttons.indexOf(event.target as HTMLButtonElement);
    // Alt+← gibi değiştiricili tuşlar tarayıcınındır (geri, ileri).
    const modified = event.altKey || event.ctrlKey || event.metaKey;
    if (!target || index < 0 || modified) {
      return;
    }
    event.preventDefault();
    const next = target(index, tabs.length);
    const tab = tabs[next];
    buttons[next]?.focus();
    if (tab) {
      onChange(tab.id);
    }
  }

  return (
    <div className={styles.tabs}>
      <div
        role="tablist"
        aria-label={label}
        className={styles.list}
        onKeyDown={onKeyDown}
      >
        {tabs.map((tab) => {
          const selected = tab.id === value;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              id={tabId(tab.id)}
              className={styles.tab}
              aria-selected={selected}
              aria-controls={selected ? panelId : undefined}
              tabIndex={selected ? 0 : -1}
              onClick={() => onChange(tab.id)}
            >
              {tab.label}{" "}
              {tab.count !== undefined && (
                <span className={styles.count}>{tab.count}</span>
              )}
            </button>
          );
        })}
      </div>
      <div
        role="tabpanel"
        id={panelId}
        aria-labelledby={tabId(value)}
        tabIndex={0}
        className={styles.panel}
      >
        {children}
      </div>
    </div>
  );
}
