let allNews = [];
let users = [];
let map;
let markerLayer;
let charts = {};

const categoryColors = {
    afet: "#dc2626",
    spor: "#16a34a",
    ekonomi: "#d97706",
    teknoloji: "#2563eb",
    siyaset: "#7c3aed",
    sağlık: "#0891b2",
    eğitim: "#4f46e5",
    genel: "#64748b",
};

function value(id) {
    const element = document.getElementById(id);
    return element ? element.value : "";
}

function setText(id, text) {
    const element = document.getElementById(id);
    if (element) element.textContent = text;
}

function setRefreshState(isLoading, message = "") {
    const button = document.getElementById("refreshButton");
    const status = document.getElementById("refreshStatus");

    if (button) {
        button.disabled = isLoading;
        button.textContent = isLoading ? "Güncelleniyor" : "Güncelle";
    }
    if (status) status.textContent = message;
}

function badgeClass(value) {
    return String(value || "genel")
        .toLowerCase()
        .replace("ğ", "g")
        .replace("ı", "i")
        .replace("ş", "s")
        .replace("ü", "u")
        .replace("ö", "o")
        .replace("ç", "c");
}

function activeUserId() {
    return value("userSelect") || sessionStorage.getItem("activeUserId") || "";
}

function hasActiveProfile() {
    return !!activeUserId();
}

function buildQuery() {
    const params = new URLSearchParams();
    const fields = {
        user_id: activeUserId(),
        q: value("search"),
        category: value("categoryFilter"),
        sentiment: value("sentimentFilter"),
        city: value("cityFilter"),
    };

    Object.entries(fields).forEach(([key, item]) => {
        if (item) params.set(key, item);
    });

    return params.toString();
}

async function loadUsers() {
    const response = await fetch("/api/users");
    users = await response.json();

    const select = document.getElementById("userSelect");
    const gateSelect = document.getElementById("gateUserSelect");
    const options = users
        .map(user => `<option value="${user.id}">${user.name} - ${user.city || "Genel"}</option>`)
        .join("");

    if (select) select.innerHTML = options;
    if (gateSelect) gateSelect.innerHTML = options || `<option value="">Kayıtlı profil yok</option>`;

    const saved = sessionStorage.getItem("activeUserId");
    if (select && saved && users.some(user => String(user.id) === saved)) {
        select.value = saved;
    }
    if (gateSelect && saved && users.some(user => String(user.id) === saved)) {
        gateSelect.value = saved;
    }
}

async function createUser(event) {
    event.preventDefault();
    const form = event.currentTarget;

    const payload = {
        name: form.elements.name?.value || "",
        city: form.elements.city?.value || "",
        interests: form.elements.interests?.value || "",
        keywords: form.elements.keywords?.value || "",
    };

    const response = await fetch("/api/users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        alert("Profil kaydedilemedi. İsim alanını kontrol edin.");
        return;
    }

    const user = await response.json();
    sessionStorage.setItem("activeUserId", user.id);
    sessionStorage.setItem("profileGateSeen", "1");
    await loadUsers();
    closeProfileGate();
    await loadNews();
    form.reset();
}

async function loadNews() {
    if (document.getElementById("profileGate") && !hasActiveProfile()) {
        if (!allNews.length) {
            renderStats([]);
            renderNews([]);
        }
        return;
    }

    const query = buildQuery();
    const response = await fetch(`/news${query ? `?${query}` : ""}`);
    allNews = await response.json();
    renderStats(allNews);
    renderNews(allNews);
    renderMap(allNews);
}

async function refreshNews() {
    setRefreshState(true, "Haber kaynakları kontrol ediliyor...");

    try {
        const response = await fetch("/api/refresh-news", { method: "POST" });
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Haberler güncellenemedi");
        }

        setRefreshState(true, result.message || "Güncelleme başlatıldı");
        pollRefreshStatus();
    } catch (error) {
        setRefreshState(false, "Güncelleme başlatılamadı");
        console.error(error);
    }
}

async function pollRefreshStatus() {
    try {
        const response = await fetch("/api/refresh-status");
        const status = await response.json();

        if (status.running) {
            setRefreshState(true, status.message || "Haber kaynakları güncelleniyor...");
            setTimeout(pollRefreshStatus, 3000);
            return;
        }

        if (status.error) {
            console.error(status.error);
            setRefreshState(false, "Güncelleme sırasında teknik bir sorun oluştu");
        } else {
            setRefreshState(false, status.message || "Haber akışı güncellendi");
        }
        await loadNews();
        if (document.getElementById("categoryChart")) {
            await loadAnalysis();
        }
    } catch (error) {
        setRefreshState(false, "Güncelleme durumu alınamadı");
        console.error(error);
    }
}

function closeProfileGate() {
    const gate = document.getElementById("profileGate");
    if (gate) gate.classList.add("hidden");
}

function openProfileGateIfNeeded() {
    const gate = document.getElementById("profileGate");
    if (!gate) return;

    const shouldShowInitialGate = window.location.pathname === "/" && !sessionStorage.getItem("profileGateSeen");

    if (hasActiveProfile() && !shouldShowInitialGate) {
        closeProfileGate();
    } else {
        gate.classList.remove("hidden");
    }
}

async function useExistingProfile() {
    const gateSelect = document.getElementById("gateUserSelect");
    const selectedUserId = gateSelect?.value;
    if (!selectedUserId) return;

    sessionStorage.setItem("activeUserId", selectedUserId);
    sessionStorage.setItem("profileGateSeen", "1");
    await loadUsers();
    closeProfileGate();
    await loadNews();
}

function renderStats(news) {
    setText("totalNews", news.length);
    setText("featuredNews", news.filter(item => item.is_featured).length);
    setText("negativeNews", news.filter(item => item.sentiment === "negative").length);
    setText("cityCount", new Set(news.map(item => item.city).filter(Boolean)).size);
}

function renderNews(news) {
    const container = document.getElementById("newsContainer");
    if (!container) return;

    if (!news.length) {
        container.innerHTML = `<div class="empty">Bu filtrelere uygun haber bulunamadı.</div>`;
        return;
    }

    container.innerHTML = news.map(item => {
        const confidence = item.ai_confidence ? `%${Math.round(item.ai_confidence * 100)}` : "hazır";
        const keywords = (item.ai_keywords || "")
            .split(",")
            .filter(Boolean)
            .slice(0, 5)
            .map(keyword => `<span class="badge">${keyword}</span>`)
            .join("");

        return `
        <article class="news-card ${item.is_featured ? "featured" : ""}">
            <h3 class="news-title">${item.title}</h3>
            <div class="meta">
                <span class="badge ${badgeClass(item.category)}">${item.category}</span>
                <span class="badge ${badgeClass(item.sentiment)}">${item.sentiment}</span>
                <span class="badge">${item.city || "Türkiye"}</span>
                <span class="badge teknoloji">${item.ai_model || "Zeka modeli"} ${confidence}</span>
                ${item.is_featured ? `<span class="badge teknoloji">${item.recommendation_reason}</span>` : ""}
            </div>
            <div class="ai-summary">
                <strong>Akıllı özet</strong>
                ${item.ai_summary || "Bu haber için özet hazırlanıyor."}
            </div>
            <p class="ai-note">${item.ai_profile_note || item.ai_explanation || ""}</p>
            <div class="meta">${keywords}</div>
            <p class="muted">${item.source || "RSS"} ${item.published_at ? `- ${item.published_at.slice(0, 10)}` : ""}</p>
            <a class="news-link" href="${item.url}" target="_blank">Haberi aç</a>
        </article>
    `;
    }).join("");
}

function initMap() {
    const mapElement = document.getElementById("map");
    if (!mapElement || typeof L === "undefined") return;

    const turkeyBounds = L.latLngBounds([35.6, 25.0], [42.4, 45.2]);
    map = L.map("map", {
        maxBounds: turkeyBounds,
        maxBoundsViscosity: 1.0,
        minZoom: 5,
    }).setView([39, 35], 6);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "Gündem Pusulası",
    }).addTo(map);

    markerLayer = L.markerClusterGroup();
    map.addLayer(markerLayer);
}

function renderMap(news) {
    if (!map || !markerLayer) return;

    markerLayer.clearLayers();
    const bounds = [];

    news.forEach(item => {
        if (!item.lat || !item.lon) return;

        const color = categoryColors[item.category] || categoryColors.genel;
        const marker = L.circleMarker([item.lat, item.lon], {
            radius: item.is_featured ? 11 : 8,
            color,
            fillColor: color,
            fillOpacity: 0.86,
            weight: item.is_featured ? 3 : 2,
        });

        marker.bindPopup(`
            <strong>${item.title}</strong><br>
            Kategori: ${item.category}<br>
            Duygu: ${item.sentiment}<br>
            Şehir: ${item.city || "Türkiye"}<br>
            <a href="${item.url}" target="_blank">Haberi aç</a>
        `);

        markerLayer.addLayer(marker);
        bounds.push([item.lat, item.lon]);
    });

    if (bounds.length) {
        map.fitBounds(bounds, { padding: [24, 24], maxZoom: 7 });
    }
}

async function loadAnalysis() {
    const response = await fetch("/api/analysis");
    const analysis = await response.json();

    setText("analysisTotal", analysis.total);
    setText("analysisCity", analysis.cities[0]?.city || "Belirsiz");
    setText("analysisCategory", topKey(analysis.categories));
    setText("analysisSentiment", topKey(analysis.sentiments));
    setText("analysisModel", analysis.model?.name || "Zeka modeli");
    setText("analysisModelType", analysis.model?.type === "transformer" ? "Eğitilmiş transformer" : "Başlangıç modeli");

    const accuracy = analysis.model_metrics?.accuracy;
    setText("analysisAccuracy", typeof accuracy === "number" ? `%${Math.round(accuracy * 100)}` : "-");

    drawChart("categoryChart", "bar", Object.keys(analysis.categories), Object.values(analysis.categories), [
        "#dc2626", "#16a34a", "#d97706", "#2563eb", "#7c3aed", "#0891b2",
    ]);
    drawChart("sentimentChart", "doughnut", Object.keys(analysis.sentiments), Object.values(analysis.sentiments), [
        "#16a34a", "#64748b", "#dc2626",
    ]);
    drawChart("cityChart", "bar", analysis.cities.map(item => item.city), analysis.cities.map(item => item.total), [
        "#2563eb",
    ]);
    drawChart("timelineChart", "line", analysis.timeline.map(item => item.date), analysis.timeline.map(item => item.total), [
        "#7c3aed",
    ]);
}

function topKey(object) {
    const entries = Object.entries(object || {});
    if (!entries.length) return "Belirsiz";
    return entries.sort((a, b) => b[1] - a[1])[0][0];
}

function drawChart(id, type, labels, data, colors) {
    const canvas = document.getElementById(id);
    if (!canvas || typeof Chart === "undefined") return;

    if (charts[id]) charts[id].destroy();

    charts[id] = new Chart(canvas, {
        type,
        data: {
            labels,
            datasets: [{
                data,
                backgroundColor: colors,
                borderColor: colors[0],
                tension: 0.35,
                fill: type === "line",
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: type === "doughnut" } },
            scales: type === "doughnut" ? {} : { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
    });
}

function bindEvents() {
    ["search", "categoryFilter", "sentimentFilter", "cityFilter"].forEach(id => {
        const element = document.getElementById(id);
        if (element) element.addEventListener("input", loadNews);
    });

    const userSelect = document.getElementById("userSelect");
    if (userSelect) {
        userSelect.addEventListener("change", () => {
            sessionStorage.setItem("activeUserId", userSelect.value);
            loadNews();
        });
    }

    const profileForm = document.getElementById("profileForm");
    if (profileForm) profileForm.addEventListener("submit", createUser);

    const gateProfileForm = document.getElementById("gateProfileForm");
    if (gateProfileForm) gateProfileForm.addEventListener("submit", createUser);

    const useExistingButton = document.getElementById("useExistingProfile");
    if (useExistingButton) useExistingButton.addEventListener("click", useExistingProfile);

    const openProfileButton = document.getElementById("openProfileGate");
    if (openProfileButton) {
        openProfileButton.addEventListener("click", () => {
            const gate = document.getElementById("profileGate");
            if (gate) gate.classList.remove("hidden");
        });
    }

    const refreshButton = document.getElementById("refreshButton");
    if (refreshButton) refreshButton.addEventListener("click", refreshNews);
}

document.addEventListener("DOMContentLoaded", async () => {
    bindEvents();
    initMap();

    if (document.getElementById("userSelect")) {
        await loadUsers();
    }

    openProfileGateIfNeeded();

    if (document.getElementById("newsContainer") || document.getElementById("map")) {
        await loadNews();
        setInterval(loadNews, 60000);
    }

    if (document.getElementById("categoryChart")) {
        await loadAnalysis();
    }
});
