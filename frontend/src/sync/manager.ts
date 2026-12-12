import { useEffect, useState, useSyncExternalStore } from "react";
import { ApiError, request } from "../api/client";
import {
  flush,
  memoryStore,
  nextOrder,
  Offline,
  retry as retryItem,
  SessionEnded,
  type Outcome,
  type QueueItem,
  type QueueStore,
  type SyncKind,
} from "./queue";

/**
 * Kuyruğun tarayıcıdaki sürücüsü (ADR-019): öğeler IndexedDB'de (fotoğraflar
 * Blob), bağlantı gelince sırayla gönderilir. IndexedDB yoksa (test ortamı)
 * bellek deposu kullanılır.
 */

const DB = "servisflow-sync";
const STORE = "items";
const CACHE = "cache";

function openDb() {
  return new Promise<IDBDatabase>((resolve, reject) => {
    const req = indexedDB.open(DB, 1);
    req.onupgradeneeded = () => {
      req.result.createObjectStore(STORE, { keyPath: "key" });
      req.result.createObjectStore(CACHE);
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function idbStore(): QueueStore {
  const open = openDb;
  const run = <T>(
    mode: IDBTransactionMode,
    work: (s: IDBObjectStore) => IDBRequest<T>,
  ) =>
    open().then(
      (db) =>
        new Promise<T>((resolve, reject) => {
          const req = work(db.transaction(STORE, mode).objectStore(STORE));
          req.onsuccess = () => resolve(req.result);
          req.onerror = () => reject(req.error);
        }),
    );
  return {
    all: () => run("readonly", (s) => s.getAll() as IDBRequest<QueueItem[]>),
    put: (item) => run("readwrite", (s) => s.put(item)).then(() => undefined),
    remove: (key) =>
      run("readwrite", (s) => s.delete(key)).then(() => undefined),
  };
}

const memoryCache = new Map<string, unknown>();

/**
 * Son görülen işin kopyası (S21: çevrimdışı okuma). IndexedDB yoksa bellekte.
 * Fiyat alanı yoktur (FR-10); oturum bilgisi saklanmaz (NFR-14).
 */
export async function cacheJob(id: string, value: unknown) {
  if (typeof indexedDB === "undefined") {
    memoryCache.set(id, value);
    return;
  }
  const db = await openDb();
  db.transaction(CACHE, "readwrite").objectStore(CACHE).put(value, id);
}

/** Çıkışta işlerin kopyası silinir; kuyruk öğeleri silinmez (BR-23). */
export async function clearJobCache() {
  memoryCache.clear();
  if (typeof indexedDB === "undefined") return;
  const db = await openDb();
  db.transaction(CACHE, "readwrite").objectStore(CACHE).clear();
}

export async function readCachedJob<T>(id: string): Promise<T | undefined> {
  if (typeof indexedDB === "undefined") return memoryCache.get(id) as T;
  const db = await openDb();
  return new Promise((resolve) => {
    const req = db.transaction(CACHE, "readonly").objectStore(CACHE).get(id);
    req.onsuccess = () => resolve(req.result as T | undefined);
    req.onerror = () => resolve(undefined);
  });
}

type SyncOut = {
  key: string;
  result: "saved" | "rejected";
  reason: "reassigned" | "status" | "rule" | null;
  message: string | null;
};

/** Öğeyi sunucuya gönderir; ağ hatası ve oturum sonu ayrı sınıflardır. */
async function send(item: QueueItem): Promise<Outcome> {
  const form = new FormData();
  form.set("key", item.key);
  form.set("kind", item.kind);
  form.set("work_order_id", String(item.workOrderId));
  form.set("assignment_id", String(item.assignmentId));
  form.set("sequence", String(item.sequence));
  form.set("client_time", item.clientTime);
  for (const [name, value] of Object.entries(item.fields)) {
    form.set(name, value);
  }
  item.photos.forEach((photo, i) =>
    form.append("photos", photo, `foto-${i + 1}.jpg`),
  );
  try {
    const out = await request<SyncOut>("POST", "/api/sync-items", form);
    return out.result === "saved"
      ? { result: "saved" }
      : {
          result: "rejected",
          reason: out.reason ?? "rule",
          message: out.message ?? "",
        };
  } catch (error) {
    if (error instanceof ApiError && error.status === 0) throw new Offline();
    if (error instanceof ApiError && error.status === 401) {
      throw new SessionEnded();
    }
    throw error;
  }
}

let lastSequence = 0;

/** Telefonun artan sıra numarası; sunucu eski sayaç öğesini reddeder. */
function nextSequence() {
  lastSequence = Math.max(Date.now(), lastSequence + 1);
  return lastSequence;
}

export type NewItem = {
  workOrderId: number;
  assignmentId: number;
  kind: SyncKind;
  label: string;
  fields?: Record<string, string>;
  photos?: Blob[];
};

type Snapshot = {
  items: QueueItem[];
  online: boolean;
  lastSync: string | null;
};

class SyncManager {
  private store: QueueStore =
    typeof indexedDB === "undefined" ? memoryStore() : idbStore();
  private listeners = new Set<() => void>();
  private savedListeners = new Set<(item: QueueItem) => void>();
  private staffId: number | null = null;
  private flushing = false;
  private delay = 5_000;
  private timer: ReturnType<typeof setTimeout> | undefined;
  snapshot: Snapshot = {
    items: [],
    online: typeof navigator === "undefined" ? true : navigator.onLine,
    lastSync: null,
  };

  constructor() {
    if (typeof window !== "undefined") {
      window.addEventListener("online", () => this.setOnline(true));
      window.addEventListener("offline", () => this.setOnline(false));
    }
  }

  /** Testler kendi deposunu verir. */
  useStore(store: QueueStore) {
    this.store = store;
    this.snapshot = { ...this.snapshot, items: [] };
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  onSaved(listener: (item: QueueItem) => void) {
    this.savedListeners.add(listener);
    return () => this.savedListeners.delete(listener);
  }

  private emit(change: Partial<Snapshot>) {
    this.snapshot = { ...this.snapshot, ...change };
    this.listeners.forEach((listener) => listener());
  }

  private async reload() {
    this.emit({ items: await this.store.all() });
  }

  private setOnline(online: boolean) {
    this.emit({ online });
    if (online) {
      this.delay = 5_000;
      void this.flush();
    }
  }

  async start(staffId: number) {
    this.staffId = staffId;
    void navigator.storage?.persist?.();
    await this.reload();
    if (this.snapshot.online) void this.flush();
  }

  async enqueue(item: NewItem) {
    if (this.staffId === null) return;
    await this.store.put({
      key: crypto.randomUUID(),
      staffId: this.staffId,
      workOrderId: item.workOrderId,
      assignmentId: item.assignmentId,
      kind: item.kind,
      sequence: nextSequence(),
      order: await nextOrder(this.store),
      clientTime: new Date().toISOString(),
      label: item.label,
      fields: item.fields ?? {},
      photos: item.photos ?? [],
      state: "pending",
    });
    await this.reload();
    if (this.snapshot.online) void this.flush();
  }

  async flush() {
    if (this.flushing || this.staffId === null) return;
    this.flushing = true;
    clearTimeout(this.timer);
    try {
      const result = await flush(this.store, this.staffId, send);
      if (result.stopped === "offline") {
        this.emit({ online: false });
        this.timer = setTimeout(() => void this.flush(), this.delay);
        this.delay = Math.min(this.delay * 2, 60_000);
      } else if (result.saved.length + result.rejected.length > 0) {
        this.emit({ online: true, lastSync: new Date().toISOString() });
      }
      await this.reload();
      result.saved.forEach((item) =>
        this.savedListeners.forEach((listener) => listener(item)),
      );
    } finally {
      this.flushing = false;
    }
  }

  async retry(key: string, assignmentId: number) {
    await retryItem(this.store, key, assignmentId);
    await this.reload();
    void this.flush();
  }

  async discard(key: string) {
    await this.store.remove(key);
    await this.reload();
  }
}

export const syncManager = new SyncManager();

/** Kuyruğun anlık görüntüsü; teknisyen ekranları bununla çizilir. */
export function useSync(staffId: number) {
  const snapshot = useSyncExternalStore(
    syncManager.subscribe,
    () => syncManager.snapshot,
  );
  useEffect(() => {
    void syncManager.start(staffId);
  }, [staffId]);
  return snapshot;
}

/** Bir iş emrinin öğesi kaydedilince çağrılır (iş yeniden okunur). */
export function useOnSaved(workOrderId: number, listener: () => void) {
  const [version, setVersion] = useState(0);
  useEffect(() => {
    const stop = syncManager.onSaved((item) => {
      if (item.workOrderId === workOrderId) setVersion((n) => n + 1);
    });
    return () => {
      stop();
    };
  }, [workOrderId]);
  useEffect(() => {
    if (version > 0) listener();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [version]);
}
