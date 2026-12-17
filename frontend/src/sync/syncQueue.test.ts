import { describe, expect, it } from "vitest";
import {
  flush,
  memoryStore,
  Offline,
  retry,
  SessionEnded,
  type Outcome,
  type QueueItem,
} from "./queue";

// ADR-019: Ç3 (hiçbir öğe sessizce kaybolmaz) ve Y1 (bağlantı sürdükçe her
// bekleyen öğe sonunda kaydedilir ya da nedeniyle reddedilir).

let serial = 0;
function item(change: Partial<QueueItem> = {}): QueueItem {
  serial += 1;
  return {
    key: `k${serial}`,
    staffId: 5,
    workOrderId: 7,
    assignmentId: 1,
    kind: "finding",
    sequence: serial,
    order: serial,
    clientTime: "2026-12-10T08:00:00Z",
    label: `Öğe ${serial}`,
    fields: {},
    photos: [],
    state: "pending",
    ...change,
  };
}

const saved: Outcome = { result: "saved" };
const reassigned: Outcome = {
  result: "rejected",
  reason: "reassigned",
  message: "İş emri başka bir teknisyene atandı.",
};

describe("Kuyruk [BR-23, KT-5, ADR-019]", () => {
  it("öğeleri sırayla gönderir; kaydedilen çıkar, reddedilen nedeniyle kalır ve kuyruğu durdurmaz (Y1)", async () => {
    const store = memoryStore();
    const [a, b, c] = [item(), item(), item()];
    for (const entry of [c, a, b]) await store.put(entry);
    const sent: string[] = [];
    const result = await flush(store, 5, async (entry) => {
      sent.push(entry.key);
      return entry.key === b.key ? reassigned : saved;
    });

    expect(sent).toEqual([a.key, b.key, c.key]);
    expect(result.saved.map((entry) => entry.key)).toEqual([a.key, c.key]);
    const left = await store.all();
    expect(left).toHaveLength(1);
    expect(left[0]).toMatchObject({
      key: b.key,
      state: "rejected",
      reason: "reassigned",
    });
  });

  it("ağ hatasında durur; öğe kuyrukta kalır ve aynı anahtarla yeniden gider (Ç3, Ç1)", async () => {
    const store = memoryStore();
    const a = item();
    await store.put(a);
    const first = await flush(store, 5, async () => {
      throw new Offline();
    });
    expect(first.stopped).toBe("offline");
    expect(await store.all()).toHaveLength(1);

    const keys: string[] = [];
    await flush(store, 5, async (entry) => {
      keys.push(entry.key);
      return saved;
    });
    expect(keys).toEqual([a.key]);
    expect(await store.all()).toEqual([]);
  });

  it("oturum bitince durur; başka personelin öğesi gönderilmez", async () => {
    const store = memoryStore();
    await store.put(item({ staffId: 9 }));
    await store.put(item());
    const sent: number[] = [];
    const result = await flush(store, 5, async (entry) => {
      sent.push(entry.staffId);
      throw new SessionEnded();
    });
    expect(result.stopped).toBe("session");
    expect(sent).toEqual([5]);
    expect(await store.all()).toHaveLength(2);
  });

  it("beklenmeyen hata öğeyi kural nedeniyle reddeder; silmez", async () => {
    const store = memoryStore();
    await store.put(item());
    await flush(store, 5, async () => {
      throw new Error("Bu anahtar başka bir personelin öğesine ait.");
    });
    const [left] = await store.all();
    expect(left).toMatchObject({ state: "rejected", reason: "rule" });
  });

  it("Yeniden dene güncel atamayı yazar ve öğeyi sona alır", async () => {
    const store = memoryStore();
    const old = item({ state: "rejected", reason: "reassigned" });
    const later = item();
    await store.put(old);
    await store.put(later);
    await retry(store, old.key, 3);

    const sent: [string, number][] = [];
    await flush(store, 5, async (entry) => {
      sent.push([entry.key, entry.assignmentId]);
      return saved;
    });
    expect(sent).toEqual([
      [later.key, 1],
      [old.key, 3],
    ]);
  });
});
