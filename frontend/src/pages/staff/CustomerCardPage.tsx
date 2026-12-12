import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { ApiError, errorMessage } from "../../api/client";
import {
  fetchCustomerCard,
  updateCustomer,
  type CustomerCard,
} from "../../api/lists";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import {
  KeyValueList,
  KeyValueRow,
} from "../../components/KeyValueRow/KeyValueRow";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { StatusBadge } from "../../components/StatusBadge/StatusBadge";
import { Table, TableCell } from "../../components/Table/Table";
import { TextField } from "../../components/TextField/TextField";
import { PAYMENT_STATUS } from "./PaymentCard";
import styles from "./CustomerCardPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDate } from "./useVehicleCard";
import { formatDateTime, formatKurus } from "./workOrderFormat";

type Loaded =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; card: CustomerCard }
  | { kind: "failed"; id: string; message: string };

const KIND_LABELS = { person: "Kişi", company: "Şirket" } as const;
const CONSENT_LABELS = { contact: "İletişim izni", campaign: "Kampanya izni" };

const consentText = (value: boolean, at: string | null | undefined) =>
  `${value ? "Var" : "Yok"}${at ? ` · ${formatDateTime(at)}` : ""}`;

/** S16b Müşteri kartı (FR-22): bilgiler, izinler, araçlar, iş emirleri, bakiye. */
export function CustomerCardPage() {
  const { id = "" } = useParams();
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading", id });
  useEffect(() => {
    let active = true;
    fetchCustomerCard(id).then(
      (card) => active && setLoaded({ kind: "loaded", id, card }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id]);
  const current: Loaded = loaded.id === id ? loaded : { kind: "loading", id };
  if (current.kind === "loading") {
    return <p className={pageStyles.muted}>Müşteri kartı yükleniyor.</p>;
  }
  if (current.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {current.message}
      </p>
    );
  }
  return (
    <CustomerDetails
      card={current.card}
      onChange={(card) => setLoaded({ kind: "loaded", id, card })}
    />
  );
}

function CustomerDetails({
  card,
  onChange,
}: {
  card: CustomerCard;
  onChange: (card: CustomerCard) => void;
}) {
  return (
    <div className={pageStyles.body}>
      <h1 className={pageStyles.pageTitle}>{card.full_name}</h1>
      <div className={styles.columns}>
        <CustomerForm card={card} onChange={onChange} />
        <Card padding="lg" title="Bakiye">
          <KeyValueList>
            <KeyValueRow
              emphasis="strong"
              label="Açık bakiye"
              value={formatKurus(card.balance_kurus)}
            />
            <KeyValueRow label="Tür" value={KIND_LABELS[card.kind]} />
            <KeyValueRow
              label="İletişim izni"
              value={consentText(card.contact_consent, card.contact_consent_at)}
            />
            <KeyValueRow
              label="Kampanya izni"
              value={consentText(
                card.campaign_consent,
                card.campaign_consent_at,
              )}
            />
            <KeyValueRow
              label="Müşteri kaydı"
              value={formatDate(card.created_at)}
            />
          </KeyValueList>
        </Card>
      </div>
      <Vehicles card={card} />
      <Orders card={card} />
      <ConsentHistory card={card} />
    </div>
  );
}

function CustomerForm({
  card,
  onChange,
}: {
  card: CustomerCard;
  onChange: (card: CustomerCard) => void;
}) {
  const [name, setName] = useState(card.full_name);
  const [phone, setPhone] = useState(card.phone);
  const [contact, setContact] = useState(card.contact_consent);
  const [campaign, setCampaign] = useState(card.campaign_consent);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [saved, setSaved] = useState(false);
  const [sending, setSending] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSending(true);
    setErrors({});
    setSaved(false);
    try {
      onChange(
        await updateCustomer(card.id, {
          full_name: name,
          phone,
          contact_consent: contact,
          campaign_consent: campaign,
        }),
      );
      setSaved(true);
    } catch (error) {
      const field = error instanceof ApiError ? error.field : undefined;
      setErrors({ [field ?? "general"]: errorMessage(error) });
    } finally {
      setSending(false);
    }
  };

  return (
    <Card padding="lg" title="Müşteri bilgisi">
      <form className={styles.form} onSubmit={submit} noValidate>
        <TextField
          label="Ad soyad"
          value={name}
          onChange={(event) => setName(event.target.value)}
          errorText={errors.full_name}
        />
        <TextField
          label="Telefon"
          inputMode="tel"
          value={phone}
          onChange={(event) => setPhone(event.target.value)}
          errorText={errors.phone}
        />
        <Checkbox
          label="İletişim izni (servis bilgilendirmesi)"
          checked={contact}
          onChange={(event) => setContact(event.target.checked)}
        />
        <Checkbox
          label="Kampanya izni (İYS)"
          checked={campaign}
          onChange={(event) => setCampaign(event.target.checked)}
        />
        {errors.general && (
          <p role="alert" className={pageStyles.alert}>
            {errors.general}
          </p>
        )}
        {saved && <p role="status">Müşteri bilgisi kaydedildi.</p>}
        <div>
          <Button type="submit" label="Kaydet" loading={sending} />
        </div>
      </form>
    </Card>
  );
}

function Vehicles({ card }: { card: CustomerCard }) {
  return (
    <Card padding="lg" title="Araçlar">
      <ul className={styles.vehicles}>
        {card.vehicles.map((vehicle) => (
          <li key={vehicle.id}>
            <Link
              to={`/araclar/${vehicle.id}`}
              className={styles.vehicle}
              aria-label={`Araç kartı ${vehicle.plate}`}
            >
              <LicensePlate
                plate={vehicle.plate}
                region={vehicle.plate_foreign ? "foreign" : "tr"}
              />
              <span>{vehicle.vehicle}</span>
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Orders({ card }: { card: CustomerCard }) {
  if (card.work_orders.length === 0) {
    return (
      <Card padding="lg" title="İş emirleri">
        <p className={pageStyles.muted}>Bu müşterinin iş emri yok.</p>
      </Card>
    );
  }
  return (
    <Card padding="lg" title="İş emirleri">
      <Table caption="Müşterinin iş emirleri" hideCaption>
        <thead>
          <tr>
            <TableCell kind="header">İş emri</TableCell>
            <TableCell kind="header">Plaka</TableCell>
            <TableCell kind="header">Durum</TableCell>
            <TableCell kind="header">Açılış</TableCell>
            <TableCell kind="header" align="end">
              Kalan
            </TableCell>
            <TableCell kind="header">Ödeme</TableCell>
          </tr>
        </thead>
        <tbody>
          {card.work_orders.map((row) => (
            <tr key={row.id}>
              <TableCell>
                <Link to={`/is-emirleri/${row.id}`} className={pageStyles.link}>
                  {row.number}
                </Link>
              </TableCell>
              <TableCell>{row.plate}</TableCell>
              <TableCell>
                <StatusBadge status={row.status} />
              </TableCell>
              <TableCell>{formatDate(row.opened_at)}</TableCell>
              <TableCell align="end">
                {formatKurus(row.money.balance_kurus)}
              </TableCell>
              <TableCell>{PAYMENT_STATUS[row.money.status].label}</TableCell>
            </tr>
          ))}
        </tbody>
      </Table>
    </Card>
  );
}

function ConsentHistory({ card }: { card: CustomerCard }) {
  if (card.consent_history.length === 0) {
    return null;
  }
  return (
    <Card padding="lg" title="İzin geçmişi">
      <ul className={styles.history}>
        {card.consent_history.map((change, index) => (
          <li key={`${change.kind}-${change.changed_at}-${index}`}>
            {CONSENT_LABELS[change.kind as keyof typeof CONSENT_LABELS]}:{" "}
            {change.value ? "verildi" : "geri alındı"} ·{" "}
            {formatDateTime(change.changed_at)}
          </li>
        ))}
      </ul>
    </Card>
  );
}
