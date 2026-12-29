// Dane wstawia szablon przez json_script, czyli jako JSON w <script type="application/json">.
// Nazwa kategorii z kodem HTML nie wykona się więc na stronie (ochrona przed XSS).
const readData = (id) => JSON.parse(document.getElementById(id).textContent);

const money = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN" });
const axisNumber = new Intl.NumberFormat("pl-PL");

function drawCharts() {
    const months = readData("monthly-data");
    const categories = readData("category-data");
    const styles = getComputedStyle(document.querySelector(".charts"));
    const color = (name) => styles.getPropertyValue(name).trim();

    Chart.defaults.color = color("--chart-text");
    Chart.defaults.font.family = styles.fontFamily;

    const grid = { color: color("--chart-grid") };
    const valueAxis = { beginAtZero: true, grid, ticks: { callback: (v) => axisNumber.format(v) } };
    const labelAxis = { grid: { display: false } };
    const bar = { maxBarThickness: 24, borderRadius: 4 };
    // Kwoty przychodzą jako tekst, bo Decimal w JSON-ie zachowuje w ten sposób dokładność
    const numbers = (rows, key) => rows.map((row) => Number(row[key]));

    return [
        new Chart(document.getElementById("monthly-chart"), {
            type: "bar",
            data: {
                labels: months.map((row) => row.label),
                datasets: [
                    { ...bar, label: "Przychody", data: numbers(months, "income"), backgroundColor: color("--chart-income") },
                    { ...bar, label: "Wydatki", data: numbers(months, "expenses"), backgroundColor: color("--chart-expense") },
                ],
            },
            options: {
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                scales: { x: labelAxis, y: valueAxis },
                plugins: {
                    tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${money.format(c.parsed.y)}` } },
                },
            },
        }),
        new Chart(document.getElementById("category-chart"), {
            type: "bar",
            data: {
                labels: categories.map((row) => row.name),
                datasets: [{ ...bar, data: numbers(categories, "total"), backgroundColor: color("--chart-expense") }],
            },
            options: {
                indexAxis: "y",
                maintainAspectRatio: false,
                interaction: { mode: "index", axis: "y", intersect: false },
                scales: { x: valueAxis, y: labelAxis },
                plugins: {
                    legend: { display: false }, // jedna seria, opisuje ją nagłówek
                    tooltip: { callbacks: { label: (c) => money.format(c.parsed.x) } },
                },
            },
        }),
    ];
}

let charts = drawCharts();
// Przełączenie systemu na jasny lub ciemny motyw zmienia kolory, więc rysujemy od nowa
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
    charts.forEach((chart) => chart.destroy());
    charts = drawCharts();
});
