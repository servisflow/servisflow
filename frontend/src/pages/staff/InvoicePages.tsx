import { ArrowLeft, ReceiptText } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchInvoice,
  fetchInvoices,
  type InvoiceOut,
} from "../../api/invoices";
import { Card } from "../../components/Card/Card";
import { Chip } from "../../components/Chip/Chip";
import { EmptyState } from "../../components/EmptyState/EmptyState";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { Table, TableCell } from "../../components/Table/Table";
import { INVOICE_STATUS, InvoiceSummary, KIND_LABELS } from "./InvoiceCard";
import pageStyles from "./StaffPage.module.css";
import styles from "./InvoicePages.module.css";
import { formatDate } from "./useVehicleCard";
import { formatKurus, formatQuantity } from "./workOrderFormat";

type Loaded<T> =
  | { kind: "loading" }
  | { kind: "loaded"; data: T }
  | { kind: "failed"; message: string };

function useLoad<T>(load: () => Promise<T>, key: string) {
  const [state, setState] = useState<{ key: string; value: Loaded<T> }>({
    key,
    value: { kind: "loading" },
  });
  useEffect(() => {
    let active = true;
    load().then(
      (data) => active && setState({ key, value: { kind: "loaded", data } }),
      (error: unknown) =>
        active &&
        setState({
          key,
          value: { kind: "failed", message: errorMessage(error) },
        }),
    );
    return () => {
      active = false;
    };
    // `key` isteğin tamamını taşır; `load` her çizimde yenidir.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  const value: Loaded<T> =
    state.key === key ? state.value : { kind: "loading" };
  const set = (data: T) => setState({ key, value: { kind: "loaded", data } });
  return [value, set] as const;
}

function Status({ invoice }: { invoice: InvoiceOut }) {
  const status = INVOICE_STATUS[invoice.status];
  return <Chip label={status.label} tone={status.tone} />;
}

function InvoiceTable({ rows }: { rows: InvoiceOut[] }) {
  return (
    <Table caption="Faturalar" hideCaption>
      <thead>
        <tr>
          <TableCell kind="header">Fatura no</TableCell>
          <TableCell kind="header">Araç</TableCell>
          <TableCell kind="header">Alıcı</TableCell>
          <TableCell kind="header">Tür</TableCell>
          <TableCell kind="header">Tarih</TableCell>
          <TableCell kind="header" align="end">
            Toplam
          </TableCell>
          <TableCell kind="header">Durum</TableCell>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id}>
            <TableCell>
              <Link to={`/faturalar/${row.id}`} className={pageStyles.link}>
                {row.number}
              </Link>
            </TableCell>
            <TableCell secondaryText={row.work_order_number}>
              <LicensePlate
                plate={row.plate}
                size="md"
                region={row.plate_foreign ? "foreign" : "tr"}
              />
            </TableCell>
            <TableCell secondaryText={row.buyer_tax_id_masked}>
              {row.buyer_name}
            </TableCell>
            <TableCell>{KIND_LABELS[row.kind]}</TableCell>
            <TableCell>{formatDate(row.issued_at)}</TableCell>
            <TableCell align="end">{formatKurus(row.total_kurus)}</TableCell>
            <TableCell>
              <Status invoice={row} />
            </TableCell>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}

/** S13 Fatura ve tahsilat: faturalar, en yeni önce (FR-18). */
export function InvoicesPage() {
  const [state] = useLoad(fetchInvoices, "all");
  let body;
  if (state.kind === "loading") {
    body = <p className={pageStyles.muted}>Faturalar yükleniyor.</p>;
  } else if (state.kind === "failed") {
    body = (
      <p role="alert" className={pageStyles.alert}>
        {state.message}
      </p>
    );
  } else if (state.data.length === 0) {
    body = (
      <EmptyState
        icon={ReceiptText}
        title="Henüz fatura yok"
        description="Fatura, teslim edilen iş emrinin teslim ekranından oluşturulur."
      />
    );
  } else {
    body = <InvoiceTable rows={state.data} />;
  }
  return (
    <div className={styles.page}>
      <h1 className={pageStyles.pageTitle}>Faturalar</h1>
      {body}
    </div>
  );
}

function InvoiceLines({ invoice }: { invoice: InvoiceOut }) {
  return (
    <Table caption="Fatura kalemleri">
      <thead>
        <tr>
          <TableCell kind="header">Açıklama</TableCell>
          <TableCell kind="header" align="end">
            Miktar
          </TableCell>
          <TableCell kind="header" align="end">
            Birim fiyat
          </TableCell>
          <TableCell kind="header" align="end">
            KDV
          </TableCell>
          <TableCell kind="header" align="end">
            Tutar
          </TableCell>
        </tr>
      </thead>
      <tbody>
        {invoice.lines.map((line, index) => (
          <tr key={index}>
            <TableCell>{line.description}</TableCell>
            <TableCell align="end">
              {`${formatQuantity(line.quantity_x100)} ${line.unit}`}
            </TableCell>
            <TableCell align="end">
              {formatKurus(line.unit_price_kurus)}
            </TableCell>
            <TableCell align="end">{`%${line.vat_rate}`}</TableCell>
            <TableCell align="end">{formatKurus(line.net_kurus)}</TableCell>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}

/** S13 Fatura detayı: kalemler, toplamlar, gönderim ve belgeler (UC-09 6–8). */
export function InvoiceDetailPage() {
  const { id = "" } = useParams();
  const [state, setInvoice] = useLoad(() => fetchInvoice(Number(id)), id);
  if (state.kind === "loading") {
    return <p className={pageStyles.muted}>Fatura yükleniyor.</p>;
  }
  if (state.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {state.message}
      </p>
    );
  }
  const invoice = state.data;
  return (
    <div className={styles.page}>
      <h1 className={pageStyles.pageTitle}>{`Fatura ${invoice.number}`}</h1>
      <Link
        to={`/is-emirleri/${invoice.work_order_id}/teslim`}
        className={pageStyles.link}
      >
        <ArrowLeft className={pageStyles.linkIcon} aria-hidden />
        {`İş emri ${invoice.work_order_number}`}
      </Link>
      <div className={styles.columns}>
        <div className={styles.main}>
          <InvoiceLines invoice={invoice} />
          <Card padding="lg" title="Toplamlar">
            <dl className={styles.totals}>
              <dt>Mal ve hizmet toplamı</dt>
              <dd>{formatKurus(invoice.total_net_kurus)}</dd>
              <dt>KDV</dt>
              <dd>{formatKurus(invoice.total_vat_kurus)}</dd>
              <dt>Ödenecek tutar</dt>
              <dd>{formatKurus(invoice.total_kurus)}</dd>
            </dl>
          </Card>
        </div>
        <div className={styles.side}>
          <Card padding="lg" title="Fatura">
            <InvoiceSummary invoice={invoice} onChange={setInvoice} />
          </Card>
        </div>
      </div>
    </div>
  );
}
