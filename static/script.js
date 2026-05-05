// =======================
// 🗺️ HARİTA
// =======================

var map = L.map('map').setView([39,35],6);

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{
    attribution:'AI News Map'
}).addTo(map);

var markers = L.markerClusterGroup();
var heatPoints = [];


// =======================
// 📰 HABER VERİSİ
// =======================

let allNews = [];

fetch("/news")
.then(res => res.json())
.then(data => {

    allNews = data;

    // 🔥 HARİTA VERİSİ
    data.forEach(news => {

        if(news.lat !== 0 && news.lon !== 0){

            // heatmap
            heatPoints.push([news.lat, news.lon, 5]);

            // marker
            var marker = L.marker([news.lat, news.lon]);

            marker.bindPopup(`
                <b>${news.title}</b>
                <br>
                Kategori: ${news.category}
                <br>
                Duygu: ${news.sentiment}
                <br><br>
                <a href="${news.url}" target="_blank">Haberi Aç</a>
            `);

            markers.addLayer(marker);
        }

    });

    // marker ekle
    map.addLayer(markers);

    // 🔥 HEATMAP
    var heat = L.heatLayer(heatPoints, {
        radius: 40,
        blur: 25,
        maxZoom: 10,
        minOpacity: 0.5
    });

    map.addLayer(heat);

    // 📰 HABERLERİ BAS
    render(allNews);

});


// =======================
// 🎨 HABER KARTLARI
// =======================

function render(data){

    let html="";

    data.forEach(n=>{

        let color = "bg-gray-500";

        if(n.category==="afet") color="bg-red-500";
        if(n.category==="spor") color="bg-green-500";
        if(n.category==="ekonomi") color="bg-yellow-500";

        html += `
        <div class="bg-white/10 backdrop-blur rounded-xl p-5 border border-white/10 hover:scale-[1.02] transition">

        <h3 class="text-lg font-semibold mb-3">${n.title}</h3>

        <div class="flex gap-2 mb-4">
        <span class="px-3 py-1 text-sm rounded-full ${color}">
        ${n.category}
        </span>

        <span class="px-3 py-1 text-sm rounded-full bg-blue-500">
        ${n.sentiment}
        </span>
        </div>

        <a href="${n.url}" target="_blank"
        class="block text-center bg-blue-600 hover:bg-blue-700 p-2 rounded-lg transition">
        Haberi Gör
        </a>

        </div>
        `;
    });

    // sadece varsa bas
    let container = document.getElementById("newsContainer");
    if(container){
        container.innerHTML = html;
    }
}


// =======================
// 🔍 FİLTRE SİSTEMİ
// =======================

function filterNews(){

    let text = document.getElementById("search")?.value.toLowerCase() || "";
    let category = document.getElementById("categoryFilter")?.value || "";
    let sentiment = document.getElementById("sentimentFilter")?.value || "";

    let filtered = allNews.filter(n => {

        return (
            n.title.toLowerCase().includes(text) &&
            (category === "" || n.category === category) &&
            (sentiment === "" || n.sentiment === sentiment)
        );

    });

    render(filtered);
}


// =======================
// 🎯 EVENTLER
// =======================

let search = document.getElementById("search");
let cat = document.getElementById("categoryFilter");
let sen = document.getElementById("sentimentFilter");

if(search) search.addEventListener("input", filterNews);
if(cat) cat.addEventListener("change", filterNews);
if(sen) sen.addEventListener("change", filterNews);