import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "../Button/Button";
import styles from "./Pagination.module.css";

type PaginationProps = {
  page: number;
  pageSize: number;
  total: number;
  onPage: (page: number) => void;
};

/**
 * Sayfalama (kütüphane v0.2 Pagination). Kayıt sayısı ve sayfa metinle yazılır;
 * "Önceki" ve "Sonraki" ilk ve son sayfada kapalıdır.
 */
export function Pagination({ page, pageSize, total, onPage }: PaginationProps) {
  const last = Math.max(1, Math.ceil(total / pageSize));
  return (
    <nav className={styles.pagination} aria-label="Sayfalama">
      <span className={styles.summary}>
        {total} kayıt · Sayfa {page} / {last}
      </span>
      <div className={styles.buttons}>
        <Button
          type="button"
          variant="secondary"
          icon={ChevronLeft}
          label="Önceki"
          disabled={page <= 1}
          onClick={() => onPage(page - 1)}
        />
        <Button
          type="button"
          variant="secondary"
          icon={ChevronRight}
          label="Sonraki"
          disabled={page >= last}
          onClick={() => onPage(page + 1)}
        />
      </div>
    </nav>
  );
}
