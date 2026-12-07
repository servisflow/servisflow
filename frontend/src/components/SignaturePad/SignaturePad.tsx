import { useId, useRef, type PointerEvent } from "react";
import styles from "./SignaturePad.module.css";

// Tuvalin piksel boyutu; sunucu en çok 1200 × 400 piksel ve 200 KB PNG kabul eder.
const WIDTH = 840;
const HEIGHT = 400;
const LINE_WIDTH = 4;

type Point = { x: number; y: number };

type SignaturePadProps = {
  /** "İmzalayan: ..." satırında yazan ad. */
  signer: string;
  /** Her çizgiden sonra PNG data URL'si, temizlenince null. */
  onChange: (png: string | null) => void;
};

/** Tuval ve 2B çizim bağlamı; bağlam yoksa (ör. jsdom) çizim yapılmaz. */
function pad(canvas: HTMLCanvasElement | null) {
  const context = canvas?.getContext("2d");
  return canvas && context ? { canvas, context } : null;
}

/** Ekrandaki noktanın tuvaldeki karşılığı; tuval CSS ile ölçeklenir. */
function toCanvas(canvas: HTMLCanvasElement, event: PointerEvent): Point {
  const rect = canvas.getBoundingClientRect();
  const scaleX = rect.width > 0 ? canvas.width / rect.width : 1;
  const scaleY = rect.height > 0 ? canvas.height / rect.height : 1;
  return {
    x: (event.clientX - rect.left) * scaleX,
    y: (event.clientY - rect.top) * scaleY,
  };
}

/**
 * İmza alanı (S9b): parmak, kalem ya da fareyle çizilir (pointer olayları).
 * Taban çizgisi yalnız görseldir, PNG'ye girmez. Çizgi parmak hareket edince
 * çizilir; tek dokunuş nokta bırakmaz ve imza sayılmaz (UC-06 6b). Tuvalde
 * çizgi varsa her çizgi bitince imza PNG olarak `onChange` ile bildirilir;
 * "Temizle" imzayı siler ve null bildirir.
 * Mürekkep rengi tuvalin CSS rengidir (token). Erişilebilirlik: tuval adlı bir
 * görseldir, altındaki "İmzalayan" satırıyla açıklanır; klavye kullanıcısı ad
 * ve beyan alanlarını yanında bulur.
 */
export function SignaturePad({ signer, onChange }: SignaturePadProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const last = useRef<Point | null>(null);
  const inked = useRef(false);
  const captionId = useId();

  function start(event: PointerEvent<HTMLCanvasElement>) {
    const target = pad(canvasRef.current);
    if (!target) {
      return;
    }
    event.preventDefault();
    target.canvas.setPointerCapture?.(event.pointerId);
    const { context } = target;
    context.lineWidth = LINE_WIDTH;
    context.lineCap = "round";
    context.lineJoin = "round";
    context.strokeStyle = getComputedStyle(target.canvas).color;
    last.current = toCanvas(target.canvas, event);
  }

  function move(event: PointerEvent<HTMLCanvasElement>) {
    const target = pad(canvasRef.current);
    if (!target || !last.current) {
      return;
    }
    const point = toCanvas(target.canvas, event);
    draw(target.context, last.current, point);
    last.current = point;
    inked.current = true;
  }

  function end() {
    const canvas = canvasRef.current;
    if (!canvas || !last.current) {
      return;
    }
    last.current = null;
    if (inked.current) {
      onChange(canvas.toDataURL("image/png"));
    }
  }

  function clear() {
    pad(canvasRef.current)?.context.clearRect(0, 0, WIDTH, HEIGHT);
    last.current = null;
    inked.current = false;
    onChange(null);
  }

  return (
    <div className={styles.pad}>
      <div className={styles.frame}>
        <canvas
          ref={canvasRef}
          width={WIDTH}
          height={HEIGHT}
          className={styles.canvas}
          role="img"
          aria-label="İmza alanı: parmağınızla, kalemle ya da fareyle imzalayın"
          aria-describedby={captionId}
          onPointerDown={start}
          onPointerMove={move}
          onPointerUp={end}
          onPointerCancel={end}
        />
        <span className={styles.baseline} aria-hidden />
      </div>
      <div className={styles.footer}>
        <span id={captionId} className={styles.caption}>
          {`İmzalayan: ${signer.trim() || "—"}`}
        </span>
        <button type="button" className={styles.clear} onClick={clear}>
          Temizle
        </button>
      </div>
    </div>
  );
}

function draw(context: CanvasRenderingContext2D, from: Point, to: Point) {
  context.beginPath();
  context.moveTo(from.x, from.y);
  context.lineTo(to.x, to.y);
  context.stroke();
}
