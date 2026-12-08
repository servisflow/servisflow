import {
  Camera,
  CircleCheck,
  CircleX,
  LoaderCircle,
  TriangleAlert,
} from "lucide-react";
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
  /** Fotoğraf hasar kanıtıdır: önizlemede "Hasar" rozeti ve kırmızı kenar. */
  damage?: boolean;
  /** Fotoğraf sunucuya gidiyor: kutuda dönen ikon, durumda "Yükleniyor". */
  uploading?: boolean;
  onSelect: (files: File[]) => void;
};

type TileState = "empty" | "uploading" | "taken" | "damage" | "error";

function tileState(
  props: Pick<PhotoTileProps, "errorText" | "uploading" | "damage">,
  hasFile: boolean,
): TileState {
  if (props.errorText) {
    return "error";
  }
  if (props.uploading) {
    return "uploading";
  }
  if (!hasFile) {
    return "empty";
  }
  return props.damage ? "damage" : "taken";
}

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

/** Kutunun içi: Figma'daki beş durumun her biri için ikon, ipucu ya da önizleme. */
function TileContent({ state, first }: { state: TileState; first?: File }) {
  switch (state) {
    case "uploading":
      return (
        <span className={styles.hint}>
          <LoaderCircle className={styles.spinner} aria-hidden />
          Yükleniyor
        </span>
      );
    case "error":
      return (
        <span className={styles.hint}>
          <TriangleAlert className={styles.alertIcon} aria-hidden />
          <span className={styles.retry}>
            {first ? "Tekrar dene" : "Fotoğraf çek"}
          </span>
        </span>
      );
    case "taken":
    case "damage":
      return (
        <>
          {first && <Preview file={first} />}
          {state === "taken" ? (
            <span className={styles.doneBadge}>
              <CircleCheck className={styles.doneIcon} aria-hidden />
            </span>
          ) : (
            <span className={styles.damageBadge}>
              <TriangleAlert className={styles.damageIcon} aria-hidden />
              Hasar
            </span>
          )}
        </>
      );
    default:
      return (
        <span className={styles.hint}>
          <Camera className={styles.icon} aria-hidden />
          Fotoğraf çek
        </span>
      );
  }
}

/**
 * Fotoğraf kutusu: kabul formundaki zorunlu açılar ve bulgu kanıtı. Durumlar:
 * boş, yükleniyor, çekildi, hasarlı, hata. Dokununca tablette kamera açılır
 * (`capture`), masaüstünde dosya seçilir. Yalnız JPEG ve PNG önerilir; asıl tür
 * denetimi sunucudadır (ADR-012). Dosya alanı görünmez ama odaklanabilir; odak
 * halkası kutuda görünür. Durum renk dışında metinle de yazılır ve alanın
 * açıklamasıdır; hata ikon ve metinle verilir, alan aria-invalid taşır (NFR-10).
 */
export function PhotoTile({
  label,
  inputLabel,
  files,
  required = false,
  multiple = false,
  errorText,
  damage = false,
  uploading = false,
  onSelect,
}: PhotoTileProps) {
  const id = useId();
  const statusId = `${id}-status`;
  const [first] = files;
  const state = tileState({ errorText, uploading, damage }, Boolean(first));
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
        <TileContent state={state} first={first} />
      </label>
      <p className={styles.caption}>{label}</p>
      {errorText ? (
        <p id={statusId} className={styles.error}>
          <CircleX className={styles.errorIcon} aria-hidden />
          {errorText}
        </p>
      ) : (
        <p id={statusId} className={styles.status}>
          {uploading
            ? "Yükleniyor"
            : statusText(files.length, required, multiple)}
        </p>
      )}
    </div>
  );
}
