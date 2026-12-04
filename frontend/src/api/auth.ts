import { request } from "./client";
import type { components } from "./schema";

export type LoginIn = components["schemas"]["LoginIn"];
export type MeOut = components["schemas"]["MeOut"];
export type CaptchaOut = components["schemas"]["CaptchaOut"];
export type PasswordIn = components["schemas"]["PasswordIn"];

export const login = (credentials: LoginIn) =>
  request<MeOut>("POST", "/api/auth/login", credentials);

/** Bu kullanıcı adı için CAPTCHA gerekiyorsa yeni bir soru döner (FR-01). */
export const requestCaptcha = (username: string) =>
  request<CaptchaOut>("POST", "/api/auth/captcha", { username });

export const changePassword = (body: PasswordIn) =>
  request<MeOut>("POST", "/api/auth/password", body);

export const logout = () => request<void>("POST", "/api/auth/logout");

export const fetchMe = () => request<MeOut>("GET", "/api/auth/me");
