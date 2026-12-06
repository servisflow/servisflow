import { useOutletContext } from "react-router";
import { BoardPage } from "./BoardPage";
import { MyJobsPage } from "./MyJobsPage";
import { canViewBoard, type StaffContext } from "./StaffLayout";

/**
 * Personelin ilk ekranı (FR-01). Yönetici ve danışman atölye panosunu görür
 * (FR-08); panoyu göremeyen personel (teknisyen) "İşlerim"i görür (FR-09).
 * Ayarlar ve parola değişimi kabuğun menüsündedir (FR-02).
 */
export function HomePage() {
  const { me, openSearch } = useOutletContext<StaffContext>();
  return canViewBoard(me) ? (
    <BoardPage openSearch={openSearch} />
  ) : (
    <MyJobsPage />
  );
}
