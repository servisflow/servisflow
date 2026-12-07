import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { Tabs } from "./Tabs";

type Section = "items" | "findings" | "photos";

const TABS = [
  { id: "items", label: "Kalemler", count: 6 },
  { id: "findings", label: "Bulgular", count: 2 },
  { id: "photos", label: "Fotoğraflar" },
] as const;

const CONTENT: Record<Section, string> = {
  items: "Kalem listesi",
  findings: "Bulgu listesi",
  photos: "Fotoğraf galerisi",
};

function Harness({ onChange }: { onChange: (id: Section) => void }) {
  const [value, setValue] = useState<Section>("items");
  return (
    <Tabs
      label="İş emri bölümleri"
      tabs={TABS}
      value={value}
      onChange={(id) => {
        onChange(id);
        setValue(id);
      }}
    >
      {CONTENT[value]}
    </Tabs>
  );
}

function renderTabs() {
  const onChange = vi.fn();
  render(<Harness onChange={onChange} />);
  return onChange;
}

function tab(name: string) {
  return screen.getByRole("tab", { name });
}

describe("Tabs [NFR-10]", () => {
  it.fails(
    "Alt, Ctrl ya da Meta ile ok tuşu tarayıcıya kalır (Alt+← geri gider)",
    () => {
      const onChange = renderTabs();

      for (const modifier of ["altKey", "ctrlKey", "metaKey"]) {
        const event = new KeyboardEvent("keydown", {
          key: "ArrowLeft",
          [modifier]: true,
          bubbles: true,
          cancelable: true,
        });
        tab("Kalemler 6").dispatchEvent(event);
        expect(event.defaultPrevented).toBe(false);
      }
      expect(onChange).not.toHaveBeenCalled();
    },
  );

  it("adlı bir sekme listesidir; sayı sekmenin adına dahildir", () => {
    renderTabs();

    expect(
      screen.getByRole("tablist", { name: "İş emri bölümleri" }),
    ).toBeInTheDocument();
    expect(tab("Kalemler 6")).toHaveAttribute("aria-selected", "true");
    expect(tab("Bulgular 2")).toHaveAttribute("aria-selected", "false");
    expect(tab("Fotoğraflar")).toHaveAttribute("aria-selected", "false");
  });

  it("panel seçili sekmenin adını taşır ve onun içeriğini gösterir", async () => {
    renderTabs();
    expect(
      screen.getByRole("tabpanel", { name: "Kalemler 6" }),
    ).toHaveTextContent("Kalem listesi");

    await userEvent.click(tab("Bulgular 2"));

    expect(tab("Bulgular 2")).toHaveAttribute("aria-selected", "true");
    expect(
      screen.getByRole("tabpanel", { name: "Bulgular 2" }),
    ).toHaveTextContent("Bulgu listesi");
  });

  it("Tab tuşu yalnız seçili sekmeye gelir, sonra panele geçer", async () => {
    renderTabs();

    await userEvent.tab();
    expect(tab("Kalemler 6")).toHaveFocus();

    await userEvent.tab();
    expect(screen.getByRole("tabpanel")).toHaveFocus();
  });

  it("sağ ve sol ok sekmeyi seçer, odaklar ve uçlarda başa sarar", async () => {
    const onChange = renderTabs();
    await userEvent.tab();

    await userEvent.keyboard("{ArrowRight}");
    expect(tab("Bulgular 2")).toHaveFocus();
    expect(tab("Bulgular 2")).toHaveAttribute("aria-selected", "true");
    expect(onChange).toHaveBeenLastCalledWith("findings");

    await userEvent.keyboard("{ArrowLeft}{ArrowLeft}");
    expect(tab("Fotoğraflar")).toHaveFocus();
    expect(onChange).toHaveBeenLastCalledWith("photos");

    await userEvent.keyboard("{ArrowRight}");
    expect(tab("Kalemler 6")).toHaveFocus();
    expect(onChange).toHaveBeenLastCalledWith("items");
  });

  it("Home ilk, End son sekmeye gider", async () => {
    const onChange = renderTabs();
    await userEvent.tab();

    await userEvent.keyboard("{End}");
    expect(tab("Fotoğraflar")).toHaveFocus();
    expect(tab("Fotoğraflar")).toHaveAttribute("aria-selected", "true");
    expect(onChange).toHaveBeenLastCalledWith("photos");

    await userEvent.keyboard("{Home}");
    expect(tab("Kalemler 6")).toHaveFocus();
    expect(onChange).toHaveBeenLastCalledWith("items");
  });
});
