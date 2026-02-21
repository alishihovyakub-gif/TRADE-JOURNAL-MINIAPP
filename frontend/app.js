const tg = window.Telegram?.WebApp;
if (tg) tg.ready();

const statsEl = document.getElementById("stats");
const bodyEl = document.getElementById("tradesBody");
const syncBtn = document.getElementById("syncBtn");
const daysInput = document.getElementById("daysInput");

function fmt(n, d = 4) {
  return Number(n || 0).toFixed(d);
}

function fmtUsd(n) {
  return Number(n || 0).toFixed(2);
}

function fmtDuration(sec) {
  sec = Number(sec || 0);
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  return `${h}h ${m}m`;
}

function statCard(k, v) {
  return `<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`;
}

async function loadStats() {
  const res = await fetch("/api/stats");
  const s = await res.json();

  statsEl.innerHTML = [
    statCard("Сделок", s.total_trades || 0),
    statCard("Total PnL", `${fmtUsd(s.total_pnl_usdt)} USDT`),
    statCard("Avg PnL", `${fmtUsd(s.avg_pnl_usdt)} USDT`),
    statCard("Avg Profit", `${fmtUsd(s.avg_profit_usdt)} USDT`),
    statCard("Avg Loss", `${fmtUsd(s.avg_loss_usdt)} USDT`),
    statCard("Avg PnL %", `${fmt(s.avg_pnl_pct, 2)}%`),
    statCard("Win/Loss", `${s.wins || 0} / ${s.losses || 0}`),
    statCard("Avg Duration", fmtDuration(s.avg_duration_sec || 0)),
  ].join("");
}

async function loadTrades() {
  const res = await fetch("/api/trades?limit=200");
  const data = await res.json();

  bodyEl.innerHTML = (data.items || [])
    .map((t) => {
      const pnlClass = Number(t.pnl_usdt) >= 0 ? "pos" : "neg";
      return `
        <tr>
          <td>${t.symbol}</td>
          <td>${fmt(t.qty, 6)}</td>
          <td>${fmt(t.entry_price, 6)}</td>
          <td>${fmt(t.exit_price, 6)}</td>
          <td>${fmtUsd(t.entry_value_usdt)}</td>
          <td>${fmtUsd(t.exit_value_usdt)}</td>
          <td>${fmtUsd(t.total_fee_usdt)}</td>
          <td class="${pnlClass}">${fmtUsd(t.pnl_usdt)}</td>
          <td class="${pnlClass}">${fmt(t.pnl_pct, 2)}%</td>
          <td>${fmtDuration(t.duration_sec)}</td>
        </tr>
      `;
    })
    .join("");
}

async function syncBybit() {
  syncBtn.disabled = true;
  syncBtn.textContent = "Sync...";

  try {
    const days = Math.max(1, Math.min(365, Number(daysInput.value || 30)));
    const res = await fetch("/api/sync/bybit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ days }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Sync error");
    }

    await loadStats();
    await loadTrades();
    alert("Синхронизация завершена");
  } catch (e) {
    const message = String(e && e.message ? e.message : "");
    if (message === "Failed to fetch" || message === "Load failed") {
      alert("Ошибка сети. Перезапусти мини-приложение через /start в боте.");
    } else {
      alert(`Ошибка: ${message || "неизвестная"}`);
    }
  } finally {
    syncBtn.disabled = false;
    syncBtn.textContent = "Sync Bybit";
  }
}

syncBtn.addEventListener("click", syncBybit);

loadStats();
loadTrades();
