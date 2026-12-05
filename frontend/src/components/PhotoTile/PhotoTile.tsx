import { Camera, CircleCheck, CircleExclamationPoint } from "lucide-react";
import { useCallback, useId } from "react";
import styles from "./PhotoTile.module.css";

type PhotoTileProps = {
  /** Kutunun altındaki görünen ad: "Ön". */
  label: string;
  /** Dosya alanının erişilebilir adı: "Ön fotoğrafı". */
  inputLabel: string;
  /** Seçilen dosyalar; ilki kutuda önizlenir. */
  files: File[];
  required?: boolean;
  multiple?: boolean;
  errorText?: string;
  onSelect: (files: File[]) => void;
};

function statusText(count: number, required: boolean, multiple: boolean) {
  if (count === 0) {
    return required ? "Zorunlu" : "İsteğe bağlı";
  }
  return multiple ? `${count} fotoğraf seçildi` : "Seçildi";
}

/**
 * Dosyanın önizlemesi. Adres görüntü bağlanınca üretilir, ayrılınca bırakılır
 * (React 19 ref temizliği); dosya değişince eski adres de bırakılır.
 */
function Preview({ file }: { file: File }) {
  const attach = useCallback(
    (image: HTMLImageElement | null) => {
      if (image === null) {
        return;
      }
      const url = URL.createObjectURL(file);
      image.src = url;
      return () => URL.revokeObjectURL(url);
    },
    [file],
  );
  return <img ref={attach} alt="" className={styles.preview} />;
}

/**
 * Fotoğraf kutusu: dokununca tablette kamera açılır (`capture`), masaüstünde
 * dosya seçilir. Yalnız JPEG ve PNG önerilir; asıl tür denetimi sunucudadır
 * (ADR-012). Durum renk dışında metinle de yazılır (NFR-10).
 */
export function PhotoTile({
  label,
  inputLabel,
  files,
  required = false,
  multiple = false,
  errorText,
  onSelect,
}: PhotoTileProps) {
  const id = useId();
  const statusId = `${id}-status`;
  const [first] = files;
  const state = errorText ? "error" : first ? "done" : "empty";
  return (
    <div className={styles.tile} data-state={state}>
      <label className={styles.frame}>
        <input
          type="file"
          accept="image/jpeg,image/png"
          capture="environment"
          multiple={multiple}
          className={styles.input}
          aria-label={inputLabel}
          aria-describedby={statusId}
          aria-invalid={errorText ? true : undefined}
          onChange={(event) => {
            onSelect(Array.from(event.target.files ?? []));
            // Aynı dosya yeniden seçilince de değişiklik olayı gelsin.
            event.target.value = "";
          }}
        />
        {first ? (
          <Preview file={first} />
        ) : (
          <span className={styles.empty}>
            <Camera className={styles.icon} aria-hidden />
            Fotoğraf çek
          </span>
        )}
        {state === "done" && (
          <CircleCheck className={styles.check} aria-hidden />
        )}
      </label>
      <p className={styles.caption}>{label}</p>
      {errorText ? (
        <p id={statusId} className={styles.error}>
          <CircleExclamationPoint className={styles.errorIcon} aria-hidden />
          {errorText}
        </p>
      ) : (
        <p id={statusId} className={styles.status}>
          {statusText(files.length, required, multiple)}
        </p>
      )}
    </div>
  );
}
