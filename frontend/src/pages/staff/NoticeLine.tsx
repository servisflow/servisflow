import { Banner } from "../../components/Banner/Banner";

export type Notice = { kind: "success" | "error"; text: string };

/** Bölümün sonuç mesajı: başarı durum bildirimi, hata uyarıdır (Banner). */
export function NoticeLine({ notice }: { notice: Notice | undefined }) {
  if (notice === undefined) {
    return null;
  }
  return (
    <Banner tone={notice.kind === "success" ? "success" : "danger"}>
      {notice.text}
    </Banner>
  );
}
