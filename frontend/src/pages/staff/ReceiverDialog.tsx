import { useState } from "react";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { Dialog } from "../../components/Dialog/Dialog";
import { SignaturePad } from "../../components/SignaturePad/SignaturePad";
import { TextField } from "../../components/TextField/TextField";
import type { Receiver } from "./closingChecklist";
import styles from "./DeliveryPage.module.css";

export const RECEIVER_DECLARATION =
  "Aracı ve servis fişindeki yapılan işleri teslim aldım. Bilgilerin doğru olduğunu onaylıyorum.";

/** Kaydetmeden önce eksik kalan adımlar; liste boşsa kaydedilir (BR-22). */
function missingSteps(name: string, png: string | null, declared: boolean) {
  return [
    name.trim() === "" && "adı yazın",
    png === null && "imzayı çizin",
    !declared && "beyanı onaylayın",
  ].filter((step) => step !== false);
}

/**
 * Teslim alan imzası penceresi (S6 · İmza; BR-22, FR-19). Aracı teslim alan
 * kişi adını yazar, imzasını çizer ve beyanı onaylar. İmza burada saklanmaz:
 * ekran onu tutar, kapanış isteği fiş ve geçişle aynı işlemde yazar.
 */
export function ReceiverDialog({
  initialName,
  onClose,
  onSave,
}: {
  initialName: string;
  onClose: () => void;
  onSave: (receiver: Receiver) => void;
}) {
  const [name, setName] = useState(initialName);
  const [png, setPng] = useState<string | null>(null);
  const [declared, setDeclared] = useState(false);
  const missing = missingSteps(name, png, declared);
  return (
    <Dialog
      open
      title="Teslim alan imzası"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={onClose} />
          <Button
            label="İmzayı kaydet"
            disabled={missing.length > 0}
            onClick={() => png && onSave({ name: name.trim(), png })}
          />
        </>
      }
    >
      <div className={styles.dialogBody}>
        <p className={styles.dialogText}>
          Aracı teslim alan kişi imzalar; imza servis fişine eklenir.
        </p>
        <TextField
          label="Teslim alanın adı soyadı"
          required
          autoComplete="name"
          maxLength={100}
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
        <SignaturePad signer={name} onChange={setPng} />
        <Checkbox
          label={RECEIVER_DECLARATION}
          checked={declared}
          onChange={(event) => setDeclared(event.target.checked)}
        />
        {missing.length > 0 && (
          <p
            className={styles.hint}
          >{`Kaydetmek için ${missing.join(", ")}.`}</p>
        )}
      </div>
    </Dialog>
  );
}
