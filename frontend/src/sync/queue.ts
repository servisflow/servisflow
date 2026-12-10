/**
 * Teknisyen telefonunun kuyruğu (UC-14; BR-23; KT-5; ADR-019).
 *
 * Öğeler sırayla, birer birer gönderilir. Bir öğe yalnız sunucu "kaydedildi"
 * deyince kuyruktan çıkar; reddedilen öğe nedeniyle kalır ve kuyruğu
 * durdurmaz. Ağ hatasında gönderim durur ve öğe kuyrukta kalır; aynı anahtarla
 * yeniden gönderilir (sunucu ikinci kez etki etmez, Ç1). Uygulama hiçbir öğeyi
 * kendiliğinden silmez (Ç3); silme yalnız onaylı "Telefondan sil" ile olur.
 * Durum geçişi bir öğe türü değildir (Ç4).
 */

export type SyncKind = "finding" | "timer_start" | "timer_pause" | "done";
export type RejectReason = "reassigned" | "status" | "rule";

export type QueueItem = {
  key: string;
  staffId: number;
  workOrderId: number;
  assignmentId: number;
  kind: SyncKind;
  sequence: number; // telefonun sayaç sırası (ADR-019 açık kararı)
  order: number; // kuyruktaki yer; "Yeniden dene" sona alır
  clientTime: string;
  label: string; // ekranda: "Bulgu: Ön balatalar 2 mm"
  fields: Record<string, string>;
  photos: Blob[];
  state: "pending" | "rejected";
  reason?: RejectReason;
  message?: string;
};

export type Outcome =
  | { result: "saved" }
  | { result: "rejected"; reason: RejectReason; message: string };

export interface QueueStore {
  all(): Promise<QueueItem[]>;
  put(item: QueueItem): Promise<void>;
  remove(key: string): Promise<void>;
}

/** Ağ hatası: sunucuya ulaşılamadı (istek ya da yanıt kayboldu). */
export class Offline extends Error {}
/** Oturum bitti: kuyruk durur, aynı teknisyen girince sürer. */
export class SessionEnded extends Error {}

export function memoryStore(): QueueStore {
  const items = new Map<string, QueueItem>();
  return {
    all: async () => [...items.values()],
    put: async (item) => {
      items.set(item.key, structuredClone(item));
    },
    remove: async (key) => {
      items.delete(key);
    },
  };
}

const byOrder = (a: QueueItem, b: QueueItem) => a.order - b.order;

export async function nextOrder(store: QueueStore) {
  const items = await store.all();
  return items.reduce((most, item) => Math.max(most, item.order), 0) + 1;
}

export type FlushResult = {
  saved: QueueItem[];
  rejected: QueueItem[];
  stopped: "offline" | "session" | null;
};

/**
 * Bekleyen öğeleri sırayla gönderir. Yalnız oturumdaki teknisyenin öğeleri
 * gider; başka personelin öğesi beklemede kalır.
 */
export async function flush(
  store: QueueStore,
  staffId: number,
  send: (item: QueueItem) => Promise<Outcome>,
): Promise<FlushResult> {
  const pending = (await store.all())
    .filter((item) => item.staffId === staffId && item.state === "pending")
    .sort(byOrder);
  const result: FlushResult = { saved: [], rejected: [], stopped: null };
  for (const item of pending) {
    let outcome: Outcome;
    try {
      outcome = await send(item);
    } catch (error) {
      if (error instanceof Offline) return { ...result, stopped: "offline" };
      if (error instanceof SessionEnded) {
        return { ...result, stopped: "session" };
      }
      outcome = {
        result: "rejected",
        reason: "rule",
        message: error instanceof Error ? error.message : String(error),
      };
    }
    if (outcome.result === "saved") {
      await store.remove(item.key);
      result.saved.push(item);
    } else {
      const rejected: QueueItem = {
        ...item,
        state: "rejected",
        reason: outcome.reason,
        message: outcome.message,
      };
      await store.put(rejected);
      result.rejected.push(rejected);
    }
  }
  return result;
}

/**
 * "Yeniden dene": öğeye güncel atama kimliği yazılır ve öğe kuyruğun sonuna
 * alınır; öne alınırsa arkadaki öğeler hiç gönderilmeyebilir (ADR-019).
 */
export async function retry(
  store: QueueStore,
  key: string,
  assignmentId: number,
) {
  const item = (await store.all()).find((entry) => entry.key === key);
  if (!item) return;
  await store.put({
    ...item,
    state: "pending",
    reason: undefined,
    message: undefined,
    assignmentId,
    order: await nextOrder(store),
  });
}
