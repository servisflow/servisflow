import { Navigate, type RouteObject } from "react-router";
import { ApprovalPage } from "./pages/customer/ApprovalPage";
import { AppointmentsPage } from "./pages/staff/AppointmentsPage";
import { CustomerCardPage } from "./pages/staff/CustomerCardPage";
import { DeliveryPage } from "./pages/staff/DeliveryPage";
import { HomePage } from "./pages/staff/HomePage";
import { IntakePage } from "./pages/staff/IntakePage";
import { InvoiceDetailPage, InvoicesPage } from "./pages/staff/InvoicePages";
import { JobPage } from "./pages/staff/JobPage";
import {
  CustomersPage,
  VehiclesPage,
  WorkOrdersPage,
} from "./pages/staff/ListPages";
import { LoginPage } from "./pages/staff/LoginPage";
import { NewVehiclePage } from "./pages/staff/NewVehiclePage";
import { PasswordPage } from "./pages/staff/PasswordPage";
import { ReportsPage } from "./pages/staff/ReportsPage";
import { SettingsPage } from "./pages/staff/SettingsPage";
import {
  canViewBoard,
  StaffLayout,
  type StaffRouteHandle,
} from "./pages/staff/StaffLayout";
import { VehicleCardPage } from "./pages/staff/VehicleCardPage";
import { TechnicianBoardPage, TvBoardPage } from "./pages/staff/WorkshopBoard";
import { WorkOrderPage } from "./pages/staff/WorkOrderPage";

/** Kabuğun üst çubuğunda ya da mobil başlığında yazan sayfa adı. */
const title = (value: StaffRouteHandle["title"]): StaffRouteHandle => ({
  title: value,
});

export const routes: RouteObject[] = [
  { path: "/giris", element: <LoginPage /> },
  { path: "/parola", element: <PasswordPage /> },
  { path: "/pano/tv", element: <TvBoardPage /> },
  {
    element: <StaffLayout />,
    children: [
      {
        path: "/",
        element: <HomePage />,
        handle: title((me) => (canViewBoard(me) ? "Atölye panosu" : "İşlerim")),
      },
      {
        path: "/is-emirleri",
        element: <WorkOrdersPage />,
        handle: title("İş emirleri"),
      },
      { path: "/araclar", element: <VehiclesPage />, handle: title("Araçlar") },
      {
        path: "/musteriler",
        element: <CustomersPage />,
        handle: title("Müşteriler"),
      },
      {
        path: "/musteriler/:id",
        element: <CustomerCardPage />,
        handle: title("Müşteri kartı"),
      },
      {
        path: "/pano",
        element: <TechnicianBoardPage />,
        handle: title("Atölye panosu"),
      },
      {
        path: "/randevular",
        element: <AppointmentsPage />,
        handle: title("Randevular"),
      },
      {
        path: "/raporlar",
        element: <ReportsPage />,
        handle: title("Raporlar"),
      },
      {
        path: "/faturalar",
        element: <InvoicesPage />,
        handle: title("Faturalar"),
      },
      {
        path: "/faturalar/:id",
        element: <InvoiceDetailPage />,
        handle: title("Fatura detayı"),
      },
      {
        path: "/araclar/yeni",
        element: <NewVehiclePage />,
        handle: title("Yeni araç kaydı"),
      },
      {
        path: "/araclar/:id",
        element: <VehicleCardPage />,
        handle: title("Araç kartı"),
      },
      {
        path: "/araclar/:id/kabul",
        element: <IntakePage />,
        handle: title("Araç kabulü"),
      },
      {
        path: "/is-emirleri/:id",
        element: <WorkOrderPage />,
        handle: title("İş emri"),
      },
      {
        path: "/is-emirleri/:id/teslim",
        element: <DeliveryPage />,
        handle: title("Teslim ve kapanış"),
      },
      { path: "/islerim/:id", element: <JobPage />, handle: title("İş") },
      { path: "/ayarlar", element: <SettingsPage />, handle: title("Ayarlar") },
    ],
  },
  // Müşterinin onay linki (UC-06): personel kabuğu dışında, oturumsuz.
  { path: "/l/:token", element: <ApprovalPage /> },
  { path: "*", element: <Navigate to="/" replace /> },
];
