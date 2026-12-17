import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { LicensePlate } from "./LicensePlate";

describe("LicensePlate [BR-04]", () => {
  it("Türk plakasını TR şeridiyle gösterir", () => {
    render(<LicensePlate plate="34 ABC 123" />);

    expect(screen.getByText("34 ABC 123")).toBeVisible();
    expect(screen.getByText("TR")).toBeVisible();
  });

  it("yabancı plakayı ülke şeridi olmadan gösterir", () => {
    render(<LicensePlate plate="B AB 1234" region="foreign" />);

    expect(screen.getByText("B AB 1234")).toBeVisible();
    expect(screen.queryByText("TR")).not.toBeInTheDocument();
  });
});
