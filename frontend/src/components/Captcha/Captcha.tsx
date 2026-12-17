import { RefreshCw } from "lucide-react";
import { useId } from "react";
import { Button } from "../Button/Button";
import { TextField } from "../TextField/TextField";
import styles from "./Captcha.module.css";

type CaptchaProps = {
  /** Sunucunun ürettiği soru (ör. "3 + 4 kaç eder?"). */
  question: string;
  /** Cevap alanının formdaki adı. */
  name: string;
  /** "Yeni soru": çağıran sunucudan yeni bir soru ister. */
  onRefresh: () => void;
  /** Yeni soru beklenirken düğme tıklanamaz. */
  refreshing?: boolean;
  errorText?: string;
  size?: "md" | "lg";
};

/**
 * Güvenlik sorusu (CAPTCHA, Figma Captcha v0.2): soru, "Yeni soru" (Button
 * ghost, refresh-cw) ve cevap alanı (TextField). Soruyu uygulamanın kendisi
 * üretir (FR-01). Erişilebilirlik: grup "Güvenlik sorusu" adını taşır ve soru
 * grubun açıklamasıdır; ekran okuyucu cevap alanına gelince soruyu da okur.
 */
export function Captcha({
  question,
  name,
  onRefresh,
  refreshing = false,
  errorText,
  size = "md",
}: CaptchaProps) {
  const labelId = useId();
  const questionId = useId();
  return (
    <div
      role="group"
      aria-labelledby={labelId}
      aria-describedby={questionId}
      className={styles.captcha}
    >
      <p id={labelId} className={styles.label}>
        Güvenlik sorusu
      </p>
      <div className={styles.question}>
        <p id={questionId} className={styles.questionText}>
          {question}
        </p>
        <Button
          variant="ghost"
          size={size}
          icon={RefreshCw}
          label="Yeni soru"
          loading={refreshing}
          onClick={onRefresh}
        />
      </div>
      <TextField
        label="Sorunun cevabı"
        name={name}
        size={size}
        helper="Cevabı rakamla yazın."
        errorText={errorText}
        inputMode="numeric"
        autoComplete="off"
        required
      />
    </div>
  );
}
