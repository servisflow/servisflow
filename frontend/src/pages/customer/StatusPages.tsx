import type { CustomerLine, CustomerView } from "../../api/approvals";
import { customerInvoiceUrl } from "../../api/invoices";
import { Banner } from "../../components/Banner/Banner";
import { Card } from "../../components/Card/Card";
import { CustomerPageShell } from "../../components/CustomerPageShell/CustomerPageShell";
import {
  KeyValueList,
  KeyValueRow,
} from "../../components/KeyValueRow/KeyValueRow";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { Stepper } from "../../components/Stepper/Stepper";
import { PAYMENT_STATUS } from "../staff/PaymentCard";
import { formatDateTime, formatKurus } from "../staff/workOrderFormat";
import styles from "./StatusPages.module.css";

/**
 * Müşterinin durum sayfası (S10, FR-29) ve teslim özeti (S22, FR-30).
 * Müşteri dilinde adımlar; fiyatlar KDV dahil; onay düğmeleri yoktur.
 */

const STEPS = [
  "Kabul edildi",
  "Ustamız inceliyor",
  "Onayınız bekleniyor",
  "İşlemde",
  "Teslime hazır",
] as const;

/** İş emri durumunun müşteri adımlarındaki yeri. */
const STEP_OF: Record<string, number> = {
  open: 0,
  diagnosis: 1,
  awaiting_approval: 2,
  in_progress: 3,
  awaiting_parts: 3,
  ready: 4,
};

const STATUS_TITLE: Record<string, string> = {
  open: "Aracınız teslim alındı",
  diagnosis: "Ustamız aracınızı inceliyor",
  awaiting_approval: "Onayınız bekleniyor",
  in_progress: "Aracınız işlemde",
  awaiting_parts: "Parça bekleniyor",
  ready: "Aracınız teslime hazır",
};

const formatDay = (day: string) => day.split("-").reverse().join(".");

function allLines(view: CustomerView): CustomerLine[] {
  return [
    ...view.accepted,
    ...view.findings.flatMap((finding) => finding.lines),
    ...view.other_lines,
  ];
}

function Shell({
  view,
  children,
}: {
  view: CustomerView;
  children: React.ReactNode;
}) {
  return (
    <CustomerPageShell
      shopName={view.shop_name}
      shopMeta={[view.shop_district, "ServisFlow ile"]
        .filter(Boolean)
        .join(" · ")}
      phone={view.shop_phone ?? undefined}
    >
      <div className={styles.vehicle}>
        <LicensePlate
          plate={view.plate}
          region={view.plate_foreign ? "foreign" : "tr"}
        />
        <span className={styles.vehicleName}>{view.vehicle}</span>
      </div>
      {children}
    </CustomerPageShell>
  );
}

function WorkList({
  title,
  lines,
  total,
}: {
  title: string;
  lines: CustomerLine[];
  total?: number;
}) {
  if (lines.length === 0) {
    return null;
  }
  return (
    <Card padding="lg" title={title}>
      <KeyValueList>
        {lines.map((line) => (
          <KeyValueRow
            key={line.id}
            label={line.description}
            value={formatKurus(line.total_kurus)}
          />
        ))}
        {total !== undefined && (
          <KeyValueRow
            emphasis="strong"
            label="Toplam (KDV dahil)"
            value={formatKurus(total)}
          />
        )}
      </KeyValueList>
    </Card>
  );
}

function NextService({ view }: { view: CustomerView }) {
  const { next_service_km: km, next_service_date: day } = view;
  if (km === null && day === null) {
    return null;
  }
  const parts = [
    km !== null && `${km.toLocaleString("tr-TR")} km`,
    day && formatDay(day),
  ].filter(Boolean);
  return (
    <p className={styles.note}>
      {`Sonraki bakım: ${parts.join(" ya da ")}, hangisi önce gelirse.`}
    </p>
  );
}

/** S10: teslim edilmemiş iş emrinin durumu. */
export function StatusPage({ view }: { view: CustomerView }) {
  const lines = allLines(view);
  const approved = lines.filter((line) => line.approval_status === "approved");
  const deferred = lines.filter((line) => line.approval_status === "deferred");
  return (
    <Shell view={view}>
      <section className={styles.hero} aria-labelledby="durum-baslik">
        <h1 id="durum-baslik" className={styles.title}>
          {STATUS_TITLE[view.status] ?? "Aracınız serviste"}
        </h1>
        {view.promised_at && (
          <p className={styles.promise}>
            {`Tahmini teslim: ${formatDateTime(view.promised_at)}`}
          </p>
        )}
      </section>
      <Card padding="lg">
        <Stepper
          label="Aracınızın durumu"
          steps={STEPS}
          current={STEP_OF[view.status] ?? 0}
          layout="compact"
        />
      </Card>
      <WorkList
        title="Onayladığınız işler"
        lines={approved}
        total={view.approved_total_kurus}
      />
      <WorkList title="Ertelediğiniz işler" lines={deferred} />
      <NextService view={view} />
    </Shell>
  );
}

/** S22: teslimden sonra 30 gün; yapılan işler, ödeme, sonraki bakım, fatura. */
export function DeliverySummary({
  view,
  token,
}: {
  view: CustomerView;
  token: string;
}) {
  const lines = allLines(view);
  const done = lines.filter((line) => line.approval_status === "approved");
  const deferred = lines.filter((line) => line.approval_status === "deferred");
  const payment = PAYMENT_STATUS[view.payment_status];
  return (
    <Shell view={view}>
      <section className={styles.hero} aria-labelledby="ozet-baslik">
        <h1 id="ozet-baslik" className={styles.title}>
          Aracınız teslim edildi
        </h1>
        {view.delivered_at && (
          <p className={styles.promise}>
            {`Teslim: ${formatDateTime(view.delivered_at)}`}
          </p>
        )}
      </section>
      <WorkList
        title="Yapılan işler"
        lines={done}
        total={view.approved_total_kurus}
      />
      <Card padding="lg" title="Ödeme">
        <KeyValueList>
          <KeyValueRow label="Durum" value={payment.label} />
          <KeyValueRow label="Ödenen" value={formatKurus(view.paid_kurus)} />
          <KeyValueRow
            emphasis="strong"
            label="Kalan"
            value={formatKurus(view.balance_kurus)}
          />
        </KeyValueList>
      </Card>
      <WorkList title="Ertelediğiniz işler" lines={deferred} />
      <NextService view={view} />
      {view.invoice_ready ? (
        <Card padding="lg" title="Fatura">
          <a
            className={styles.invoiceLink}
            href={customerInvoiceUrl(token)}
            target="_blank"
            rel="noreferrer"
          >
            Faturayı aç (PDF)
          </a>
        </Card>
      ) : (
        <Banner tone="info">
          Faturanız hazırlanıyor. Hazır olunca bu sayfadan açabilirsiniz.
        </Banner>
      )}
    </Shell>
  );
}
