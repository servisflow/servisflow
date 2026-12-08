import { Navigate, type RouteObject } from "react-router";
import { HomePage } from "./pages/staff/HomePage";
import { IntakePage } from "./pages/staff/IntakePage";
import { JobPage } from "./pages/staff/JobPage";
import { LoginPage } from "./pages/staff/LoginPage";
import { NewVehiclePage } from "./pages/staff/NewVehiclePage";
import { PasswordPage } from "./pages/staff/PasswordPage";
import { SettingsPage } from "./pages/staff/SettingsPage";
import { StaffLayout } from "./pages/staff/StaffLayout";
import { VehicleCardPage } from "./pages/staff/VehicleCardPage";
import { WorkOrderPage } from "./pages/staff/WorkOrderPage";

export const routes: RouteObject[] = [
  { path: "/giris", element: <LoginPage /> },
  { path: "/parola", element: <PasswordPage /> },
  { path: "/ayarlar", element: <SettingsPage /> },
  {
    element: <StaffLayout />,
    children: [
      { path: "/", element: <HomePage /> },
      { path: "/araclar/yeni", element: <NewVehiclePage /> },
      { path: "/araclar/:id", element: <VehicleCardPage /> },
      { path: "/araclar/:id/kabul", element: <IntakePage /> },
      { path: "/is-emirleri/:id", element: <WorkOrderPage /> },
      { path: "/islerim/:id", element: <JobPage /> },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
];
