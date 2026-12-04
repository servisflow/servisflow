import { request } from "./client";
import type { components } from "./schema";

export type SettingsIn = components["schemas"]["SettingsIn"];
export type SettingsOut = components["schemas"]["SettingsOut"];

/** Ayarlar henüz kaydedilmediyse null döner. */
export const fetchSettings = () =>
  request<SettingsOut | null>("GET", "/api/settings");

export const saveSettings = (body: SettingsIn) =>
  request<SettingsOut>("PUT", "/api/settings", body);
