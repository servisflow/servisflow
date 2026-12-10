import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { ApiError, errorMessage } from "../../api/client";
import {
  correctInvoice,
  createInvoice,
  fetchInvoiceState,
  invoicePdfUrl,
  invoiceUblUrl,
  sendInvoice,
  type BuyerIn,
  type InvoiceKind,
  type InvoiceOut,
  type InvoiceStateOut,
  type InvoiceStatus,
} from "../../api/invoices";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { Chip } from "../../components/Chip/Chip";
import {
  KeyValueList,
  KeyValueRow,
} from "../../components/KeyValueRow/KeyValueRow";
import { TextField } from "../../components/TextField/TextField";
import styles from "./InvoiceCard.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDateTime, formatKurus } from "./workOrderFormat";

export const KIND_LABELS: Record<InvoiceKind, string> = {
  e_fatura: "e-Fatura",
  e_arsiv: "e-Arşiv",
};

/** BR-21 durumları; test modunda gönderim ekranda "test" yazar (FR-18). */
export const INVOICE_STATUS: Record<
  InvoiceStatus,
  { label: string; tone: "neutral" | "success" | "danger" }
> = {
  draft: { label: "Taslak", tone: "neutral" },
  sent: { label: "Gönderildi (test)", tone: "success" },
  error: { label: "Hata", tone: "danger" },
};

type BuyerErrors = Partial<Record<keyof BuyerIn | "general", string>>;

function buyerErrors(error: unknown): BuyerErrors {
  const field = error instanceof ApiError ? error.field : undefined;
  if (field === "tax_id" || field === "title" || field === "tax_office") {
    return { [field]: errorMessage(error) };
  }
  return { general: errorMessage(error) };
}

/** Alıcı formu: TCKN ya da VKN, ad ya da unvan, VKN'de vergi dairesi (BR-20). */
function BuyerForm({
  submitLabel,
  onSubmit,
  onCancel,
}: {
  submitLabel: string;
  onSubmit: (buyer: BuyerIn) => Promise<void>;
  onCancel?: () => void;
}) {
  const [buyer, setBuyer] = useState<BuyerIn>({
    tax_id: "",
    title: "",
    tax_office: "",
  });
  const [errors, setErrors] = useState<BuyerErrors>({});
  const [sending, setSending] = useState(false);
  const set = (change: Partial<BuyerIn>) =>
    setBuyer((current) => ({ ...current, ...change }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSending(true);
    setErrors({});
    try {
      await onSubmit({ ...buyer, tax_office: buyer.tax_office || null });
    } catch (error) {
      setErrors(buyerErrors(error));
    } finally {
      setSending(false);
    }
  };

  return (
    <form
      className={styles.form}
      aria-label="Fatura alıcısı"
      onSubmit={submit}
      noValidate
    >
      <TextField
        label="TCKN ya da VKN"
        inputMode="numeric"
        autoComplete="off"
        value={buyer.tax_id}
        onChange={(event) => set({ tax_id: event.target.value })}
        errorText={errors.tax_id}
        helper="Kişide 11 haneli TCKN, şirkette 10 haneli VKN."
      />
      <TextField
        label="Ad soyad ya da unvan"
        value={buyer.title}
        onChange={(event) => set({ title: event.target.value })}
        errorText={errors.title}
      />
      <TextField
        label="Vergi dairesi"
        value={buyer.tax_office ?? ""}
        onChange={(event) => set({ tax_office: event.target.value })}
        errorText={errors.tax_office}
        helper="VKN ile zorunlu."
      />
      {errors.general && (
        <p role="alert" className={pageStyles.alert}>
          {errors.general}
        </p>
      )}
      <div className={styles.actions}>
        <Button type="submit" label={submitLabel} loading={sending} />
        {onCancel && (
          <Button
            type="button"
            variant="ghost"
            label="Vazgeç"
            onClick={onCancel}
          />
        )}
      </div>
    </form>
  );
}

/**
 * Faturanın özeti ve eylemleri: gönder, alıcıyı düzelt, PDF ve UBL-TR.
 * Teslim ekranındaki kart ve S13 Fatura detayı bunu paylaşır.
 */
export function InvoiceSummary({
  invoice,
  onChange,
}: {
  invoice: InvoiceOut;
  onChange: (next: InvoiceOut) => void;
}) {
  const [correcting, setCorrecting] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string>();
  const status = INVOICE_STATUS[invoice.status];
  const editable = invoice.status !== "sent";

  const send = async () => {
    setSending(true);
    setError(undefined);
    try {
      onChange(await sendInvoice(invoice.id));
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className={styles.summary}>
      <div className={styles.chips}>
        <Chip label={KIND_LABELS[invoice.kind]} tone="info" />
        <Chip label={status.label} tone={status.tone} />
      </div>
      <KeyValueList>
        <KeyValueRow label="Fatura no" value={invoice.number} />
        <KeyValueRow label="Alıcı" value={invoice.buyer_name} />
        <KeyValueRow label="TCKN / VKN" value={invoice.buyer_tax_id_masked} />
        <KeyValueRow
          label="Düzenlenme"
          value={formatDateTime(invoice.issued_at)}
        />
        <KeyValueRow
          emphasis="strong"
          label="Toplam (KDV dahil)"
          value={formatKurus(invoice.total_kurus)}
        />
      </KeyValueList>
      {invoice.status === "error" && invoice.error_message && (
        <Banner tone="danger">{invoice.error_message}</Banner>
      )}
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
      {correcting ? (
        <BuyerForm
          submitLabel="Alıcıyı düzelt"
          onCancel={() => setCorrecting(false)}
          onSubmit={async (buyer) => {
            onChange(await correctInvoice(invoice.id, buyer));
            setCorrecting(false);
          }}
        />
      ) : (
        <div className={styles.actions}>
          {editable && (
            <Button
              type="button"
              label={invoice.status === "error" ? "Yeniden gönder" : "Gönder"}
              loading={sending}
              onClick={send}
            />
          )}
          {editable && (
            <Button
              type="button"
              variant="secondary"
              label="Alıcıyı düzelt"
              onClick={() => setCorrecting(true)}
            />
          )}
        </div>
      )}
      <p className={styles.links}>
        <a
          className={pageStyles.link}
          href={invoicePdfUrl(invoice.id)}
          target="_blank"
          rel="noreferrer"
        >
          {"PDF'i aç"}
        </a>
        <a
          className={pageStyles.link}
          href={invoiceUblUrl(invoice.id)}
          download
        >
          UBL-TR belgesi
        </a>
      </p>
      <p className={styles.note}>
        {"Test modu: fatura GİB'e ve alıcıya gönderilmez."}
      </p>
    </div>
  );
}

/** Kayıtlı alıcı ya da yeni alıcı ile taslak fatura (UC-09 4–6). */
function CreateInvoice({
  workOrderId,
  state,
  onChange,
}: {
  workOrderId: number;
  state: InvoiceStateOut;
  onChange: (next: InvoiceStateOut) => void;
}) {
  const [newBuyer, setNewBuyer] = useState(state.billing === null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string>();
  const create = async (buyer: BuyerIn | null) =>
    onChange(await createInvoice(workOrderId, buyer));

  if (newBuyer) {
    return (
      <BuyerForm
        submitLabel="Fatura oluştur"
        onSubmit={create}
        onCancel={state.billing ? () => setNewBuyer(false) : undefined}
      />
    );
  }
  const billing = state.billing!;
  const useSaved = async () => {
    setSending(true);
    setError(undefined);
    try {
      await create(null);
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setSending(false);
    }
  };
  return (
    <div className={styles.summary}>
      <KeyValueList>
        <KeyValueRow label="Kayıtlı alıcı" value={billing.title} />
        <KeyValueRow
          label={billing.is_company ? "VKN" : "TCKN"}
          value={billing.tax_id_masked}
        />
        {billing.tax_office && (
          <KeyValueRow label="Vergi dairesi" value={billing.tax_office} />
        )}
      </KeyValueList>
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
      <div className={styles.actions}>
        <Button
          type="button"
          label="Fatura oluştur"
          loading={sending}
          onClick={useSaved}
        />
        <Button
          type="button"
          variant="secondary"
          label="Başka alıcı"
          onClick={() => setNewBuyer(true)}
        />
      </div>
    </div>
  );
}

function InvoiceState({
  workOrderId,
  state,
  onChange,
}: {
  workOrderId: number;
  state: InvoiceStateOut;
  onChange: (next: InvoiceStateOut) => void;
}) {
  if (state.invoice) {
    return (
      <>
        <InvoiceSummary
          invoice={state.invoice}
          onChange={(invoice) => onChange({ ...state, invoice })}
        />
        <Link to={`/faturalar/${state.invoice.id}`} className={pageStyles.link}>
          Fatura detayı
        </Link>
      </>
    );
  }
  if (state.blocker) {
    return (
      <>
        <p role="alert" className={pageStyles.alert}>
          {state.blocker}
        </p>
        <Link to="/ayarlar" className={pageStyles.link}>
          Ayarlar
        </Link>
      </>
    );
  }
  return (
    <CreateInvoice
      workOrderId={workOrderId}
      state={state}
      onChange={onChange}
    />
  );
}

/**
 * Teslim ekranının fatura kartı (S6 yan sütun; UC-09 4–8; FR-18). Teslimden
 * önce yalnız açıklama gösterir; kart o sırada kapanış formunun içindedir ve
 * kendi formu yoktur.
 */
export function InvoiceCard({
  workOrderId,
  delivered,
}: {
  workOrderId: number;
  delivered: boolean;
}) {
  const [state, setState] = useState<InvoiceStateOut | null>(null);
  const [loadError, setLoadError] = useState<string>();
  useEffect(() => {
    if (!delivered) return;
    let active = true;
    fetchInvoiceState(workOrderId).then(
      (out) => active && setState(out),
      (error: unknown) => active && setLoadError(errorMessage(error)),
    );
    return () => {
      active = false;
    };
  }, [workOrderId, delivered]);

  let body;
  if (!delivered) {
    body = (
      <p className={styles.note}>
        Fatura teslimden sonra servis fişinin onaylı kalemlerinden oluşturulur.
      </p>
    );
  } else if (loadError) {
    body = <p role="alert">{loadError}</p>;
  } else if (!state) {
    body = <p className={styles.note}>Fatura bilgisi yükleniyor.</p>;
  } else {
    body = (
      <InvoiceState
        workOrderId={workOrderId}
        state={state}
        onChange={setState}
      />
    );
  }
  return (
    <Card padding="lg" title="Fatura">
      {body}
    </Card>
  );
}
