import { Navigate, type RouteObject } from "react-router";
import { HomePage } from "./pages/staff/HomePage";
import { LoginPage } from "./pages/staff/LoginPage";
import { NewVehiclePage } from "./pages/staff/NewVehiclePage";
import { PasswordPage } from "./pages/staff/PasswordPage";
import { SettingsPage } from "./pages/staff/SettingsPage";
import { StaffLayout } from "./pages/staff/StaffLayout";
import { VehicleCardPage } from "./pages/staff/VehicleCardPage";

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
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
];
