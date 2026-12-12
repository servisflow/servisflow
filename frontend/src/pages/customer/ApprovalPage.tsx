import { Check } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { useParams } from "react-router";
import {
  customerPhotoUrl,
  fetchCustomerView,
  fetchShopContact,
  type CustomerLine,
  type CustomerView,
  type DecisionIn,
  type ShopContact,
} from "../../api/approvals";
import { errorMessage } from "../../api/client";
import {
  ApprovalItem,
  type ApprovalItemLine,
} from "../../components/ApprovalItem/ApprovalItem";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import {
  CustomerPageShell,
  dialable,
} from "../../components/CustomerPageShell/CustomerPageShell";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import type { Decision } from "../../labels";
import { formatKurus } from "../staff/workOrderFormat";
import styles from "./ApprovalPage.module.css";
import { SignatureSheet } from "./SignatureSheet";
import { DeliverySummary, StatusPage } from "./StatusPages";

/** Sayfanın üstündeki duyuru: gönderimden sonra teşekkür ya da çakışma mesajı. */
type Notice = { kind: "thanks" } | { kind: "conflict"; message: string };

type Screen =
  | { kind: "loading" }
  | { kind: "invalid"; message: string; shop?: ShopContact }
  | { kind: "ready"; view: CustomerView; notice?: Notice };

type Decisions = Partial<Record<number, Decision>>;

const SHOP_FALLBACK = "Servisimiz";

const sum = (lines: CustomerLine[]) =>
  lines.reduce((total, line) => total + line.total_kurus, 0);

/** Müşterinin şimdi karar vereceği kalemler: yalnız önerilenler, karar açıkken. */
function openLines(view: CustomerView) {
  if (!view.decision_open) {
    return [];
  }
  return [...view.findings.flatMap((f) => f.lines), ...view.other_lines].filter(
    (line) => line.approval_status === "proposed",
  );
}

/** Eylem çubuğunun özeti: kayıtlı onaylı toplam ve şimdi onaylananlar (BR-10). */
function tallyOf(lines: CustomerLine[], decisions: Decisions, base: number) {
  const tally = { total: base, approved: 0, deferred: 0, undecided: 0 };
  for (const line of lines) {
    const decision = decisions[line.id];
    if (decision === "approved") {
      tally.total += line.total_kurus;
      tally.approved += 1;
    } else if (decision === "deferred") {
      tally.deferred += 1;
    } else {
      tally.undecided += 1;
    }
  }
  return tally;
}

/**
 * Linkin yüklenmesi. Geçersiz linkte (4a) yalnız sunucunun genel mesajı ve
 * servisin adı ve telefonu gösterilir; iş emri bilgisi istenmez.
 */
function useCustomerLink(token: string) {
  const [screen, setScreen] = useState<Screen>({ kind: "loading" });
  useEffect(() => {
    let active = true;
    fetchCustomerView(token).then(
      (view) => active && setScreen({ kind: "ready", view }),
      (error: unknown) => {
        if (!active) {
          return;
        }
        setScreen({ kind: "invalid", message: errorMessage(error) });
        fetchShopContact().then(
          (shop) =>
            active &&
            setScreen((current) =>
              current.kind === "invalid" ? { ...current, shop } : current,
            ),
          () => undefined,
        );
      },
    );
    return () => {
      active = false;
    };
  }, [token]);

  const show = (view: CustomerView, notice: Notice) =>
    setScreen({ kind: "ready", view, notice });
  /** Başka kanalın kararı önce geldi (409): kayıtlı kararlar yeniden okunur. */
  const reload = (message: string) =>
    fetchCustomerView(token).then(
      (view) => show(view, { kind: "conflict", message }),
      (error: unknown) =>
        setScreen({ kind: "invalid", message: errorMessage(error) }),
    );
  return { screen, show, reload };
}

/**
 * Müşteri onay sayfası (S9, S9b; UC-06): araç sahibi linkle açar, giriş
 * yapmaz. Her önerilen kalem için "Onayla" ya da "Şimdilik değil" seçer,
 * adını yazıp imzalayarak gönderir (FR-12, FR-13). Fiyatlar KDV dahildir.
 */
export function ApprovalPage() {
  const { token = "" } = useParams();
  const { screen, show, reload } = useCustomerLink(token);
  switch (screen.kind) {
    case "loading":
      return (
        <p role="status" className={styles.loading}>
          Sayfa yükleniyor…
        </p>
      );
    case "invalid":
      return <InvalidLink message={screen.message} shop={screen.shop} />;
    case "ready":
      // Teslimden sonra özet (S22); karar yoksa durum sayfası (S10).
      if (screen.view.status === "delivered") {
        return <DeliverySummary view={screen.view} token={token} />;
      }
      if (!screen.view.decision_open && !screen.notice) {
        return <StatusPage view={screen.view} />;
      }
      return (
        <CustomerApproval
          token={token}
          view={screen.view}
          notice={screen.notice}
          onDone={(view) => show(view, { kind: "thanks" })}
          onConflict={reload}
        />
      );
  }
}

/** Geçersiz link (4a): genel mesaj, servisin adı ve aranabilir telefonu. */
function InvalidLink({
  message,
  shop,
}: {
  message: string;
  shop: ShopContact | undefined;
}) {
  const phone = shop?.phone ?? undefined;
  return (
    <CustomerPageShell shopName={shop?.name ?? SHOP_FALLBACK} phone={phone}>
      <Banner tone="warning">{message}</Banner>
      {phone && (
        <p className={styles.text}>
          {"Servisin telefonu: "}
          <a href={`tel:${dialable(phone)}`} className={styles.phoneLink}>
            {phone}
          </a>
        </p>
      )}
    </CustomerPageShell>
  );
}

function CustomerApproval({
  token,
  view,
  notice,
  onDone,
  onConflict,
}: {
  token: string;
  view: CustomerView;
  notice: Notice | undefined;
  onDone: (view: CustomerView) => void;
  onConflict: (message: string) => void;
}) {
  const [decisions, setDecisions] = useState<Decisions>({});
  const [signing, setSigning] = useState(false);
  const open = openLines(view);
  const tally = tallyOf(open, decisions, view.approved_total_kurus);
  const decide = (lineId: number, decision: Decision) =>
    setDecisions((current) => ({ ...current, [lineId]: decision }));
  const chosen: DecisionIn[] = open.flatMap((line) => {
    const decision = decisions[line.id];
    return decision ? [{ line_id: line.id, decision }] : [];
  });
  return (
    <CustomerPageShell
      shopName={view.shop_name}
      shopMeta={[view.shop_district, "ServisFlow ile"]
        .filter(Boolean)
        .join(" · ")}
      phone={view.shop_phone ?? undefined}
      actionBar={
        view.decision_open && (
          <ActionBar tally={tally} onSign={() => setSigning(true)} />
        )
      }
    >
      <PageNotice notice={notice} decisionOpen={view.decision_open} />
      <Intro view={view} />
      <Proposals
        token={token}
        view={view}
        decisions={decisions}
        onDecide={decide}
      />
      <p className={styles.footnote}>
        Fiyatlara KDV dahildir. Ertelediğiniz işleri bir sonraki ziyaretinizde
        hatırlatırız. Sorunuz varsa yukarıdan servisi arayabilirsiniz.
      </p>
      {signing && (
        <SignatureSheet
          token={token}
          decisions={chosen}
          offerRound={view.offer_round ?? 0}
          onClose={() => setSigning(false)}
          onDone={(next) => {
            setSigning(false);
            onDone(next);
          }}
          onConflict={(message) => {
            setSigning(false);
            setDecisions({});
            void onConflict(message);
          }}
        />
      )}
    </CustomerPageShell>
  );
}

function PageNotice({
  notice,
  decisionOpen,
}: {
  notice: Notice | undefined;
  decisionOpen: boolean;
}) {
  if (notice?.kind === "thanks") {
    return (
      <Banner tone="success" title="Kararınız alındı">
        Teşekkürler. Kararlarınız servise iletildi; servis onayladığınız işlere
        başlayacak.
      </Banner>
    );
  }
  if (notice?.kind === "conflict") {
    return <Banner tone="warning">{notice.message}</Banner>;
  }
  if (!decisionOpen) {
    return (
      <Banner tone="info">
        Şu anda karar vermeniz gereken bir iş yok. Kayıtlı kararlarınız
        aşağıdadır.
      </Banner>
    );
  }
  return null;
}

/** Selam, araç, şikâyet ve kabulde onaylanan işler (Figma S9 üst bölüm). */
function Intro({ view }: { view: CustomerView }) {
  return (
    <>
      <div className={styles.greeting}>
        <h1 className={styles.title}>{`Merhaba ${view.owner_first_name},`}</h1>
        <p className={styles.intro}>
          Ustamız aracınızı inceledi. Önerileri fotoğraflarıyla görüp her birine
          ayrı ayrı karar verebilirsiniz.
        </p>
      </div>
      <div className={styles.vehicle}>
        <LicensePlate
          plate={view.plate}
          region={view.plate_foreign ? "foreign" : "tr"}
        />
        <span className={styles.vehicleName}>{view.vehicle}</span>
      </div>
      <div className={styles.complaint}>
        <span className={styles.complaintLabel}>Sizin şikâyetiniz</span>
        <p className={styles.complaintText}>{`“${view.complaint}”`}</p>
      </div>
      {view.accepted.length > 0 && (
        <p className={styles.accepted}>
          <Check className={styles.acceptedIcon} aria-hidden />
          <span className={styles.acceptedText}>
            {`Kabulde onayladığınız: ${view.accepted.map((line) => line.description).join(", ")}`}
          </span>
          <span className={styles.acceptedPrice}>
            {formatKurus(sum(view.accepted))}
          </span>
        </p>
      )}
    </>
  );
}

/** Kalemin kartta görünümü: karar açıksa düğmeler, değilse kayıtlı durum. */
function itemLine(
  line: CustomerLine,
  decisions: Decisions,
  decisionOpen: boolean,
): ApprovalItemLine {
  const base = {
    id: line.id,
    description: line.description,
    price: formatKurus(line.total_kurus),
  };
  return decisionOpen && line.approval_status === "proposed"
    ? { ...base, open: true, decision: decisions[line.id] }
    : { ...base, open: false, status: line.approval_status };
}

/** Bulgu kartları ve bulguya bağlı olmayan "Diğer öneriler" kartı. */
function Proposals({
  token,
  view,
  decisions,
  onDecide,
}: {
  token: string;
  view: CustomerView;
  decisions: Decisions;
  onDecide: (lineId: number, decision: Decision) => void;
}) {
  const lines = (items: CustomerLine[]) =>
    items.map((line) => itemLine(line, decisions, view.decision_open));
  return (
    <>
      {view.findings.map((finding, index) => {
        const label = `Bulgu ${index + 1}`;
        return (
          <ApprovalItem
            key={finding.id}
            label={label}
            level={finding.color}
            price={
              finding.lines.length > 0
                ? formatKurus(sum(finding.lines))
                : undefined
            }
            note={finding.note}
            photos={finding.photo_ids.map((photoId, photo) => ({
              src: customerPhotoUrl(token, photoId),
              alt: `${label} fotoğraf ${photo + 1}`,
              caption: `Fotoğraf ${photo + 1}`,
            }))}
            lines={lines(finding.lines)}
            onDecide={onDecide}
          />
        );
      })}
      {view.other_lines.length > 0 && (
        <ApprovalItem
          label="Diğer öneriler"
          price={formatKurus(sum(view.other_lines))}
          lines={lines(view.other_lines)}
          onDecide={onDecide}
        />
      )}
    </>
  );
}

/** Sabit eylem çubuğu: onaylanan toplam, sayılar ve "Onayla ve imzala" (5a). */
function ActionBar({
  tally,
  onSign,
}: {
  tally: ReturnType<typeof tallyOf>;
  onSign: () => void;
}) {
  const waiting = tally.undecided > 0;
  const labelId = useId();
  const hintId = useId();
  return (
    <>
      <div className={styles.summary}>
        <span id={labelId} className={styles.summaryLabel}>
          Onaylanan toplam
        </span>
        <span className={styles.summaryCounts}>
          {`${tally.approved} onaylı · ${tally.deferred} ertelendi`}
        </span>
        <output aria-labelledby={labelId} className={styles.summaryAmount}>
          {formatKurus(tally.total)}
        </output>
      </div>
      {waiting && (
        <p id={hintId} className={styles.hint}>
          {`Karar bekleyen ${tally.undecided} kalem var. Her kalem için Onayla ya da Şimdilik değil seçin.`}
        </p>
      )}
      <Button
        size="lg"
        label="Onayla ve imzala"
        disabled={waiting}
        aria-describedby={waiting ? hintId : undefined}
        onClick={onSign}
      />
    </>
  );
}
