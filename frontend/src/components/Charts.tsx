import {
  BarController,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import type { ChartOptions } from "chart.js";
import { useSyncExternalStore } from "react";
import { Bar } from "react-chartjs-2";

import type { Summary } from "../api/client";
import { formatMoney, formatMonth } from "../lib/format";
import { fillMonths } from "../lib/months";

// Rejestrujemy tylko używane części, żeby reszta Chart.js nie trafiła do paczki
ChartJS.register(BarController, BarElement, CategoryScale, LinearScale, Legend, Tooltip);

const darkMode = window.matchMedia("(prefers-color-scheme: dark)");

function useDarkMode() {
  return useSyncExternalStore(
    (onChange) => {
      darkMode.addEventListener("change", onChange);
      return () => darkMode.removeEventListener("change", onChange);
    },
    () => darkMode.matches,
  );
}

// Niebieski i pomarańczowy są rozróżnialne także dla daltonistów
const LIGHT = { income: "#257de0", expense: "#f47230", text: "#666666", grid: "#e5e5e5" };
const DARK = { income: "#338ced", expense: "#e76624", text: "#9c9c9c", grid: "#2d3138" };

const bar = { maxBarThickness: 24, borderRadius: 4 };
const axisNumber = new Intl.NumberFormat("pl-PL");

export function Charts({ summary }: { summary: Summary }) {
  const colors = useDarkMode() ? DARK : LIGHT;
  const months = fillMonths(summary.months);

  const valueAxis = {
    beginAtZero: true,
    grid: { color: colors.grid },
    ticks: { color: colors.text, callback: (value: number | string) => axisNumber.format(Number(value)) },
  };
  const labelAxis = { grid: { display: false }, ticks: { color: colors.text } };
  const monthOptions: ChartOptions<"bar"> = {
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },
    scales: { x: labelAxis, y: valueAxis },
    plugins: {
      legend: { labels: { color: colors.text } },
      tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${formatMoney(item.parsed.y ?? 0)}` } },
    },
  };
  const categoryOptions: ChartOptions<"bar"> = {
    indexAxis: "y",
    maintainAspectRatio: false,
    interaction: { mode: "index", axis: "y", intersect: false },
    scales: { x: valueAxis, y: labelAxis },
    plugins: {
      legend: { display: false },
      tooltip: { callbacks: { label: (item) => formatMoney(item.parsed.x ?? 0) } },
    },
  };

  return (
    <>
      <h2>Ostatnie 12 miesięcy</h2>
      <div className="chart">
        <Bar
          aria-label="Przychody i wydatki w kolejnych miesiącach, dane w tabeli poniżej"
          options={monthOptions}
          data={{
            labels: months.map((row) => formatMonth(row.month)),
            datasets: [
              { ...bar, label: "Przychody", data: months.map((row) => Number(row.income)), backgroundColor: colors.income },
              { ...bar, label: "Wydatki", data: months.map((row) => Number(row.expenses)), backgroundColor: colors.expense },
            ],
          }}
        />
      </div>
      {summary.categories.length > 0 && (
        <>
          <h2>Wydatki według kategorii, cały okres</h2>
          <div className="chart">
            <Bar
              aria-label="Suma wydatków w kategoriach, dane w tabeli poniżej"
              options={categoryOptions}
              data={{
                labels: summary.categories.map((row) => row.name),
                datasets: [{ ...bar, data: summary.categories.map((row) => Number(row.total)), backgroundColor: colors.expense }],
              }}
            />
          </div>
        </>
      )}
    </>
  );
}
