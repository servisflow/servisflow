import { ChartColumn, Printer, TriangleAlert } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router";
import { errorMessage } from "../../api/client";
import { fetchDashboard, type DashboardOut } from "../../api/reports";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { EmptyState } from "../../components/EmptyState/EmptyState";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { Table, TableCell } from "../../components/Table/Table";
import styles from "./ReportsPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { clockOf, formatDay, shortDayTitle } from "./appointmentDates";
import {
  durationText,
  hoursText,
  lateText,
  periodName,
  periodRange,
  PERIODS,
  rangeText,
  type Period,
} from "./reportFormat";
import { formatDateTime, formatKurus } from "./workOrderFormat";

type Loaded =
  | { kind: "loading" }
  | { kind: "loaded"; data: DashboardOut; at: Date }
  | { kind: "failed"; message: string };

function useDashboard(range: [string, string]) {
  const key = range.join("/");
  const [state, setState] = useState<{ key: string; value: Loaded }>({
    key,
    value: { kind: "loading" },
  });
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    const [start, end] = key.split("/") as [string, string];
    fetchDashboard(start, end).then(
      (data) =>
        active &&
        setState({ key, value: { kind: "loaded", data, at: new Date() } }),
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
  }, [key, version]);
  const value: Loaded = state.key === key ? state.value : { kind: "loading" };
  return { value, reload: () => setVersion((n) => n + 1) };
}

/** Sayı kartı; uyarı tonunda simge de durumu söyler (renk tek bilgi değil). */
function Metric({
  label,
  value,
  note,
  tone = "neutral",
  link,
}: {
  label: string;
  value: string;
  note: string;
  tone?: "neutral" | "danger" | "warning";
  link?: string;
}) {
  const body = (
    <>
      <span className={styles.metricLabel}>
        {label}
        {tone !== "neutral" && (
          <TriangleAlert className={styles.metricIcon} aria-hidden />
        )}
      </span>
      <span className={styles.metricValue}>{value}</span>
      <span className={styles.metricNote}>{note}</span>
    </>
  );
  return link ? (
    <Link to={link} className={styles.metric} data-tone={tone}>
      {body}
    </Link>
  ) : (
    <div className={styles.metric} data-tone={tone}>
      {body}
    </div>
  );
}

function Metrics({ data, period }: { data: DashboardOut; period: Period }) {
  const name = periodName(period);
  const oldest = data.open_balances.reduce(
    (most, row) => Math.max(most, row.days),
    0,
  );
  const decided = data.approved_lines + data.deferred_lines;
  return (
    <div className={styles.metrics}>
      <Metric
        label="Ciro · onaylı kalemler (KDV dahil)"
        value={formatKurus(data.revenue_kurus)}
        note={`${name[0]!.toUpperCase()}${name.slice(1)} teslim edilen ${data.delivered_count} iş emri · önceki dönem ${formatKurus(data.previous_revenue_kurus)}`}
      />
      <Metric
        label="Açık iş emri"
        value={String(data.open_count)}
        note="Teslim edilmemiş ve iptal edilmemiş"
        link="/is-emirleri"
      />
      <Metric
        label="Geciken iş emri"
        value={`${data.late_count} gecikti`}
        note="Söz verilen teslim zamanı geçmiş"
        tone={data.late_count > 0 ? "danger" : "neutral"}
      />
      <Metric
        label="Ortalama teslim süresi"
        value={
          data.average_delivery_minutes === null
            ? "—"
            : durationText(data.average_delivery_minutes)
        }
        note={
          data.delivered_count === 0
            ? "Bu dönemde teslim yok"
            : `Kabulden teslime · ${name} teslim edilen ${data.delivered_count} iş emri`
        }
      />
      <Metric
        label="Ek iş onay oranı"
        value={
          data.approval_percent === null ? "—" : `%${data.approval_percent}`
        }
        note={
          decided === 0
            ? "Bu dönemde müşteri kararı yok"
            : `Karar verilen ${decided} kalemden ${data.approved_lines} onaylandı, ${data.deferred_lines} ertelendi`
        }
      />
      <Metric
        label="Tahsil edilecek"
        value={formatKurus(data.receivable_kurus)}
        note={
          data.open_balances.length === 0
            ? "Açık bakiye yok"
            : `${data.open_balances.length} iş emri · en eskisi ${oldest} gün`
        }
        tone={data.receivable_kurus > 0 ? "warning" : "neutral"}
      />
    </div>
  );
}

/** Günlük ciro çubukları; değerler metin olarak da yazılır (NFR-10). */
function DailyRevenue({ data }: { data: DashboardOut }) {
  const most = Math.max(1, ...data.daily.map((day) => day.total_kurus));
  const labelled = data.daily.length <= 7;
  return (
    <section className={styles.panel} aria-labelledby="gunluk-ciro">
      <h2 id="gunluk-ciro" className={styles.panelTitle}>
        Günlük ciro
      </h2>
      <p className={styles.panelNote}>
        Teslim edilen iş emirlerinin onaylı kalemleri · KDV dahil
      </p>
      <ol className={styles.bars} data-dense={!labelled}>
        {data.daily.map((day) => (
          <li key={day.day} className={styles.bar}>
            <span className={styles.barValue} data-hidden={!labelled}>
              {formatKurus(day.total_kurus)}
            </span>
            <svg
              className={styles.barSvg}
              viewBox="0 0 10 100"
              preserveAspectRatio="none"
              aria-hidden
            >
              <rect
                className={styles.barFill}
                x="0"
                width="10"
                y={100 - (day.total_kurus / most) * 100}
                height={(day.total_kurus / most) * 100}
              />
            </svg>
            <span className={styles.barLabel} data-hidden={!labelled}>
              {labelled
                ? shortDayTitle(day.day).split(" ")[0]
                : formatDay(day.day)}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Workload({ data }: { data: DashboardOut }) {
  const most = Math.max(1, ...data.technicians.map((row) => row.open_jobs));
  return (
    <section className={styles.panel} aria-labelledby="teknisyen-yuku">
      <h2 id="teknisyen-yuku" className={styles.panelTitle}>
        Teknisyen iş yükü
      </h2>
      <p className={styles.panelNote}>
        Atanmış açık iş emirleri · onaylı işçilik süresi
      </p>
      <ul className={styles.loads}>
        {data.technicians.map((row) => (
          <li key={row.name ?? "-"} className={styles.load}>
            <span>{row.name ?? "Atanmamış"}</span>
            <svg
              className={styles.track}
              viewBox="0 0 100 8"
              preserveAspectRatio="none"
              aria-hidden
            >
              <rect className={styles.trackBack} width="100" height="8" />
              <rect
                className={styles.fill}
                data-unassigned={row.name === null}
                width={(row.open_jobs / most) * 100}
                height="8"
              />
            </svg>
            <span className={styles.loadText} data-warning={row.name === null}>
              {row.name === null
                ? `${row.open_jobs} iş teknisyen bekliyor`
                : `${row.open_jobs} iş · ${hoursText(row.labor_x100)}`}
            </span>
          </li>
        ))}
      </ul>
      <Link to="/" className={pageStyles.link}>
        Atölye panosunu aç
      </Link>
    </section>
  );
}

function LateJobs({ data }: { data: DashboardOut }) {
  return (
    <section className={styles.tableBlock} aria-labelledby="geciken-isler">
      <h2 id="geciken-isler" className={styles.sectionTitle}>
        Geciken işler
      </h2>
      {data.late_jobs.length === 0 ? (
        <p className={pageStyles.muted}>Geciken iş yok.</p>
      ) : (
        <Table caption="Geciken işler" hideCaption>
          <thead>
            <tr>
              <TableCell kind="header">Plaka</TableCell>
              <TableCell kind="header">Durum</TableCell>
              <TableCell kind="header">Söz verilen</TableCell>
              <TableCell kind="header" align="end">
                Gecikme
              </TableCell>
            </tr>
          </thead>
          <tbody>
            {data.late_jobs.map((job) => (
              <tr key={job.work_order_id}>
                <TableCell>
                  <Link
                    to={`/is-emirleri/${job.work_order_id}`}
                    aria-label={`${job.plate} · İş emri ${job.number}`}
                  >
                    <LicensePlate
                      plate={job.plate}
                      size="md"
                      region={job.plate_foreign ? "foreign" : "tr"}
                    />
                  </Link>
                </TableCell>
                <TableCell>
                  <StatusBadge status={job.status} />
                </TableCell>
                <TableCell>{formatDateTime(job.promised_at)}</TableCell>
                <TableCell align="end">{lateText(job.late_minutes)}</TableCell>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </section>
  );
}

function OpenBalances({ data }: { data: DashboardOut }) {
  return (
    <section className={styles.tableBlock} aria-labelledby="acik-bakiyeler">
      <h2 id="acik-bakiyeler" className={styles.sectionTitle}>
        Açık bakiyeler
      </h2>
      {data.open_balances.length === 0 ? (
        <p className={pageStyles.muted}>Açık bakiye yok.</p>
      ) : (
        <Table caption="Açık bakiyeler" hideCaption>
          <thead>
            <tr>
              <TableCell kind="header">Müşteri</TableCell>
              <TableCell kind="header">İş emri</TableCell>
              <TableCell kind="header" align="end">
                Kalan
              </TableCell>
              <TableCell kind="header" align="end">
                Gün
              </TableCell>
            </tr>
          </thead>
          <tbody>
            {data.open_balances.map((row) => (
              <tr key={row.work_order_id}>
                <TableCell>
                  <Link
                    to={`/musteriler/${row.customer_id}`}
                    className={pageStyles.link}
                  >
                    {row.customer_name}
                  </Link>
                </TableCell>
                <TableCell>
                  <Link
                    to={`/is-emirleri/${row.work_order_id}/teslim`}
                    className={pageStyles.link}
                  >
                    {`#${row.number}`}
                  </Link>
                </TableCell>
                <TableCell align="end">
                  {formatKurus(row.balance_kurus)}
                </TableCell>
                <TableCell align="end">{row.days}</TableCell>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </section>
  );
}

const isEmpty = (data: DashboardOut) =>
  data.delivered_count === 0 &&
  data.open_count === 0 &&
  data.open_balances.length === 0;

function ReportBody({
  value,
  period,
  onRetry,
}: {
  value: Loaded;
  period: Period;
  onRetry: () => void;
}): ReactNode {
  if (value.kind === "loading") {
    return <p className={pageStyles.muted}>Rapor hesaplanıyor…</p>;
  }
  if (value.kind === "failed") {
    return (
      <Banner tone="danger" title="Rapor hesaplanamadı">
        <span>{value.message}</span>
        <Button variant="ghost" label="Yeniden dene" onClick={onRetry} />
      </Banner>
    );
  }
  if (isEmpty(value.data)) {
    return (
      <EmptyState
        icon={ChartColumn}
        title="Bu dönem için veri yok"
        description="İlk iş emri teslim edilince ciro ve süreler burada görünür. Açık iş sayısı atölye panosundadır."
        action={
          <Link
            to="/"
            className={`${pageStyles.linkButton} ${pageStyles.linkButtonPrimary}`}
          >
            Atölye panosunu aç
          </Link>
        }
      />
    );
  }
  const { data } = value;
  return (
    <>
      <Metrics data={data} period={period} />
      <div className={styles.charts}>
        <DailyRevenue data={data} />
        <Workload data={data} />
      </div>
      <div className={styles.tables}>
        <LateJobs data={data} />
        <OpenBalances data={data} />
      </div>
      <p className={styles.footnote}>
        Bütün sayılar kayıtlardan hesaplanır. Ciro, teslim edilen iş emirlerinin
        onaylı kalemlerinin toplamıdır; ertelenen ve reddedilen kalemler girmez.
        Kalan = onaylı toplam − tahsilatlar.
      </p>
    </>
  );
}

/** S12 Raporlar ve S12m (UC-10, FR-20, BR-27): yalnız servis sahibi. */
export function ReportsPage() {
  const [period, setPeriod] = useState<Period>("week");
  const range = periodRange(period, new Date());
  const { value, reload } = useDashboard(range);
  const updated =
    value.kind === "loaded" ? ` · son güncelleme ${clockOf(value.at)}` : "";
  return (
    <div className={styles.page}>
      <h1 className={pageStyles.pageTitle}>Raporlar</h1>
      <div className={styles.toolbar}>
        <SegmentedControl<Period>
          legend="Dönem"
          name="report-period"
          options={PERIODS}
          value={period}
          onChange={setPeriod}
        />
        <p className={styles.range}>{`${rangeText(range)}${updated}`}</p>
        <Button
          variant="secondary"
          icon={Printer}
          label="Yazdır"
          onClick={() => window.print()}
        />
      </div>
      <ReportBody value={value} period={period} onRetry={reload} />
    </div>
  );
}
