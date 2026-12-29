import { describe, expect, it } from "vitest";

import { formatDate, formatMoney, formatMonth, today } from "./format";
import { fillMonths } from "./months";

describe("format", () => {
  it("formatuje kwoty i daty po polsku", () => {
    // Intl wstawia twarde spacje
    expect(formatMoney("-1234.50").replace(/\s/g, " ")).toMatch(/^-1 ?234,50 zł$/);
    expect(formatDate("2026-01-31")).toBe("31.01.2026");
    expect(formatMonth("2026-01-01")).toBe("01.2026");
  });

  it("podaje dzisiejszą datę w strefie użytkownika, nie w UTC", () => {
    expect(today(new Date(2026, 0, 5, 0, 30))).toBe("2026-01-05");
  });
});

describe("fillMonths", () => {
  const row = (month: string) => ({ month, income: "1.00", expenses: "2.00", balance: "-1.00" });

  it("wstawia zera w miesiącach bez transakcji, także na przełomie roku", () => {
    const filled = fillMonths([row("2026-02-01"), row("2025-11-01")]);
    expect(filled.map((item) => item.month)).toEqual(["2025-11-01", "2025-12-01", "2026-01-01", "2026-02-01"]);
    expect(filled.map((item) => item.income)).toEqual(["1.00", "0", "0", "1.00"]);
  });

  it("zostawia najwyżej 12 ostatnich miesięcy", () => {
    const filled = fillMonths([row("2026-06-01"), row("2024-01-01")]);
    expect(filled).toHaveLength(12);
    expect(filled.at(-1)?.month).toBe("2026-06-01");
  });

  it("działa bez danych", () => {
    expect(fillMonths([])).toEqual([]);
  });
});
