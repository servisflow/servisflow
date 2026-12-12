import { useEffect, useId, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";
import { ApiError, errorMessage } from "../../api/client";
import {
  fetchPayments,
  recordPayment,
  reversePayment,
  type PaymentMethod,
  type PaymentOut,
  type PaymentStatus,
  type PaymentsOut,
} from "../../api/payments";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { Chip } from "../../components/Chip/Chip";
import { DateTimeField } from "../../components/DateTimeField/DateTimeField";
import {
  KeyValueList,
  KeyValueRow,
} from "../../components/KeyValueRow/KeyValueRow";
import { Select } from "../../components/Select/Select";
import { TextField } from "../../components/TextField/TextField";
import styles from "./PaymentCard.module.css";
import { formatKurus, parseNumber } from "./workOrderFormat";

export const METHOD_LABELS: Record<PaymentMethod, string> = {
  cash: "Nakit",
  card: "Kart",
  transfer: "Havale",
  cheque_bond: "Çek/senet",
};

/** KT-4 sonucu; renk tek bilgi değildir, durum metinle de yazılır. */
export const PAYMENT_STATUS: Record<
  PaymentStatus,
  { label: string; tone: "neutral" | "success" | "warning" | "danger" }
> = {
  no_amount: { label: "Tutar yok", tone: "neutral" },
  unpaid: { label: "Ödenmedi", tone: "danger" },
  partial: { label: "Kısmi ödendi", tone: "warning" },
  paid: { label: "Ödendi", tone: "success" },
};

const METHOD_OPTIONS = (Object.keys(METHOD_LABELS) as PaymentMethod[]).map(
  (value) => ({ value, label: METHOD_LABELS[value] }),
);

type Errors = { amount_try?: string; due_date?: string; general?: string };

function errorsOf(error: unknown): Errors {
  if (error instanceof ApiError && error.field === "amount_try") {
    return { amount_try: error.message };
  }
  if (error instanceof ApiError && error.field === "due_date") {
    return { due_date: error.message };
  }
  return { general: errorMessage(error) };
}

/** Kuruşu Türkçe tutar alanının değerine çevirir: 288000 -> "2.880,00". */
const amountText = (kurus: number) =>
  formatKurus(kurus).replace(/\s*₺$/, "").trim();

/**
 * Tahsilat kartı (S6, S13c; FR-17, BR-17, BR-18, KT-4). Toplam, ödenen ve
 * kalan bakiye; yöntem, tutar ve (çek/senette) vade ile tahsilat; servis
 * sahibine ters kayıt. Kart kapanış formunun içinde durur: alanlar kendi
 * formlarına `form` niteliğiyle bağlıdır ve formlar sayfanın sonuna taşınır,
 * böylece bu kartta Enter kapanışı göndermez.
 */
export function PaymentCard({
  workOrderId,
  canReverse,
}: {
  workOrderId: number;
  canReverse: boolean;
}) {
  const [data, setData] = useState<PaymentsOut | null>(null);
  const [loadError, setLoadError] = useState<string>();
  useEffect(() => {
    let active = true;
    fetchPayments(workOrderId).then(
      (out) => active && setData(out),
      (error: unknown) => active && setLoadError(errorMessage(error)),
    );
    return () => {
      active = false;
    };
  }, [workOrderId]);

  if (loadError) {
    return (
      <Card padding="lg" title="Tahsilat">
        <p role="alert">{loadError}</p>
      </Card>
    );
  }
  if (!data) {
    return (
      <Card padding="lg" title="Tahsilat">
        <p>Tahsilat bilgisi yükleniyor.</p>
      </Card>
    );
  }
  return (
    <PaymentDetails data={data} onChange={setData} canReverse={canReverse} />
  );
}

function PaymentDetails({
  data,
  onChange,
  canReverse,
}: {
  data: PaymentsOut;
  onChange: (next: PaymentsOut) => void;
  canReverse: boolean;
}) {
  const { balance } = data;
  const status = PAYMENT_STATUS[balance.status];
  return (
    <Card padding="lg" title="Tahsilat">
      <KeyValueList>
        <KeyValueRow
          label="Toplam (KDV dahil)"
          value={formatKurus(balance.total_kurus)}
        />
        <KeyValueRow label="Ödenen" value={formatKurus(balance.paid_kurus)} />
        <KeyValueRow
          emphasis="strong"
          label="Kalan"
          value={formatKurus(balance.balance_kurus)}
        />
      </KeyValueList>
      <div className={styles.status}>
        <Chip label={status.label} tone={status.tone} />
      </div>
      {balance.balance_kurus > 0 && (
        // Bakiye değişince (tahsilat ya da ters kayıt) form kalanla yeniden açılır.
        <PaymentForm
          key={balance.balance_kurus}
          data={data}
          onChange={onChange}
        />
      )}
      <PaymentList data={data} onChange={onChange} canReverse={canReverse} />
    </Card>
  );
}

function PaymentForm({
  data,
  onChange,
}: {
  data: PaymentsOut;
  onChange: (next: PaymentsOut) => void;
}) {
  const formId = useId();
  const [method, setMethod] = useState<PaymentMethod>("cash");
  const [amount, setAmount] = useState(amountText(data.balance.balance_kurus));
  const [dueDate, setDueDate] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [sending, setSending] = useState(false);
  const parsed = parseNumber(amount);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!parsed.ok || parsed.value === "") {
      setErrors({ amount_try: "Tutarı yazın (ör. 2.000,00)." });
      return;
    }
    setSending(true);
    setErrors({});
    try {
      const next = await recordPayment(data.work_order_id, {
        method,
        amount_try: parsed.value,
        due_date: method === "cheque_bond" && dueDate ? dueDate : null,
      });
      onChange(next);
    } catch (error) {
      setErrors(errorsOf(error));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className={styles.form}>
      <Select
        label="Yöntem"
        form={formId}
        options={METHOD_OPTIONS}
        value={method}
        onChange={(event) => setMethod(event.target.value as PaymentMethod)}
      />
      <TextField
        label="Tahsil edilen tutar (TL)"
        form={formId}
        inputMode="decimal"
        value={amount}
        onChange={(event) => setAmount(event.target.value)}
        liveErrorText={parsed.ok ? undefined : parsed.error}
        errorText={errors.amount_try}
        helper="Kısmi tahsilat yapılabilir; tutar kalanı aşamaz."
      />
      {method === "cheque_bond" && (
        <DateTimeField
          kind="date"
          label="Vade tarihi"
          form={formId}
          value={dueDate}
          onChange={(event) => setDueDate(event.target.value)}
          errorText={errors.due_date}
        />
      )}
      {errors.general && <p role="alert">{errors.general}</p>}
      <Button
        type="submit"
        form={formId}
        variant="secondary"
        label="Tahsilat al"
        loading={sending}
      />
      {createPortal(
        <form id={formId} aria-label="Tahsilat al" onSubmit={submit} />,
        document.body,
      )}
    </div>
  );
}

function PaymentList({
  data,
  onChange,
  canReverse,
}: {
  data: PaymentsOut;
  onChange: (next: PaymentsOut) => void;
  canReverse: boolean;
}) {
  const shown = data.payments;
  if (shown.length === 0) {
    return <p className={styles.note}>Henüz tahsilat yok.</p>;
  }
  return (
    <ul className={styles.list} aria-label="Tahsilatlar">
      {shown.map((payment) => (
        <PaymentRow
          key={payment.id}
          payment={payment}
          onChange={onChange}
          canReverse={canReverse}
        />
      ))}
    </ul>
  );
}

const DAY = new Intl.DateTimeFormat("tr-TR", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Europe/Istanbul",
});

/** Satırın alt bilgisi: zaman, kaydeden, vade, gerekçe ve ters kayıt notu. */
function paymentMeta(payment: PaymentOut): string {
  const parts = [
    DAY.format(new Date(payment.recorded_at)),
    payment.recorded_by_name,
  ];
  if (payment.due_date) {
    parts.push(`vade ${payment.due_date.split("-").reverse().join(".")}`);
  }
  if (payment.reason) {
    parts.push(payment.reason);
  }
  if (payment.reversed_by_id !== null) {
    parts.push("ters kayda alındı");
  }
  return parts.join(" · ");
}

function PaymentRow({
  payment,
  onChange,
  canReverse,
}: {
  payment: PaymentOut;
  onChange: (next: PaymentsOut) => void;
  canReverse: boolean;
}) {
  const reversal = payment.reverses_id !== null;
  const reversible = canReverse && !reversal && payment.reversed_by_id === null;
  return (
    <li className={styles.row}>
      <div className={styles.rowHead}>
        <span>
          {reversal
            ? `Ters kayıt · ${METHOD_LABELS[payment.method]}`
            : METHOD_LABELS[payment.method]}
        </span>
        <span className={styles.amount}>
          {reversal ? "−" : ""}
          {formatKurus(payment.amount_kurus)}
        </span>
      </div>
      <p className={styles.meta}>{paymentMeta(payment)}</p>
      {reversible && (
        <ReversalForm paymentId={payment.id} onChange={onChange} />
      )}
    </li>
  );
}

/** Servis sahibinin ters kaydı (BR-18): gerekçe zorunlu, sunucu da denetler. */
function ReversalForm({
  paymentId,
  onChange,
}: {
  paymentId: number;
  onChange: (next: PaymentsOut) => void;
}) {
  const formId = useId();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string>();
  const [sending, setSending] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSending(true);
    setError(undefined);
    try {
      onChange(await reversePayment(paymentId, reason));
      setOpen(false);
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setSending(false);
    }
  };

  if (!open) {
    return (
      <Button
        type="button"
        variant="ghost"
        label="Ters kayıt"
        onClick={() => setOpen(true)}
      />
    );
  }
  return (
    <div className={styles.form}>
      <TextField
        label="Ters kayıt gerekçesi"
        form={formId}
        value={reason}
        onChange={(event) => setReason(event.target.value)}
        errorText={error}
      />
      <div className={styles.actions}>
        <Button
          type="submit"
          form={formId}
          variant="secondary"
          label="Ters kaydı kaydet"
          loading={sending}
        />
        <Button
          type="button"
          variant="ghost"
          label="Vazgeç"
          onClick={() => setOpen(false)}
        />
      </div>
      {createPortal(
        <form id={formId} aria-label="Ters kayıt" onSubmit={submit} />,
        document.body,
      )}
    </div>
  );
}
