import { ArrowLeft, Check, Printer, TriangleAlert } from "lucide-react";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useOutletContext, useParams } from "react-router";
import { ApiError, errorMessage } from "../../api/client";
import {
  closeWorkOrder,
  fetchDelivery,
  slipSignatureUrl,
  type DeliveryOut,
  type SlipOut,
} from "../../api/delivery";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { DateTimeField } from "../../components/DateTimeField/DateTimeField";
import {
  KeyValueList,
  KeyValueRow,
} from "../../components/KeyValueRow/KeyValueRow";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { TextField } from "../../components/TextField/TextField";
import {
  closingChecklist,
  MISSING_LABELS,
  parseKm,
  type ChecklistRow,
  type Receiver,
} from "./closingChecklist";
import styles from "./DeliveryPage.module.css";
import { ReceiverDialog } from "./ReceiverDialog";
import type { StaffContext } from "./StaffLayout";
import pageStyles from "./StaffPage.module.css";
import { formatKm } from "./useVehicleCard";
import { formatDateTime, formatKurus, formatQuantity } from "./workOrderFormat";

type Loaded =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; view: DeliveryOut }
  | { kind: "failed"; id: string; message: string };

const KM_TEXT_INVALID = "Km'yi rakamla yazın (ör. 84.270).";

/** "2027-03-12" -> "12.03.2027" */
const formatDay = (day: string) => day.split("-").reverse().join(".");

/** data URL'den yalnız base64 kısmı; sunucu "data:" önekini beklemez. */
const base64 = (dataUrl: string) => dataUrl.slice(dataUrl.indexOf(",") + 1);

function useDelivery(id: string) {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    fetchDelivery(id).then(
      (view) => active && setLoaded({ kind: "loaded", id, view }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id, attempt]);
  // Yanıt yalnız hâlâ açık olan iş emrine yazılır; adresteki kimlik ("07")
  // korunur. Başka iş emrine geçildiyse geç gelen yanıt yok sayılır.
  const apply = (view: DeliveryOut) =>
    setLoaded((previous) =>
      previous.id === id && Number(id) === view.work_order_id
        ? { kind: "loaded", id, view }
        : previous,
    );
  const current: Loaded = loaded.id === id ? loaded : { kind: "loading", id };
  return { loaded: current, apply, reload: () => setAttempt((n) => n + 1) };
}

/**
 * Teslim ve kapanış (S6; UC-07, FR-14, FR-19, FR-32). Danışman kapanış
 * kontrolünü (KT-3) tamamlar: çıkış km, sonraki bakım, teslim alanın adı,
 * beyanı ve imzası. "İşi kapat ve teslim et" iş emrini Teslim edildi'ye alır
 * ve servis fişini üretir. Teslimden sonra sayfa kayıtlı fişi gösterir ve fiş
 * tarayıcıdan yazdırılır. Tahsilat ve fatura kartları UC-09'un yeridir.
 */
export function DeliveryPage() {
  const { id = "" } = useParams();
  const { me } = useOutletContext<StaffContext>();
  if (!me.permissions.includes("manage_work_order")) {
    return <Navigate to={`/islerim/${id}`} replace />;
  }
  return <DeskDelivery id={id} />;
}

function DeskDelivery({ id }: { id: string }) {
  const { loaded, apply, reload } = useDelivery(id);
  if (loaded.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {loaded.message}
      </p>
    );
  }
  if (loaded.kind === "loading") {
    return <p className={pageStyles.muted}>Teslim bilgileri yükleniyor…</p>;
  }
  const { view } = loaded;
  return (
    <div className={styles.page}>
      <h1 className={pageStyles.pageTitle}>
        {`Teslim ve kapanış · ${view.number}`}
      </h1>
      <DeliveryHeader view={view} />
      {view.slip ? (
        <Columns view={view}>
          <SlipCard view={view} slip={view.slip} />
        </Columns>
      ) : (
        <ClosingForm view={view} onClosed={apply} onStale={reload} />
      )}
    </div>
  );
}

function DeliveryHeader({ view }: { view: DeliveryOut }) {
  const vehicle = [view.brand, view.model, view.model_year]
    .filter(Boolean)
    .join(" ");
  return (
    <section className={styles.header} aria-label="İş emri">
      <LicensePlate
        plate={view.plate}
        region={view.plate_foreign ? "foreign" : "tr"}
      />
      <p className={styles.headerTitle}>{`${vehicle} · ${view.owner_name}`}</p>
      <StatusBadge status={view.status} />
      <Link
        to={`/is-emirleri/${view.work_order_id}`}
        className={pageStyles.link}
      >
        <ArrowLeft className={pageStyles.linkIcon} aria-hidden />
        {`İş emri ${view.number}`}
      </Link>
    </section>
  );
}

/** Ana sütun ve yan sütun (Figma S6); yan sütun UC-09'un kartlarıdır. */
function Columns({
  view,
  children,
}: {
  view: DeliveryOut;
  children: ReactNode;
}) {
  return (
    <div className={styles.columns}>
      <div className={styles.main}>{children}</div>
      <div className={styles.side}>
        <Card padding="lg" title="Tahsilat">
          <KeyValueList>
            <KeyValueRow
              emphasis="strong"
              divider={false}
              label="Toplam (KDV dahil)"
              value={formatKurus(view.totals.total_kurus)}
            />
          </KeyValueList>
          <p className={styles.note}>
            Tahsilat kaydı sonraki sürümde bu karta gelecek. Açık bakiye teslimi
            engellemez.
          </p>
        </Card>
        <Card padding="lg" title="Fatura">
          <p className={styles.note}>
            Fatura teslimden sonra servis fişinden oluşturulacak; sonraki
            sürümde bu karta gelecek.
          </p>
        </Card>
      </div>
    </div>
  );
}

type FieldErrors = Partial<
  Record<"km_out" | "next_service_km" | "next_service_date", string>
>;

/** Sunucunun alan hatası alanın altında, diğer hatalar eylem çubuğunda. */
function toErrors(error: unknown): { fields: FieldErrors; general?: string } {
  if (
    error instanceof ApiError &&
    (error.field === "km_out" ||
      error.field === "next_service_km" ||
      error.field === "next_service_date")
  ) {
    return { fields: { [error.field]: error.message } };
  }
  return { fields: {}, general: errorMessage(error) };
}

function ClosingForm({
  view,
  onClosed,
  onStale,
}: {
  view: DeliveryOut;
  onClosed: (view: DeliveryOut) => void;
  onStale: () => void;
}) {
  const [kmText, setKmText] = useState("");
  const [nextKmText, setNextKmText] = useState("");
  const [nextDate, setNextDate] = useState("");
  const [receiver, setReceiver] = useState<Receiver | null>(null);
  const [signing, setSigning] = useState(false);
  const [sending, setSending] = useState(false);
  const [errors, setErrors] = useState<{
    fields: FieldErrors;
    general?: string;
  }>({ fields: {} });
  const kmOut = parseKm(kmText);
  const nextKm = parseKm(nextKmText);
  const rows = closingChecklist(
    view,
    Number.isNaN(kmOut) ? null : kmOut,
    receiver,
  );
  const missing = rows.filter((row) => !row.done);
  const formInvalid = Number.isNaN(nextKm);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (missing.length > 0 || formInvalid || receiver === null) {
      return;
    }
    setSending(true);
    setErrors({ fields: {} });
    try {
      onClosed(
        await closeWorkOrder(view.work_order_id, {
          km_out: kmOut,
          received_by_name: receiver.name,
          declaration_accepted: true,
          signature_png_base64: base64(receiver.png),
          next_service_km: nextKm,
          next_service_date: nextDate === "" ? null : nextDate,
        }),
      );
    } catch (failure) {
      setSending(false);
      if (failure instanceof ApiError && failure.status === 409) {
        onStale();
        return;
      }
      setErrors(toErrors(failure));
    }
  }

  return (
    <>
      <form className={styles.form} onSubmit={submit} noValidate>
        <Columns view={view}>
          <Card
            padding="lg"
            title="Kapanış kontrolü"
            subtitle="Hepsi tamamlanmadan iş kapatılamaz"
          >
            <ul className={styles.checklist}>
              {rows.map((row) => (
                <ChecklistItem
                  key={row.item}
                  row={row}
                  view={view}
                  onSign={() => setSigning(true)}
                />
              ))}
            </ul>
          </Card>
          <Card
            padding="lg"
            title="Servis fişi"
            subtitle="Onaylı kalemlerden üretilir; teslimde kilitlenir"
          >
            <SlipLines view={view} totals={view.totals} />
          </Card>
          <Card
            padding="lg"
            title="Çıkış km ve sonraki bakım"
            subtitle="Sonraki bakım isteğe bağlıdır; fişte ve araç kartında görünür"
          >
            <div className={styles.fields}>
              <TextField
                label="Çıkış km"
                inputMode="numeric"
                required
                value={kmText}
                onChange={(event) => setKmText(event.target.value)}
                helper={`Giriş km: ${formatKm(view.km_in)}`}
                liveErrorText={
                  Number.isNaN(kmOut) ? KM_TEXT_INVALID : undefined
                }
                errorText={errors.fields.km_out}
              />
              <TextField
                label="Sonraki bakım km"
                inputMode="numeric"
                value={nextKmText}
                onChange={(event) => setNextKmText(event.target.value)}
                helper="Çıkış km'sinden büyük olmalı"
                liveErrorText={
                  Number.isNaN(nextKm) ? KM_TEXT_INVALID : undefined
                }
                errorText={errors.fields.next_service_km}
              />
              <DateTimeField
                kind="date"
                label="Sonraki bakım tarihi"
                value={nextDate}
                onChange={(event) => setNextDate(event.target.value)}
                helper="Teslim gününden sonra olmalı"
                errorText={errors.fields.next_service_date}
              />
            </div>
          </Card>
        </Columns>
        <div className={styles.actionBar}>
          <ActionMessage missing={missing} general={errors.general} />
          <Button
            type="submit"
            label="İşi kapat ve teslim et"
            loading={sending}
            disabled={missing.length > 0 || formInvalid}
          />
        </div>
      </form>
      {/* Pencere formun dışındadır: içindeki Enter kapanışı göndermez. */}
      {signing && (
        <ReceiverDialog
          initialName={receiver?.name ?? ""}
          onClose={() => setSigning(false)}
          onSave={(next) => {
            setReceiver(next);
            setSigning(false);
          }}
        />
      )}
    </>
  );
}

function ActionMessage({
  missing,
  general,
}: {
  missing: ChecklistRow[];
  general?: string;
}) {
  if (general) {
    return (
      <p role="alert" className={styles.actionError}>
        <TriangleAlert className={styles.actionIcon} aria-hidden />
        {general}
      </p>
    );
  }
  if (missing.length === 0) {
    return <p className={styles.actionReady}>Kontroller tamam.</p>;
  }
  return (
    <p className={styles.actionError} aria-live="polite">
      <TriangleAlert className={styles.actionIcon} aria-hidden />
      {`${missing.length} kontrol eksik: ${missing
        .map((row) => MISSING_LABELS[row.item])
        .join(", ")}`}
    </p>
  );
}

function ChecklistItem({
  row,
  view,
  onSign,
}: {
  row: ChecklistRow;
  view: DeliveryOut;
  onSign: () => void;
}) {
  const Marker = row.done ? Check : TriangleAlert;
  return (
    <li className={styles.item} data-done={row.done || undefined}>
      <span className={styles.marker} aria-hidden>
        <Marker className={styles.markerIcon} />
      </span>
      <span className={styles.itemText}>
        <span className={styles.itemTitle}>
          {row.title}
          <span className={pageStyles.pageTitle}>
            {row.done ? " (tamam)" : " (eksik)"}
          </span>
        </span>
        <span className={styles.itemMeta}>{row.meta}</span>
      </span>
      {row.item === "receiver" && (
        <Button
          variant="secondary"
          label={row.done ? "Yeniden imzala" : "İmza al"}
          onClick={onSign}
        />
      )}
      {row.item === "no_proposed" && !row.done && (
        <Link
          to={`/is-emirleri/${view.work_order_id}`}
          className={pageStyles.linkButton}
        >
          İş emrine git
        </Link>
      )}
    </li>
  );
}

/** Fişin kalemleri, tutarları ve ertelenen kalemler (BR-03, BR-09). */
function SlipLines({
  view,
  totals,
}: {
  view: DeliveryOut;
  totals: DeliveryOut["totals"];
}) {
  return (
    <>
      <KeyValueList>
        {view.approved.map((line) => (
          <KeyValueRow
            key={line.id}
            label={`${line.description} (${formatQuantity(line.quantity_x100)} ${line.unit})`}
            value={formatKurus(line.amounts?.total_kurus ?? 0)}
          />
        ))}
        <KeyValueRow label="Matrah" value={formatKurus(totals.net_kurus)} />
        <KeyValueRow label="KDV" value={formatKurus(totals.vat_kurus)} />
        <KeyValueRow
          emphasis="strong"
          divider={false}
          label="Toplam (KDV dahil)"
          value={formatKurus(totals.total_kurus)}
        />
      </KeyValueList>
      {view.deferred.length > 0 && (
        <p className={styles.note}>
          {`Ertelenen: ${view.deferred.map((line) => line.description).join(", ")} (${view.deferred.length} kalem) · fişe girmez, araç kartında "Ertelenen işler"de görünür`}
        </p>
      )}
    </>
  );
}

/** Kayıtlı servis fişi (FR-14): kilitli, imzalı, yazdırılabilir. */
function SlipCard({ view, slip }: { view: DeliveryOut; slip: SlipOut }) {
  return (
    <Card
      padding="lg"
      title={`Servis fişi · ${view.number}`}
      subtitle={`Teslim edildi: ${formatDateTime(slip.delivered_at)}`}
      action={
        <span className={styles.printAction}>
          <Button
            variant="secondary"
            icon={Printer}
            label="Yazdır"
            onClick={() => window.print()}
          />
        </span>
      }
    >
      <KeyValueList>
        <KeyValueRow label="Giriş km" value={formatKm(view.km_in)} />
        <KeyValueRow label="Çıkış km" value={formatKm(slip.km_out)} />
        <KeyValueRow
          label="Sonraki bakım km"
          value={slip.next_service_km && formatKm(slip.next_service_km)}
        />
        <KeyValueRow
          label="Sonraki bakım tarihi"
          value={slip.next_service_date && formatDay(slip.next_service_date)}
        />
        <KeyValueRow label="Teslim eden" value={slip.delivered_by_name} />
        <KeyValueRow
          label="Teslim alan"
          divider={false}
          value={slip.received_by_name}
        />
      </KeyValueList>
      <SlipLines view={view} totals={slip.totals} />
      <figure className={styles.signature}>
        <img
          src={slipSignatureUrl(view.work_order_id)}
          alt={`${slip.received_by_name} imzası`}
          className={styles.signatureImage}
        />
        <figcaption className={styles.note}>
          {`Teslim alan: ${slip.received_by_name} · beyanı onayladı`}
        </figcaption>
      </figure>
    </Card>
  );
}
