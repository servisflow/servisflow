import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { Table, TableCell } from "./Table";

function Invoices({ hideCaption = false }: { hideCaption?: boolean }) {
  return (
    <Table caption="Açık faturalar" hideCaption={hideCaption}>
      <thead>
        <tr>
          <TableCell kind="header">Müşteri</TableCell>
          <TableCell kind="header" align="end">
            Tutar
          </TableCell>
          <TableCell kind="header">Not</TableCell>
        </tr>
      </thead>
      <tbody>
        <tr>
          <TableCell rowHeader secondaryText="0555 000 00 00">
            Deneme Müşteri
          </TableCell>
          <TableCell align="end">3.120 ₺</TableCell>
          <TableCell />
        </tr>
      </tbody>
    </Table>
  );
}

describe("Table [NFR-10]", () => {
  it("başlığı olan gerçek bir tablodur; sütun ve satır başlıkları kapsamlarını bildirir", () => {
    render(<Invoices />);
    const table = screen.getByRole("table", { name: "Açık faturalar" });

    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((header) => header.textContent),
    ).toEqual(["Müşteri", "Tutar", "Not"]);
    expect(
      within(table).getByRole("columnheader", { name: "Tutar" }),
    ).toHaveAttribute("scope", "col");
    expect(
      within(table).getByRole("rowheader", { name: /Deneme Müşteri/ }),
    ).toHaveAttribute("scope", "row");
  });

  it("boş hücreye tire yazılır; ikinci satır aynı hücrededir", () => {
    render(<Invoices />);
    const cells = screen.getAllByRole("cell");

    expect(cells.map((cell) => cell.textContent)).toEqual(["3.120 ₺", "—"]);
    expect(screen.getByRole("rowheader")).toHaveTextContent(
      "Deneme Müşteri0555 000 00 00",
    );
  });

  it("kayan kutu klavyeyle odaklanır ve tablonun adını taşır", async () => {
    render(<Invoices hideCaption />);

    await userEvent.tab();

    expect(
      screen.getByRole("region", { name: "Açık faturalar" }),
    ).toHaveFocus();
    expect(
      screen.getByRole("table", { name: "Açık faturalar" }),
    ).toBeInTheDocument();
  });
});
