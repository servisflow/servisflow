import { Navigate, type RouteObject } from "react-router";
import { HomePage } from "./pages/staff/HomePage";
import { LoginPage } from "./pages/staff/LoginPage";
import { PasswordPage } from "./pages/staff/PasswordPage";

export const routes: RouteObject[] = [
  { path: "/giris", element: <LoginPage /> },
  { path: "/parola", element: <PasswordPage /> },
  { path: "/", element: <HomePage /> },
  { path: "*", element: <Navigate to="/" replace /> },
];
