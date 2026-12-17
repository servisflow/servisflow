import { CircleCheck, Lock, Minus, Plus } from "lucide-react";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { errorMessage } from "../../api/client";
import {
  activateStaff,
  addStaff,
  changeRole,
  deactivateStaff,
  listStaff,
  type StaffOut,
} from "../../api/staff";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Chip } from "../../components/Chip/Chip";
import { Dialog } from "../../components/Dialog/Dialog";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { Table, TableCell } from "../../components/Table/Table";
import { TextField } from "../../components/TextField/TextField";
import { ROLE_LABELS, type Role } from "../../labels";
import { NoticeLine, type Notice } from "./NoticeLine";
import styles from "./SettingsPage.module.css";
import { formatDateTime } from "./workOrderFormat";

// Figma S17d sırası: yönetici, danışman, teknisyen.
const ROLE_OPTIONS = (["manager", "advisor", "technician"] as const).map(
  (role) => ({ value: role, label: ROLE_LABELS[role] }),
);
const DEFAULT_ROLE: Role = "advisor";

/** Personelin durum çipi (Figma S17b); anlamı renk değil etiket verir. */
const STATUS_CHIPS = {
  active: { label: "Aktif", tone: "success", icon: CircleCheck },
  mustChange: { label: "Parola değişmeli", tone: "warning", icon: Lock },
  inactive: { label: "Pasif", tone: "neutral", icon: Minus },
} as const;

function statusOf(staff: StaffOut): keyof typeof STATUS_CHIPS {
  if (!staff.active) {
    return "inactive";
  }
  return staff.must_change_password ? "mustChange" : "active";
}

const isActiveManager = (staff: StaffOut) =>
  staff.active && staff.role === "manager";

/** Satırın ikinci satırı: kullanıcı adı ve teknisyenin uzmanlığı. */
const identityOf = (staff: StaffOut) =>
  [staff.username, staff.specialty].filter(Boolean).join(" · ");

const lastLoginOf = (staff: StaffOut) =>
  staff.last_login_at
    ? formatDateTime(staff.last_login_at)
    : "Hiç giriş yapmadı";

type Actions = {
  onEditRole: (staff: StaffOut) => void;
  onDeactivate: (staff: StaffOut) => Promise<void>;
  onActivate: (staff: StaffOut) => Promise<void>;
};

const SPECIALTY_LABEL = "Uzmanlık (teknisyende)";
const SPECIALTY_HELPER = "İsteğe bağlı · ör. fren ve süspansiyon";

/**
 * Personel sekmesi (FR-02; Figma S17b, S17d). Personel silinmez,
 * pasifleştirilir (BR-16). Tek aktif yönetici satırında pasifleştirme yerine
 * açıklama yazar; kuralı sunucu da korur ve mesajı olduğu gibi gösterilir.
 */
export function StaffSection() {
  const [staff, setStaff] = useState<StaffOut[]>();
  const [notice, setNotice] = useState<Notice>();
  const [adding, setAdding] = useState(false);
  const [roleEdit, setRoleEdit] = useState<StaffOut>();

  useEffect(() => {
    let active = true;
    listStaff().then(
      (rows) => active && setStaff(rows),
      (error: unknown) =>
        active && setNotice({ kind: "error", text: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, []);

  function replace(updated: StaffOut) {
    setStaff((rows) =>
      rows?.map((row) => (row.id === updated.id ? updated : row)),
    );
  }

  async function run(action: () => Promise<StaffOut>, success: string) {
    setNotice(undefined);
    try {
      replace(await action());
      setNotice({ kind: "success", text: success });
    } catch (error) {
      setNotice({ kind: "error", text: errorMessage(error) });
    }
  }

  const changeRoleOf = (row: StaffOut, role: Role, specialty: string) =>
    run(
      () => changeRole(row.id, role, specialty),
      `Rol değişti: ${row.full_name}, ${ROLE_LABELS[role]}.`,
    );

  const actions: Actions = {
    onEditRole: setRoleEdit,
    onDeactivate: (row) =>
      run(() => deactivateStaff(row.id), `Pasifleştirildi: ${row.full_name}.`),
    onActivate: (row) =>
      run(() => activateStaff(row.id), `Etkinleştirildi: ${row.full_name}.`),
  };

  function handleAdded(added: StaffOut) {
    setStaff((rows) => [...(rows ?? []), added]);
    setAdding(false);
    setNotice({
      kind: "success",
      text: `Personel eklendi: ${added.full_name}. İlk girişte parolasını değiştirecek.`,
    });
  }

  return (
    <div className={styles.staff} aria-busy={staff === undefined}>
      <div className={styles.toolbar}>
        <p className={styles.count}>
          {staff &&
            `${staff.length} personel · ${staff.filter((row) => row.active).length} aktif`}
        </p>
        <Button
          icon={Plus}
          label="Personel ekle"
          onClick={() => setAdding(true)}
        />
      </div>
      <NoticeLine notice={notice} />
      {staff && <StaffTable staff={staff} actions={actions} />}
      <Banner tone="info">
        Personel silinmez, pasifleştirilir. Pasif personel giriş yapamaz; pasif
        teknisyen atama listesinden çıkar. Son aktif servis sahibi
        pasifleştirilemez.
      </Banner>
      <AddStaffDialog
        open={adding}
        onClose={() => setAdding(false)}
        onAdded={handleAdded}
      />
      <RoleDialog
        row={roleEdit}
        onClose={() => setRoleEdit(undefined)}
        onSave={changeRoleOf}
      />
    </div>
  );
}

function StaffTable({
  staff,
  actions,
}: {
  staff: StaffOut[];
  actions: Actions;
}) {
  const lastManager = staff.filter(isActiveManager).length === 1;
  return (
    <Table caption="Personel" hideCaption>
      <thead>
        <tr>
          <TableCell kind="header">Personel · kullanıcı adı</TableCell>
          <TableCell kind="header">Rol</TableCell>
          <TableCell kind="header">Durum</TableCell>
          <TableCell kind="header">Son giriş</TableCell>
          <TableCell kind="header">Eylemler</TableCell>
        </tr>
      </thead>
      <tbody>
        {staff.map((row) => (
          <StaffRow
            key={row.id}
            row={row}
            protectedRow={lastManager && isActiveManager(row)}
            actions={actions}
          />
        ))}
      </tbody>
    </Table>
  );
}

function StaffRow({
  row,
  protectedRow,
  actions,
}: {
  row: StaffOut;
  /** Son aktif yönetici: pasifleştirilemez (BR-16). */
  protectedRow: boolean;
  actions: Actions;
}) {
  const chip = STATUS_CHIPS[statusOf(row)];
  return (
    <tr>
      <TableCell rowHeader secondaryText={identityOf(row)}>
        {row.full_name}
      </TableCell>
      <TableCell>{ROLE_LABELS[row.role]}</TableCell>
      <TableCell>
        <Chip label={chip.label} tone={chip.tone} icon={chip.icon} />
      </TableCell>
      <TableCell>{lastLoginOf(row)}</TableCell>
      <TableCell>
        {row.active ? (
          <RowActions row={row} protectedRow={protectedRow} actions={actions} />
        ) : (
          <ActivateButton row={row} actions={actions} />
        )}
      </TableCell>
    </tr>
  );
}

/** Pasif satırın tek eylemi: etkinleştirme onay istemez; geri alınabilir. */
function ActivateButton({ row, actions }: { row: StaffOut; actions: Actions }) {
  const [busy, setBusy] = useState(false);
  return (
    <Button
      variant="ghost"
      label="Etkinleştir"
      aria-label={`Etkinleştir: ${row.full_name}`}
      loading={busy}
      onClick={async () => {
        setBusy(true);
        await actions.onActivate(row);
        setBusy(false);
      }}
    />
  );
}

/** Aktif satırın eylemleri; pasifleştirme satır içinde onay ister. */
function RowActions({
  row,
  protectedRow,
  actions,
}: {
  row: StaffOut;
  protectedRow: boolean;
  actions: Actions;
}) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  async function deactivate() {
    setBusy(true);
    await actions.onDeactivate(row);
    setBusy(false);
    setConfirming(false);
  }

  if (confirming) {
    return (
      <div className={styles.rowActions}>
        <Button
          variant="danger"
          label="Evet, pasifleştir"
          aria-label={`Evet, pasifleştir: ${row.full_name}`}
          loading={busy}
          onClick={deactivate}
        />
        <Button
          variant="ghost"
          label="Vazgeç"
          onClick={() => setConfirming(false)}
        />
      </div>
    );
  }
  return (
    <div className={styles.rowActions}>
      <Button
        variant="ghost"
        label="Rol değiştir"
        aria-label={`Rol değiştir: ${row.full_name}`}
        onClick={() => actions.onEditRole(row)}
      />
      {protectedRow ? (
        <span className={styles.muted}>Son aktif servis sahibi</span>
      ) : (
        <Button
          variant="ghost"
          label="Pasifleştir"
          aria-label={`Pasifleştir: ${row.full_name}`}
          onClick={() => setConfirming(true)}
        />
      )}
    </div>
  );
}

/** Rol değiştirme penceresi; sonuç sekmenin bildirim bandında görünür. */
function RoleDialog({
  row,
  onClose,
  onSave,
}: {
  row: StaffOut | undefined;
  onClose: () => void;
  onSave: (row: StaffOut, role: Role, specialty: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState<Role>();
  const [specialtyDraft, setSpecialtyDraft] = useState<string>();
  const [saving, setSaving] = useState(false);
  const role = draft ?? row?.role ?? DEFAULT_ROLE;
  const specialty = specialtyDraft ?? row?.specialty ?? "";

  function close() {
    setDraft(undefined);
    setSpecialtyDraft(undefined);
    onClose();
  }

  async function save() {
    if (row === undefined) {
      return;
    }
    setSaving(true);
    // Teknisyen olmayan rolde uzmanlık boş gider ve silinir (FR-02).
    await onSave(row, role, role === "technician" ? specialty : "");
    setSaving(false);
    close();
  }

  return (
    <Dialog
      open={row !== undefined}
      onClose={close}
      title={row ? `Rol değiştir: ${row.full_name}` : "Rol değiştir"}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={close} />
          <Button label="Kaydet" loading={saving} onClick={save} />
        </>
      }
    >
      <SegmentedControl
        legend="Rol"
        name="role-change"
        options={ROLE_OPTIONS}
        value={role}
        onChange={setDraft}
        fullWidth
      />
      {role === "technician" && (
        <TextField
          label={SPECIALTY_LABEL}
          name="specialty-change"
          helper={SPECIALTY_HELPER}
          value={specialty}
          onChange={(event) => setSpecialtyDraft(event.target.value)}
        />
      )}
    </Dialog>
  );
}

/** Personel ekleme penceresi (Figma S17d). Hata formun içinde görünür. */
function AddStaffDialog({
  open,
  onClose,
  onAdded,
}: {
  open: boolean;
  onClose: () => void;
  onAdded: (staff: StaffOut) => void;
}) {
  const formId = useId();
  const formRef = useRef<HTMLFormElement>(null);
  const [error, setError] = useState<string>();
  const [saving, setSaving] = useState(false);
  const [role, setRole] = useState<Role>(DEFAULT_ROLE);

  function clear() {
    formRef.current?.reset();
    setRole(DEFAULT_ROLE);
    setError(undefined);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setError(undefined);
    try {
      onAdded(
        await addStaff({
          full_name: String(form.get("full_name")),
          username: String(form.get("username")),
          role,
          temp_password: String(form.get("temp_password")),
          specialty: String(form.get("specialty") ?? ""),
        }),
      );
      clear();
    } catch (caught) {
      setError(errorMessage(caught));
    }
    setSaving(false);
  }

  return (
    <Dialog
      open={open}
      onClose={() => {
        clear();
        onClose();
      }}
      title="Personel ekle"
      footer={
        <>
          <Button
            variant="secondary"
            label="Vazgeç"
            onClick={() => {
              clear();
              onClose();
            }}
          />
          <Button
            type="submit"
            form={formId}
            label="Personeli ekle"
            loading={saving}
          />
        </>
      }
    >
      <form
        id={formId}
        ref={formRef}
        aria-label="Personel ekle"
        className={styles.dialogForm}
        onSubmit={handleSubmit}
      >
        {error && <Banner tone="danger">{error}</Banner>}
        <div className={styles.dialogPair}>
          <TextField label="Ad soyad" name="full_name" required />
          <TextField
            label="Kullanıcı adı"
            name="username"
            autoComplete="off"
            helper="3–50 karakter."
            required
          />
        </div>
        <SegmentedControl
          legend="Rol"
          name="role"
          options={ROLE_OPTIONS}
          value={role}
          onChange={setRole}
          fullWidth
        />
        {role === "technician" && (
          <TextField
            label={SPECIALTY_LABEL}
            name="specialty"
            helper={SPECIALTY_HELPER}
          />
        )}
        <TextField
          label="Geçici parola"
          name="temp_password"
          autoComplete="off"
          helper="8–128 karakter. Personele siz iletin; ilk girişte değiştirir."
          required
        />
      </form>
    </Dialog>
  );
}
