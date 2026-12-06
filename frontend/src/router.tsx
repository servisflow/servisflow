import { Navigate, type RouteObject } from "react-router";
import { HomePage } from "./pages/staff/HomePage";
import { LoginPage } from "./pages/staff/LoginPage";

export const routes: RouteObject[] = [
  { path: "/giris", element: <LoginPage /> },
  { path: "/", element: <HomePage /> },
  { path: "*", element: <Navigate to="/" replace /> },
];
