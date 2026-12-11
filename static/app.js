"use strict";
/* KriptoKu — UI logic. All numbers come from /api/* (CoinGecko live). */

const I18N = {
  id: {
    title: "Harga kripto Solana, dalam Rupiah.",
    subtitle: "Tanpa hitung kurs dolar. Lihat harga token ekosistem Solana langsung dalam rupiah, hitung berapa token yang kamu dapat untuk uangmu, dan pantau token favoritmu dengan bahasa sederhana.",
    prices_h: "Harga live (Rupiah)", loading: "Memuat…",
    tap_hint: "Ketuk kartu untuk memilih token. Ketuk ☆ untuk memasukkan ke pantauan.",
    quote_h: "Berapa token untuk uangku?", quote_amount: "Saya punya", quote_token: "Token",
    quote_note: "Estimasi di harga pasar CoinGecko saat ini, sebelum biaya & selisih harga (spread) bursa/DEX. Harga bergerak setiap detik — jumlah akhir bisa berbeda. Bukan saran finansial.",
    detail_h: "Detail", watch_h: "Pantauanku", share_h: "Kartu harga untuk dibagikan",
    copy_btn: "Salin teks (WhatsApp / X)", refresh: "↻ Muat ulang harga",
    footer: "Data harga: CoinGecko API (vs_currency=idr). Info pool Solana: GeckoTerminal (dataset onchain CoinGecko). Aplikasi hanya membaca data publik — tidak ada dompet, tidak ada transaksi. Bukan saran finansial; kripto berisiko tinggi.",
    updated: t => `Data live CoinGecko • diperbarui ${t} (waktu kamu)`,
    load_fail: "Gagal memuat harga live. Periksa koneksi lalu muat ulang.",
    unavailable: "harga belum tersedia",
    watch_empty: "Belum ada token dipantau. Ketuk ☆ di kartu harga untuk menambahkan.",
    quote_main: (idr, amt, sym) => `${idr} ≈ <span class="tok">${amt} ${sym}</span>`,
    quote_sub: (price, sym, a, b) => `Harga sekarang ${price} per 1 ${sym}. Setelah potongan ilustrasi 0,5% ≈ ${a} ${sym}; 1% ≈ ${b} ${sym}.`,
    chart_note: (sym, lo, hi) => `Grafik harga ${sym} 7 hari terakhir dalam rupiah (CoinGecko). Terendah ${lo} • tertinggi ${hi}.`,
    pool: (name, dex, reserve, vol) => `Diperdagangkan di Solana — pool teramai (volume 24 jam terbesar): <b>${name}</b> (${dex}), likuiditas ≈ $${reserve}, volume 24 jam ≈ $${vol}.`,
    pool_fail: "Info pool Solana belum bisa dimuat.",
    mint: "Alamat mint Solana",
    copied: "Tersalin ✓", copy_fail: "Gagal menyalin — salin manual dari kotak di bawah.",
    share_move: m => m,
    share_foot: t => `KriptoKu • data CoinGecko • ${t}`,
    week: p => `7 hari: ${p}`,
  },
  en: {
    title: "Solana crypto prices, in Rupiah.",
    subtitle: "No dollar math. See Solana-ecosystem token prices directly in Indonesian rupiah, work out how many tokens your money buys, and follow favorites in plain language.",
    prices_h: "Live prices (Rupiah)", loading: "Loading…",
    tap_hint: "Tap a card to select a token. Tap ☆ to add it to your watchlist.",
    quote_h: "How many tokens for my money?", quote_amount: "I have", quote_token: "Token",
    quote_note: "Estimate at the current CoinGecko market price, before exchange/DEX fees & spread. Prices move every second — the final amount may differ. Not financial advice.",
    detail_h: "Detail", watch_h: "My watchlist", share_h: "Shareable price card",
    copy_btn: "Copy text (WhatsApp / X)", refresh: "↻ Refresh prices",
    footer: "Price data: CoinGecko API (vs_currency=idr). Solana pool info: GeckoTerminal (CoinGecko onchain dataset). Read-only public data — no wallet, no trading. Not financial advice; crypto is high-risk.",
    updated: t => `Live CoinGecko data • updated ${t} (your time)`,
    load_fail: "Could not load live prices. Check your connection and refresh.",
    unavailable: "price unavailable",
    watch_empty: "Nothing watched yet. Tap ☆ on a price card to add a token.",
    quote_main: (idr, amt, sym) => `${idr} ≈ <span class="tok">${amt} ${sym}</span>`,
    quote_sub: (price, sym, a, b) => `Current price ${price} per 1 ${sym}. After an illustrative 0.5% deduction ≈ ${a} ${sym}; 1% ≈ ${b} ${sym}.`,
    chart_note: (sym, lo, hi) => `${sym} price chart, last 7 days in rupiah (CoinGecko). Low ${lo} • high ${hi}.`,
    pool: (name, dex, reserve, vol) => `Trades on Solana — busiest pool (highest 24h volume): <b>${name}</b> (${dex}), liquidity ≈ $${reserve}, 24h volume ≈ $${vol}.`,
    pool_fail: "Solana pool info could not be loaded.",
    mint: "Solana mint address",
    copied: "Copied ✓", copy_fail: "Copy failed — copy manually from the box below.",
    share_move: m => m,
    share_foot: t => `KriptoKu • CoinGecko data • ${t}`,
    week: p => `7 days: ${p}`,
  },
};

let lang = localStorage.getItem("kriptoku-lang") || "id";
let tokens = [];
let selectedId = "solana";
let watch = JSON.parse(localStorage.getItem("kriptoku-watch") || '["solana","bonk"]');
let fetchedAt = null;

const $ = id => document.getElementById(id);
const t = () => I18N[lang];

function fmtIdr(v) {
  if (v == null) return "—";
  const a = Math.abs(v);
  const d = a >= 10000 ? 0 : a >= 1 ? 2 : a >= 0.01 ? 4 : 8;
  return "Rp" + v.toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d });
}
function fmtAmt(v) {
  if (v == null) return "—";
  const d = v >= 1000 ? 2 : v >= 1 ? 4 : v >= 0.001 ? 6 : 8;
  return v.toLocaleString("id-ID", { minimumFractionDigits: 0, maximumFractionDigits: d });
}
function fmtUsd(v) {
  if (v == null) return "—";
  return "$" + v.toLocaleString("en-US", { maximumFractionDigits: v >= 1 ? 2 : 6 });
}
function fmtBigUsd(v) {
  return Math.round(v).toLocaleString("en-US");
}
function moveClass(pct) { return pct == null || Math.abs(pct) < 0.05 ? "flat" : pct > 0 ? "up" : "down"; }
function localTime(iso) {
  return new Date(iso).toLocaleString(lang === "id" ? "id-ID" : "en-GB",
    { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
function selected() { return tokens.find(x => x.id === selectedId) || tokens[0]; }

function applyLang() {
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const v = t()[el.dataset.i18n];
    if (typeof v === "string") el.textContent = v;
  });
  $("langToggle").textContent = lang === "id" ? "EN" : "ID";
  localStorage.setItem("kriptoku-lang", lang);
  renderAll();
}

function renderCards() {
  $("cards").innerHTML = tokens.map(tok => {
    if (!tok.available) return `<div class="card"><div class="sym">${tok.symbol}</div>
      <div class="name">${tok.name}</div><div class="move flat">${t().unavailable}</div></div>`;
    const starred = watch.includes(tok.id);
    return `<button type="button" class="card ${tok.id === selectedId ? "selected" : ""}" data-id="${tok.id}">
      <span class="star ${starred ? "on" : ""}" data-star="${tok.id}" title="watch">${starred ? "★" : "☆"}</span>
      <div class="sym">${tok.symbol}</div><div class="name">${tok.name}</div>
      <div class="price">${tok.price_idr_fmt}</div>
      <div class="move ${moveClass(tok.change_24h_pct)}">${tok.plain_move_id}</div>
      <div class="usd">≈ ${fmtUsd(tok.price_usd)} • ${t().week((tok.change_7d_pct >= 0 ? "+" : "") + String((tok.change_7d_pct ?? 0).toFixed(1)).replace(".", ",") + "%")}</div>
    </button>`;
  }).join("");
  document.querySelectorAll(".card[data-id]").forEach(c =>
    c.addEventListener("click", e => {
      if (e.target.dataset.star) return;
      selectToken(c.dataset.id);
    }));
  document.querySelectorAll("[data-star]").forEach(s =>
    s.addEventListener("click", e => { e.stopPropagation(); toggleWatch(s.dataset.star); }));
}

function toggleWatch(id) {
  watch = watch.includes(id) ? watch.filter(x => x !== id) : [...watch, id];
  localStorage.setItem("kriptoku-watch", JSON.stringify(watch));
  renderCards(); renderWatch();
}

function renderWatch() {
  const rows = tokens.filter(x => watch.includes(x.id) && x.available);
  $("watchlist").innerHTML = rows.length ? rows.map(tok => `
    <div class="watch-row">
      <span><span class="w-sym">${tok.symbol}</span> — ${lang === "id" ? tok.blurb_id : tok.blurb_en}</span>
      <span><b>${tok.price_idr_fmt}</b> • <span class="${moveClass(tok.change_24h_pct)}">${tok.plain_move_id}</span></span>
    </div>`).join("")
    : `<p class="muted">${t().watch_empty}</p>`;
}

async function renderQuote() {
  const raw = $("idrInput").value.replace(/[^\d]/g, "");
  const idr = parseInt(raw || "0", 10);
  const tok = selected();
  if (!tok || !tok.available || !idr) { $("quoteResult").innerHTML = ""; return; }
  try {
    const r = await fetch(`/api/quote?token=${tok.id}&idr=${idr}`);
    const q = await r.json();
    if (!r.ok) throw new Error(q.error || "quote failed");
    $("quoteResult").innerHTML =
      t().quote_main(q.idr_amount_fmt, fmtAmt(q.token_amount_gross), q.token) +
      `<div class="quote-sub">${t().quote_sub(q.price_idr_fmt, q.token,
        fmtAmt(q.token_amount_after_0_5pct), fmtAmt(q.token_amount_after_1pct))}</div>`;
  } catch (e) {
    $("quoteResult").innerHTML = `<span class="down" style="font-size:16px">${e.message}</span>`;
  }
}

async function renderDetail() {
  const tok = selected();
  if (!tok) return;
  $("detailName").textContent = `${tok.symbol} (${tok.name})`;
  $("tokenSelect").value = tok.id;
  try {
    const r = await fetch(`/api/chart?token=${tok.id}`);
    const c = await r.json();
    if (!r.ok) throw new Error(c.error);
    drawSpark(c.points);
    const vals = c.points.map(p => p.idr);
    $("sparkNote").textContent = t().chart_note(tok.symbol, fmtIdr(Math.min(...vals)), fmtIdr(Math.max(...vals)));
  } catch (e) { $("sparkNote").textContent = t().pool_fail; }
  try {
    const r = await fetch(`/api/pool?token=${tok.id}`);
    const p = await r.json();
    if (!r.ok) throw new Error(p.error);
    $("poolInfo").innerHTML =
      t().pool(p.pool_name, p.dex, fmtBigUsd(p.reserve_usd), fmtBigUsd(p.volume_24h_usd)) +
      `<br><span class="muted small">${t().mint}: <code>${p.mint}</code></span>`;
  } catch (e) { $("poolInfo").innerHTML = `<span class="muted">${t().pool_fail}</span>`; }
}

function drawSpark(points) {
  const cv = $("spark"), ctx = cv.getContext("2d");
  const W = cv.width, H = cv.height, pad = 24;
  ctx.clearRect(0, 0, W, H);
  const vals = points.map(p => p.idr);
  const lo = Math.min(...vals), hi = Math.max(...vals), span = (hi - lo) || 1;
  const up = vals[vals.length - 1] >= vals[0];
  ctx.beginPath();
  points.forEach((p, i) => {
    const x = pad + (W - 2 * pad) * i / (points.length - 1);
    const y = H - pad - (H - 2 * pad) * (p.idr - lo) / span;
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  });
  ctx.strokeStyle = up ? "#14f195" : "#ff6b7a";
  ctx.lineWidth = 3; ctx.lineJoin = "round"; ctx.stroke();
}

function renderShare() {
  const tok = selected();
  if (!tok || !tok.available) return;
  const when = fetchedAt ? localTime(fetchedAt) : "";
  $("shareCard").innerHTML = `
    <div class="sc-sym">${tok.symbol} • ${tok.name.toUpperCase()} • EKOSISTEM SOLANA</div>
    <div class="sc-price">${tok.price_idr_fmt}</div>
    <div class="sc-move ${moveClass(tok.change_24h_pct)}" style="color:${tok.change_24h_pct >= 0 ? "#14f195" : "#ff8b96"}">${tok.plain_move_id} (${tok.change_24h_fmt})</div>
    <div class="sc-foot">${t().share_foot(when)} • bukan saran finansial</div>`;
  $("shareText").textContent =
    `${tok.symbol} (${tok.name}) sekarang ${tok.price_idr_fmt} — ${tok.plain_move_id} (${tok.change_24h_fmt}).\n` +
    `≈ ${fmtUsd(tok.price_usd)} • data CoinGecko, ${when}.\n` +
    `Dilihat di KriptoKu — harga kripto Solana dalam Rupiah. Bukan saran finansial.`;
}

function renderAll() {
  if (!tokens.length) return;
  if (fetchedAt) $("stamp").textContent = t().updated(localTime(fetchedAt));
  renderCards(); renderWatch(); renderShare(); renderQuote();
}

function selectToken(id) {
  selectedId = id;
  renderCards(); renderShare(); renderQuote(); renderDetail();
}

async function loadPrices() {
  try {
    const r = await fetch("/api/prices");
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || "load failed");
    tokens = d.tokens; fetchedAt = d.fetched_at;
    const sel = $("tokenSelect");
    sel.innerHTML = tokens.map(x => `<option value="${x.id}">${x.symbol} — ${x.name}</option>`).join("");
    sel.value = selectedId;
    renderAll(); renderDetail();
  } catch (e) {
    $("stamp").textContent = t().load_fail;
    $("cards").innerHTML = `<p class="down">${e.message}</p>`;
  }
}

$("langToggle").addEventListener("click", () => { lang = lang === "id" ? "en" : "id"; applyLang(); });
$("refreshBtn").addEventListener("click", loadPrices);
$("tokenSelect").addEventListener("change", e => selectToken(e.target.value));
let quoteTimer;
$("idrInput").addEventListener("input", () => {
  const digits = $("idrInput").value.replace(/[^\d]/g, "");
  $("idrInput").value = digits ? Number(digits).toLocaleString("id-ID") : "";
  clearTimeout(quoteTimer); quoteTimer = setTimeout(renderQuote, 350);
});
document.querySelectorAll(".quick button").forEach(b =>
  b.addEventListener("click", () => {
    $("idrInput").value = Number(b.dataset.amt).toLocaleString("id-ID");
    renderQuote();
  }));
$("copyBtn").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("shareText").textContent);
    $("copyMsg").textContent = t().copied;
  } catch (e) { $("copyMsg").textContent = t().copy_fail; }
});

applyLang();
loadPrices();
