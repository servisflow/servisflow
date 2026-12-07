import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Captcha } from "./Captcha";

describe("Captcha [FR-01, NFR-10]", () => {
  it("soru grubun açıklamasıdır; cevap alanı adıyla ve formdaki adıyla okunur", () => {
    render(
      <form aria-label="Giriş">
        <Captcha
          question="3 + 4 kaç eder?"
          name="captcha"
          onRefresh={vi.fn()}
        />
      </form>,
    );

    const group = screen.getByRole("group", { name: "Güvenlik sorusu" });
    expect(group).toHaveAccessibleDescription("3 + 4 kaç eder?");
    const answer = screen.getByRole("textbox", { name: "Sorunun cevabı" });
    expect(answer).toHaveAttribute("name", "captcha");
    expect(answer).toBeRequired();
    expect(answer).toHaveAttribute("inputmode", "numeric");
    expect(answer).toHaveAttribute("autocomplete", "off");
  });

  it("'Yeni soru' yeni soru ister; yüklenirken düğme tıklanamaz", async () => {
    const onRefresh = vi.fn();
    const { rerender } = render(
      <Captcha
        question="3 + 4 kaç eder?"
        name="captcha"
        onRefresh={onRefresh}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: "Yeni soru" }));
    expect(onRefresh).toHaveBeenCalledOnce();

    rerender(
      <Captcha
        question="3 + 4 kaç eder?"
        name="captcha"
        onRefresh={onRefresh}
        refreshing
      />,
    );
    expect(screen.getByRole("button", { name: "Yeni soru" })).toBeDisabled();
  });

  it("hata cevap alanında ikon ve metinle görünür", () => {
    render(
      <Captcha
        question="3 + 4 kaç eder?"
        name="captcha"
        onRefresh={vi.fn()}
        errorText="Cevap yanlış."
      />,
    );

    const answer = screen.getByRole("textbox", { name: "Sorunun cevabı" });
    expect(answer).toHaveAttribute("aria-invalid", "true");
    expect(answer).toHaveAccessibleDescription(/Cevap yanlış\./);
  });
});
