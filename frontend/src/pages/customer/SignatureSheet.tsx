import { useState } from "react";
import {
  submitCustomerDecision,
  type CustomerView,
  type DecisionIn,
} from "../../api/approvals";
import { ApiError, errorMessage } from "../../api/client";
import { BottomSheet } from "../../components/BottomSheet/BottomSheet";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { SignaturePad } from "../../components/SignaturePad/SignaturePad";
import { TextField } from "../../components/TextField/TextField";
import styles from "./ApprovalPage.module.css";

export const DECLARATION =
  "Yukarıdaki kararları verdiğimi ve onayladığım işlerin ücretini ödeyeceğimi kabul ediyorum.";

/** Gönderimden önce eksik kalan adımlar; liste boşsa gönderilebilir (6b). */
function missingSteps(name: string, png: string | null, declared: boolean) {
  return [
    name.trim() === "" && "adınızı yazın",
    png === null && "imzanızı atın",
    !declared && "beyanı onaylayın",
  ].filter((step) => step !== false);
}

/** data URL'den yalnız base64 kısmı; sunucu "data:" önekini beklemez. */
const base64 = (dataUrl: string) => dataUrl.slice(dataUrl.indexOf(",") + 1);

/**
 * İmza sayfası (S9b; UC-06 6): ad, imza ve beyanla kararlar gönderilir.
 * Gönderim sürerken düğme kilitlidir; sunucu aynı kararı ikinci kez yazmaz
 * (6a). Başka kanal kararı önce verdiyse (409) sayfa kayıtlı kararları yeniden
 * yükler; diğer hatalar sayfada kalır.
 */
export function SignatureSheet({
  token,
  decisions,
  offerRound,
  onClose,
  onDone,
  onConflict,
}: {
  token: string;
  decisions: DecisionIn[];
  /** Sayfanın gösterdiği onay isteği turu; tur değiştiyse sunucu 409 verir. */
  offerRound: number;
  onClose: () => void;
  onDone: (view: CustomerView) => void;
  onConflict: (message: string) => void;
}) {
  const [name, setName] = useState("");
  const [png, setPng] = useState<string | null>(null);
  const [declared, setDeclared] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string>();
  const missing = missingSteps(name, png, declared);

  async function send() {
    if (png === null) {
      return;
    }
    setSending(true);
    setError(undefined);
    try {
      const result = await submitCustomerDecision(token, {
        decisions,
        offer_round: offerRound,
        approver_name: name.trim(),
        declaration_accepted: declared,
        signature_png_base64: base64(png),
      });
      onDone(result.view);
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        onConflict(failure.message);
        return;
      }
      setError(errorMessage(failure));
      setSending(false);
    }
  }

  return (
    <BottomSheet
      open
      title="Onayınızı imzalayın"
      onClose={onClose}
      footer={
        <>
          {missing.length > 0 && (
            <p className={styles.hint}>
              {`Göndermek için ${missing.join(", ")}.`}
            </p>
          )}
          <Button
            size="lg"
            label="Onayla ve gönder"
            loading={sending}
            disabled={missing.length > 0}
            onClick={send}
          />
        </>
      }
    >
      <div className={styles.sheetBody}>
        <p className={styles.sheetText}>
          İmzanız, onayladığınız işlerle birlikte servise gider.
        </p>
        <TextField
          size="lg"
          label="Adınız soyadınız"
          required
          autoComplete="name"
          maxLength={100}
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
        <SignaturePad signer={name} onChange={setPng} />
        <Checkbox
          label={DECLARATION}
          checked={declared}
          onChange={(event) => setDeclared(event.target.checked)}
        />
        {error && (
          <p role="alert" className={styles.error}>
            {error}
          </p>
        )}
      </div>
    </BottomSheet>
  );
}
