import { request } from "./client";
import type { components } from "./schema";

export type LoginIn = components["schemas"]["LoginIn"];
export type MeOut = components["schemas"]["MeOut"];

export const login = (credentials: LoginIn) =>
  request<MeOut>("POST", "/api/auth/login", credentials);

export const logout = () => request<void>("POST", "/api/auth/logout");

export const fetchMe = () => request<MeOut>("GET", "/api/auth/me");
