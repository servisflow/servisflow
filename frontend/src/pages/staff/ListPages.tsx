import { Search, SearchX } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchCustomerList,
  fetchVehicleList,
  fetchWorkOrderList,
  type CustomerPage,
  type VehiclePage,
  type WorkOrderFilters,
  type WorkOrderPage,
  type WorkOrderRow,
} from "../../api/lists";
import { Chip } from "../../components/Chip/Chip";
import { DateTimeField } from "../../components/DateTimeField/DateTimeField";
import { EmptyState } from "../../components/EmptyState/EmptyState";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { Pagination } from "../../components/Pagination/Pagination";
import { Select } from "../../components/Select/Select";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { Table, TableCell } from "../../components/Table/Table";
import { TextField } from "../../components/TextField/TextField";
import { STATUS_LABELS } from "../../labels";
import { PAYMENT_STATUS } from "./PaymentCard";
import styles from "./ListPages.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDate, formatKm } from "./useVehicleCard";
import { formatKurus } from "./workOrderFormat";

type Loaded<T> =
  | { kind: "loading" }
  | { kind: "loaded"; data: T }
  | { kind: "failed"; message: string };

/** Süzgeç değişince yeniden okur; geç gelen eski yanıtı yok sayar. */
function usePaged<T>(load: () => Promise<T>, key: string): Loaded<T> {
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
    // `key` süzgeçlerin tamamını taşır; `load` her çizimde yenidir.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return state.key === key ? state.value : { kind: "loading" };
}

function SearchField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className={styles.search}>
      <TextField
        label={label}
        type="search"
        leadingIcon={Search}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}

function ListBody<
  T extends { total: number; page: number; page_size: number },
>({
  state,
  empty,
  onPage,
  children,
}: {
  state: Loaded<T>;
  empty: string;
  onPage: (page: number) => void;
  children: (data: T) => ReactNode;
}) {
  if (state.kind === "loading") {
    return <p className={pageStyles.muted}>Liste yükleniyor.</p>;
  }
  if (state.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {state.message}
      </p>
    );
  }
  if (state.data.total === 0) {
    return <EmptyState icon={SearchX} title={empty} />;
  }
  return (
    <>
      {children(state.data)}
      <Pagination
        page={state.data.page}
        pageSize={state.data.page_size}
        total={state.data.total}
        onPage={onPage}
      />
    </>
  );
}

function PaymentChip({ row }: { row: WorkOrderRow }) {
  const status = PAYMENT_STATUS[row.money.status];
  return <Chip label={status.label} tone={status.tone} />;
}

const STATUS_OPTIONS = [
  { value: "", label: "Hepsi" },
  ...Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label })),
];
const PAID_OPTIONS = [
  { value: "", label: "Hepsi" },
  ...Object.entries(PAYMENT_STATUS).map(([value, { label }]) => ({
    value,
    label,
  })),
];

function WorkOrderTable({ data }: { data: WorkOrderPage }) {
  return (
    <Table caption="İş emirleri" hideCaption>
      <thead>
        <tr>
          <TableCell kind="header">İş emri</TableCell>
          <TableCell kind="header">Araç</TableCell>
          <TableCell kind="header">Müşteri</TableCell>
          <TableCell kind="header">Durum</TableCell>
          <TableCell kind="header">Açılış</TableCell>
          <TableCell kind="header" align="end">
            Toplam
          </TableCell>
          <TableCell kind="header" align="end">
            Kalan
          </TableCell>
          <TableCell kind="header">Ödeme</TableCell>
        </tr>
      </thead>
      <tbody>
        {data.rows.map((row) => (
          <tr key={row.id}>
            <TableCell>
              <Link to={`/is-emirleri/${row.id}`} className={pageStyles.link}>
                {row.number}
              </Link>
            </TableCell>
            <TableCell secondaryText={row.vehicle}>
              <LicensePlate
                plate={row.plate}
                size="md"
                region={row.plate_foreign ? "foreign" : "tr"}
              />
            </TableCell>
            <TableCell>
              <Link
                to={`/musteriler/${row.customer_id}`}
                className={pageStyles.link}
              >
                {row.customer_name}
              </Link>
            </TableCell>
            <TableCell>
              <StatusBadge status={row.status} />
            </TableCell>
            <TableCell>{formatDate(row.opened_at)}</TableCell>
            <TableCell align="end">
              {formatKurus(row.money.total_kurus)}
            </TableCell>
            <TableCell align="end">
              {formatKurus(row.money.balance_kurus)}
            </TableCell>
            <TableCell>
              <PaymentChip row={row} />
            </TableCell>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}

/** S14 İş emirleri (FR-21): arama, durum, açılış günü ve ödeme süzgeci. */
export function WorkOrdersPage() {
  const [filters, setFilters] = useState<WorkOrderFilters>({ page: 1 });
  const set = (change: WorkOrderFilters) =>
    setFilters((current) => ({ ...current, page: 1, ...change }));
  const state = usePaged(
    () => fetchWorkOrderList(filters),
    JSON.stringify(filters),
  );
  return (
    <div className={pageStyles.body}>
      <h1 className={pageStyles.pageTitle}>İş emirleri</h1>
      <div className={styles.filters}>
        <SearchField
          label="Plaka, müşteri ya da telefon"
          value={filters.q ?? ""}
          onChange={(q) => set({ q })}
        />
        <Select
          label="Durum"
          options={STATUS_OPTIONS}
          value={filters.status ?? ""}
          onChange={(event) => set({ status: event.target.value })}
        />
        <Select
          label="Ödeme"
          options={PAID_OPTIONS}
          value={filters.paid ?? ""}
          onChange={(event) => set({ paid: event.target.value })}
        />
        <DateTimeField
          kind="date"
          label="Açılış başı"
          value={filters.date_from ?? ""}
          onChange={(event) => set({ date_from: event.target.value })}
        />
        <DateTimeField
          kind="date"
          label="Açılış sonu"
          value={filters.date_to ?? ""}
          onChange={(event) => set({ date_to: event.target.value })}
        />
      </div>
      <ListBody
        state={state}
        empty="Süzgeçlere uyan iş emri yok."
        onPage={(page) => setFilters((current) => ({ ...current, page }))}
      >
        {(data) => <WorkOrderTable data={data} />}
      </ListBody>
    </div>
  );
}

function VehicleTable({ data }: { data: VehiclePage }) {
  return (
    <Table caption="Araçlar" hideCaption>
      <thead>
        <tr>
          <TableCell kind="header">Plaka</TableCell>
          <TableCell kind="header">Araç</TableCell>
          <TableCell kind="header">Sahibi</TableCell>
          <TableCell kind="header" align="end">
            Son km
          </TableCell>
          <TableCell kind="header">Açık iş emri</TableCell>
          <TableCell kind="header">Son ziyaret</TableCell>
        </tr>
      </thead>
      <tbody>
        {data.rows.map((row) => (
          <tr key={row.id}>
            <TableCell>
              <Link
                to={`/araclar/${row.id}`}
                className={pageStyles.link}
                aria-label={`Araç kartı ${row.plate}`}
              >
                <LicensePlate
                  plate={row.plate}
                  size="md"
                  region={row.plate_foreign ? "foreign" : "tr"}
                />
              </Link>
            </TableCell>
            <TableCell>{row.vehicle}</TableCell>
            <TableCell>
              <Link
                to={`/musteriler/${row.customer_id}`}
                className={pageStyles.link}
              >
                {row.customer_name}
              </Link>
            </TableCell>
            <TableCell align="end">
              {row.last_km === null ? "—" : formatKm(row.last_km)}
            </TableCell>
            <TableCell>
              {row.open_order_id !== null && row.open_order_status && (
                <span className={styles.inline}>
                  <Link
                    to={`/is-emirleri/${row.open_order_id}`}
                    className={pageStyles.link}
                  >
                    {row.open_order_number}
                  </Link>
                  <StatusBadge status={row.open_order_status} />
                </span>
              )}
            </TableCell>
            <TableCell>
              {row.last_visit ? formatDate(row.last_visit) : "—"}
            </TableCell>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}

/** S15 Araçlar (FR-21). */
export function VehiclesPage() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const state = usePaged(
    () => fetchVehicleList(q, page),
    JSON.stringify([q, page]),
  );
  return (
    <div className={pageStyles.body}>
      <h1 className={pageStyles.pageTitle}>Araçlar</h1>
      <div className={styles.filters}>
        <SearchField
          label="Plaka, müşteri ya da telefon"
          value={q}
          onChange={(value) => {
            setQ(value);
            setPage(1);
          }}
        />
      </div>
      <ListBody state={state} empty="Aramaya uyan araç yok." onPage={setPage}>
        {(data) => <VehicleTable data={data} />}
      </ListBody>
    </div>
  );
}

const KIND_LABELS = { person: "Kişi", company: "Şirket" } as const;

function CustomerTable({ data }: { data: CustomerPage }) {
  return (
    <Table caption="Müşteriler" hideCaption>
      <thead>
        <tr>
          <TableCell kind="header">Müşteri</TableCell>
          <TableCell kind="header">Tür</TableCell>
          <TableCell kind="header">Telefon</TableCell>
          <TableCell kind="header" align="end">
            Araç
          </TableCell>
          <TableCell kind="header" align="end">
            Açık iş
          </TableCell>
          <TableCell kind="header" align="end">
            Bakiye
          </TableCell>
        </tr>
      </thead>
      <tbody>
        {data.rows.map((row) => (
          <tr key={row.id}>
            <TableCell>
              <Link to={`/musteriler/${row.id}`} className={pageStyles.link}>
                {row.full_name}
              </Link>
            </TableCell>
            <TableCell>{KIND_LABELS[row.kind]}</TableCell>
            <TableCell>{row.phone_masked}</TableCell>
            <TableCell align="end">{row.vehicle_count}</TableCell>
            <TableCell align="end">{row.open_orders}</TableCell>
            <TableCell align="end">{formatKurus(row.balance_kurus)}</TableCell>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}

/** S16 Müşteriler (FR-21). */
export function CustomersPage() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const state = usePaged(
    () => fetchCustomerList(q, page),
    JSON.stringify([q, page]),
  );
  return (
    <div className={pageStyles.body}>
      <h1 className={pageStyles.pageTitle}>Müşteriler</h1>
      <div className={styles.filters}>
        <SearchField
          label="Ad ya da telefon"
          value={q}
          onChange={(value) => {
            setQ(value);
            setPage(1);
          }}
        />
      </div>
      <ListBody
        state={state}
        empty="Aramaya uyan müşteri yok."
        onPage={setPage}
      >
        {(data) => <CustomerTable data={data} />}
      </ListBody>
    </div>
  );
}
