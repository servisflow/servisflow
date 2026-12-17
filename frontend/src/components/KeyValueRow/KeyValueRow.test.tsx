import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { KeyValueList, KeyValueRow } from "./KeyValueRow";

describe("KeyValueRow [NFR-10]", () => {
  it("her satır bir terim ve onun tanımıdır; sıraları eşleşir", () => {
    render(
      <KeyValueList>
        <KeyValueRow label="Kilometre" value="84.260 km" />
        <KeyValueRow label="Toplam" value="3.120 ₺" emphasis="strong" />
      </KeyValueList>,
    );

    expect(screen.getAllByRole("term").map((term) => term.textContent)).toEqual(
      ["Kilometre", "Toplam"],
    );
    expect(
      screen.getAllByRole("definition").map((value) => value.textContent),
    ).toEqual(["84.260 km", "3.120 ₺"]);
  });

  it("boş değer tire olarak yazılır", () => {
    render(
      <KeyValueList>
        <KeyValueRow label="Şasi no" value="" />
        <KeyValueRow label="Not" value={null} layout="stacked" />
      </KeyValueList>,
    );

    expect(
      screen.getAllByRole("definition").map((value) => value.textContent),
    ).toEqual(["—", "—"]);
  });

  it("sıfır boş sayılmaz", () => {
    render(
      <KeyValueList>
        <KeyValueRow label="Kalan" value={0} />
      </KeyValueList>,
    );

    expect(screen.getByRole("definition")).toHaveTextContent("0");
  });
});
