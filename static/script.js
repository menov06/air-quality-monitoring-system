// config
const REFRESH_TIME = 3000;
// status terakhir agar notif tidak muncul terus
let lastAirStatus = null;
// chart instat
let chartInstance = null;
// init
document.addEventListener("DOMContentLoaded", () => {

    // meminta izin notifikasi browser
    if ("Notification" in window &&
        Notification.permission !== "granted") {
        Notification.requestPermission();
    }

    loadAll();
    setInterval(loadAll, REFRESH_TIME);
});
// main loop
async function loadAll() {
    await Promise.all([
        loadStatus(),
        loadHistory(),
        loadNotification(),
        loadChart()
    ]);
}
// status update
async function loadStatus() {
    try {
        const res = await fetch("/api/status");
        const data = await res.json();

        // sensor update
        document.getElementById("temp-value").innerHTML =
            `${data.temperature} <span class="unit">°C</span>`;
        document.getElementById("hum-value").innerHTML =
            `${data.humidity} <span class="unit">%</span>`;
        document.getElementById("gas-value").innerHTML =
            `${data.gas} <span class="unit">ppm</span>`;

        // status text
        const tempStatus = document.getElementById("temp-status");
        const humStatus = document.getElementById("hum-status");
        const gasStatus = document.getElementById("gas-status");
        const airStatus = document.getElementById("air-quality");
        tempStatus.innerText = data.temperature_status;
        humStatus.innerText = data.humidity_status;
        gasStatus.innerText = data.gas_status;
        airStatus.innerText = data.air_quality;
        document.getElementById("air-note").innerText = data.description;
        document.getElementById("last-update").innerText = data.last_update;
        document.getElementById("esp-online").innerText =
             data.esp_connected ? "🟢 Online" : "🔴 Offline";
        //notif ketika kondisi berubah
        if (lastAirStatus !== data.air_quality) {
            if (data.air_quality === "SIAGA") {
                showBrowserNotification(
                    "⚠️ SIAGA",
                    data.description
                );
            }
            if (data.air_quality === "BAHAYA") {
                showBrowserNotification(
                    "🚨 BAHAYA",
                    data.description
                );
            }
            lastAirStatus = data.air_quality;
        }
        // status color update
        setStatusClass(tempStatus, data.temperature_status);
        setStatusClass(humStatus, data.humidity_status);
        setStatusClass(gasStatus, data.gas_status);
        setStatusClass(airStatus, data.air_quality);
    } catch (err) {
        console.log("status error:", err);
    }
}

// notifikasi browser
function showBrowserNotification(status, message) {
    if (!("Notification" in window)) return;
    if (Notification.permission !== "granted") return;
    new Notification("Air Quality Monitoring", {
        body: `${status}\n${message}`
    });
}

// tabel history
async function loadHistory() {
    try {
        const res = await fetch("/api/history");
        const data = await res.json();
        const body = document.getElementById("history-body");
        body.innerHTML = "";
        data.forEach((row, i) => {
            body.insertAdjacentHTML("beforeend", `
                <tr>
                    <td>${i + 1}</td>
                    <td>${row.waktu}</td>
                    <td>${row.suhu}</td>
                    <td>${row.kelembapan}</td>
                    <td>${row.gas}</td>
                    <td>${row.status}</td>
                </tr>
            `);
        });
    } catch (err) {
        console.log("history error:", err);
    }
}
// tabel notif
async function loadNotification() {
    try {
        const res = await fetch("/api/notification");
        const data = await res.json();
        const body = document.getElementById("notification-body");
        body.innerHTML = "";
        data.forEach((row, i) => {
            body.insertAdjacentHTML("beforeend", `
                <tr>
                    <td>${i + 1}</td>
                    <td>${row.waktu}</td>
                    <td>${row.status}</td>
                    <td>${row.keterangan}</td>
                </tr>
            `);
        });
    } catch (err) {
        console.log("notification error:", err);
    }
}
// chart realtime
async function loadChart() {
    try {
        const res = await fetch("/api/chart");
        const data = await res.json();
        const ctx = document.getElementById("sensorChart").getContext("2d");
        // first time init
        if (!chartInstance) {
            chartInstance = new Chart(ctx, {
                type: "line",
                data: {
                    labels: data.labels,
                    datasets: [
                        {
                            label: "Suhu",
                            data: data.temperature,
                            borderWidth: 2,
                            fill: false
                        },
                        {
                            label: "Kelembapan",
                            data: data.humidity,
                            borderWidth: 2,
                            fill: false
                        },
                        {
                            label: "Gas",
                            data: data.gas,
                            borderWidth: 2,
                            fill: false
                        }
                    ]
                },
                options: {
                    responsive: true,
                    animation: false,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        } 
        // only update
        else {
            chartInstance.data.labels = data.labels;
            chartInstance.data.datasets[0].data = data.temperature;
            chartInstance.data.datasets[1].data = data.humidity;
            chartInstance.data.datasets[2].data = data.gas;

            chartInstance.update();
        }
    } catch (err) {
        console.log("chart error:", err);
    }
}
// status class helper
function setStatusClass(el, status) {
    el.classList.remove("normal", "warning", "danger");

    if (status === "Normal" || status === "Baik" || status === "AMAN") {
        el.classList.add("normal");
    } 
    else if (status === "Siaga" || status === "SIAGA" || status === "warning") {
        el.classList.add("warning");
    } 
    else {
        el.classList.add("danger");
    }
}