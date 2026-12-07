import { UserPlus } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { errorMessage } from "../../api/client";
import {
  addStaff,
  changeRole,
  deactivateStaff,
  listStaff,
  type StaffOut,
} from "../../api/staff";
import { Button } from "../../components/Button/Button";
import { Select } from "../../components/Select/Select";
import { TextField } from "../../components/TextField/TextField";
import { ROLE_LABELS, type Role } from "../../labels";
import { NoticeLine, type Notice } from "./NoticeLine";
import styles from "./SettingsPage.module.css";

const ROLE_OPTIONS = (["advisor", "technician", "manager"] as const).map(
  (role) => ({ value: role, label: ROLE_LABELS[role] }),
);

function statusText(staff: StaffOut) {
  if (!staff.active) {
    return "Pasif";
  }
  return staff.must_change_password ? "Aktif, geçici parola" : "Aktif";
}

type Actions = {
  onRole: (staff: StaffOut, role: Role) => Promise<void>;
  onDeactivate: (staff: StaffOut) => Promise<void>;
};

/**
 * Personel listesi ve ekleme (FR-02). Personel silinmez, pasifleştirilir
 * (BR-16). Son aktif yöneticiyi sunucu korur; mesajı olduğu gibi gösterilir.
 */
export function StaffSection() {
  const [staff, setStaff] = useState<StaffOut[]>();
  const [notice, setNotice] = useState<Notice>();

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

  const actions: Actions = {
    onRole: (row, role) =>
      run(
        () => changeRole(row.id, role),
        `Rol değişti: ${row.full_name}, ${ROLE_LABELS[role]}.`,
      ),
    onDeactivate: (row) =>
      run(() => deactivateStaff(row.id), `Pasifleştirildi: ${row.full_name}.`),
  };

  function handleAdded(added: StaffOut) {
    setStaff((rows) => [...(rows ?? []), added]);
    setNotice({
      kind: "success",
      text: `Personel eklendi: ${added.full_name}. İlk girişte parolasını değiştirecek.`,
    });
  }

  return (
    <section
      className={styles.section}
      aria-labelledby="personel"
      aria-busy={staff === undefined}
    >
      <h2 id="personel" className={styles.sectionTitle}>
        Personel
      </h2>
      <NoticeLine notice={notice} />
      {staff && <StaffTable staff={staff} actions={actions} />}
      <AddStaffForm onAdded={handleAdded} />
    </section>
  );
}

function StaffTable({
  staff,
  actions,
}: {
  staff: StaffOut[];
  actions: Actions;
}) {
  return (
    <div className={styles.tableScroll}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Ad soyad</th>
            <th scope="col">Kullanıcı adı</th>
            <th scope="col">Rol</th>
            <th scope="col">Durum</th>
            <th scope="col">İşlem</th>
          </tr>
        </thead>
        <tbody>
          {staff.map((row) => (
            <StaffRow key={row.id} row={row} actions={actions} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StaffRow({ row, actions }: { row: StaffOut; actions: Actions }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  async function act(action: () => Promise<void>) {
    setBusy(true);
    await action();
    setBusy(false);
    setConfirming(false);
  }

  return (
    <tr>
      <th scope="row" className={styles.rowName}>
        {row.full_name}
      </th>
      <td>{row.username}</td>
      <td>
        <Select
          label={`Rol: ${row.full_name}`}
          hideLabel
          options={ROLE_OPTIONS}
          value={row.role}
          disabled={!row.active || busy}
          onChange={(event) =>
            act(() => actions.onRole(row, event.target.value as Role))
          }
        />
      </td>
      <td>{statusText(row)}</td>
      <td>
        {row.active && !confirming && (
          <Button
            variant="secondary"
            label="Pasifleştir"
            aria-label={`Pasifleştir: ${row.full_name}`}
            onClick={() => setConfirming(true)}
          />
        )}
        {row.active && confirming && (
          <div className={styles.confirm}>
            <Button
              variant="danger"
              label="Evet, pasifleştir"
              aria-label={`Evet, pasifleştir: ${row.full_name}`}
              loading={busy}
              onClick={() => act(() => actions.onDeactivate(row))}
            />
            <Button
              variant="ghost"
              label="Vazgeç"
              onClick={() => setConfirming(false)}
            />
          </div>
        )}
      </td>
    </tr>
  );
}

function AddStaffForm({ onAdded }: { onAdded: (staff: StaffOut) => void }) {
  const [error, setError] = useState<string>();
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    setSaving(true);
    setError(undefined);
    try {
      onAdded(
        await addStaff({
          full_name: String(form.get("full_name")),
          username: String(form.get("username")),
          role: String(form.get("role")) as Role,
          temp_password: String(form.get("temp_password")),
        }),
      );
      formElement.reset();
    } catch (caught) {
      setError(errorMessage(caught));
    }
    setSaving(false);
  }

  return (
    <form
      className={styles.form}
      onSubmit={handleSubmit}
      aria-labelledby="personel-ekle"
    >
      <h3 id="personel-ekle" className={styles.subTitle}>
        Personel ekle
      </h3>
      {error && (
        <p role="alert" className={styles.alert}>
          {error}
        </p>
      )}
      <div className={styles.grid}>
        <TextField label="Ad soyad" name="full_name" required />
        <TextField
          label="Kullanıcı adı"
          name="username"
          autoComplete="off"
          helper="3–50 karakter."
          required
        />
        <Select label="Rol" name="role" options={ROLE_OPTIONS} />
        <TextField
          label="Geçici parola"
          name="temp_password"
          autoComplete="off"
          helper="8–128 karakter. Personel ilk girişte değiştirir."
          required
        />
      </div>
      <div className={styles.actions}>
        <Button
          type="submit"
          variant="secondary"
          icon={UserPlus}
          label="Personel ekle"
          loading={saving}
        />
      </div>
    </form>
  );
}
