(function () {
    function readJson(value, fallback) {
        try {
            return JSON.parse(value || "");
        } catch (error) {
            return fallback;
        }
    }

    function buildFallbackChart(canvas, labels, values) {
        const total = values.reduce(function (sum, value) {
            return sum + Number(value || 0);
        }, 0);
        const firstValue = Number(values[0] || 0);
        const firstPercent = total ? (firstValue / total) * 100 : 0;
        const chart = document.createElement("div");
        const legend = document.createElement("div");

        chart.className = "css-result-chart";
        chart.style.setProperty("--first-percent", firstPercent + "%");

        legend.className = "css-chart-legend";
        labels.forEach(function (label, index) {
            const item = document.createElement("span");
            const marker = document.createElement("i");
            const text = document.createElement("b");
            const value = Number(values[index] || 0);
            const percent = total ? ((value / total) * 100).toFixed(1) : "0.0";

            marker.style.background = index === 0 ? "#2e9e5e" : "#ffe94e";
            text.textContent = label + " " + value + " (" + percent + "%)";
            item.appendChild(marker);
            item.appendChild(text);
            legend.appendChild(item);
        });

        canvas.replaceWith(chart);
        chart.insertAdjacentElement("afterend", legend);
    }

    document.querySelectorAll(".result-chart").forEach(function (canvas) {
        const labels = readJson(canvas.dataset.labels, []);
        const values = readJson(canvas.dataset.values, []);

        if (!window.Chart) {
            buildFallbackChart(canvas, labels, values);
            return;
        }

        new Chart(canvas, {
            type: "doughnut",
            data: {
                labels: labels,
                datasets: [
                    {
                        data: values,
                        backgroundColor: ["#2e9e5e", "#ffe94e"],
                        borderColor: ["#ffffff", "#ffffff"],
                        borderWidth: 3,
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "58%",
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: {
                            boxWidth: 14,
                            boxHeight: 14,
                            color: "#344054",
                            font: {
                                weight: "700",
                            },
                        },
                    },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                const total = context.dataset.data.reduce(function (sum, value) {
                                    return sum + Number(value);
                                }, 0);
                                const value = Number(context.raw || 0);
                                const percent = total ? ((value / total) * 100).toFixed(2) : "0.00";
                                return " " + context.label + ": " + value + " (" + percent + "%)";
                            },
                        },
                    },
                },
            },
        });
    });
}());
