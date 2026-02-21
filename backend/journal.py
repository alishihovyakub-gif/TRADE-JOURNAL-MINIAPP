import json
from typing import Dict, List, Tuple

from backend.database import get_conn


def split_symbol(symbol: str) -> Tuple[str, str]:
    quotes = ("USDT", "USDC", "BTC", "ETH", "EUR")
    for quote in quotes:
        if symbol.endswith(quote) and len(symbol) > len(quote):
            return symbol[: -len(quote)], quote
    return symbol, ""


def fee_to_usdt(symbol: str, price: float, fee: float, fee_currency: str) -> float:
    if not fee_currency:
        return 0.0

    base, quote = split_symbol(symbol)
    if fee_currency == "USDT":
        return fee
    if quote and fee_currency == quote:
        return fee
    if fee_currency == base:
        return fee * price
    return 0.0


def save_fills(bybit_fills: List[Dict]) -> int:
    conn = get_conn()
    cur = conn.cursor()

    inserted = 0
    for item in bybit_fills:
        bybit_exec_id = item.get("execId")
        if not bybit_exec_id:
            continue

        symbol = item.get("symbol", "")
        side = item.get("side", "")
        qty = float(item.get("execQty") or 0)
        price = float(item.get("execPrice") or 0)
        fee = float(item.get("execFee") or 0)
        fee_currency = item.get("feeCurrency", "")
        exec_time = int(item.get("execTime") or 0)

        cur.execute(
            """
            INSERT OR IGNORE INTO fills (
                bybit_exec_id, symbol, side, qty, price, fee, fee_currency, exec_time, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                bybit_exec_id,
                symbol,
                side,
                qty,
                price,
                fee,
                fee_currency,
                exec_time,
                json.dumps(item, ensure_ascii=True),
            ),
        )
        if cur.rowcount > 0:
            inserted += 1

    conn.commit()
    conn.close()
    return inserted


def rebuild_journal() -> int:
    conn = get_conn()
    cur = conn.cursor()

    rows = cur.execute(
        "SELECT symbol, side, qty, price, fee, fee_currency, exec_time FROM fills ORDER BY symbol, exec_time, id"
    ).fetchall()

    cur.execute("DELETE FROM journal_trades")

    grouped: Dict[str, List[dict]] = {}
    for r in rows:
        grouped.setdefault(r["symbol"], []).append(dict(r))

    created = 0

    for symbol, fills in grouped.items():
        lots: List[dict] = []

        for f in fills:
            side = f["side"].lower()
            qty = float(f["qty"])
            price = float(f["price"])
            fee = float(f["fee"])
            fee_currency = f["fee_currency"] or ""
            exec_time = int(f["exec_time"])

            if qty <= 0 or price <= 0:
                continue

            fee_usdt = fee_to_usdt(symbol, price, fee, fee_currency)

            if side == "buy":
                lots.append(
                    {
                        "qty_left": qty,
                        "price": price,
                        "time": exec_time,
                        "fee_per_unit_usdt": (fee_usdt / qty) if qty > 0 else 0.0,
                    }
                )
                continue

            if side != "sell":
                continue

            sell_qty_total = qty
            sell_qty_left = qty
            proceeds_usdt = 0.0
            cost_usdt = 0.0
            buy_fee_usdt = 0.0
            opened_at = None

            while sell_qty_left > 1e-12 and lots:
                lot = lots[0]
                matched = min(sell_qty_left, lot["qty_left"])

                proceeds_usdt += matched * price
                cost_usdt += matched * lot["price"]
                buy_fee_usdt += matched * lot["fee_per_unit_usdt"]

                if opened_at is None:
                    opened_at = lot["time"]

                lot["qty_left"] -= matched
                sell_qty_left -= matched

                if lot["qty_left"] <= 1e-12:
                    lots.pop(0)

            matched_qty = sell_qty_total - sell_qty_left
            if matched_qty <= 1e-12:
                continue

            sell_fee_alloc = fee_usdt * (matched_qty / sell_qty_total) if sell_qty_total > 0 else 0.0
            total_fee_usdt = buy_fee_usdt + sell_fee_alloc
            pnl_usdt = proceeds_usdt - cost_usdt - total_fee_usdt
            pnl_pct = (pnl_usdt / cost_usdt * 100.0) if cost_usdt > 0 else 0.0
            entry_price = (cost_usdt / matched_qty) if matched_qty > 0 else 0.0
            exit_price = (proceeds_usdt / matched_qty) if matched_qty > 0 else 0.0

            if opened_at is None:
                opened_at = exec_time
            duration_sec = max(0, (exec_time - opened_at) // 1000)

            cur.execute(
                """
                INSERT INTO journal_trades (
                    symbol, qty, entry_price, exit_price,
                    entry_value_usdt, exit_value_usdt,
                    total_fee_usdt, pnl_usdt, pnl_pct,
                    opened_at, closed_at, duration_sec
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    symbol,
                    matched_qty,
                    entry_price,
                    exit_price,
                    cost_usdt,
                    proceeds_usdt,
                    total_fee_usdt,
                    pnl_usdt,
                    pnl_pct,
                    opened_at,
                    exec_time,
                    duration_sec,
                ),
            )
            created += 1

    conn.commit()
    conn.close()
    return created


def get_trades(limit: int = 200) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT * FROM journal_trades
        ORDER BY closed_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()

    return [dict(r) for r in rows]


def get_stats() -> Dict:
    conn = get_conn()
    cur = conn.cursor()

    summary = cur.execute(
        """
        SELECT
            COUNT(*) AS total_trades,
            COALESCE(SUM(pnl_usdt), 0) AS total_pnl_usdt,
            COALESCE(AVG(pnl_usdt), 0) AS avg_pnl_usdt,
            COALESCE(AVG(CASE WHEN pnl_usdt > 0 THEN pnl_usdt END), 0) AS avg_profit_usdt,
            COALESCE(AVG(CASE WHEN pnl_usdt < 0 THEN pnl_usdt END), 0) AS avg_loss_usdt,
            COALESCE(AVG(pnl_pct), 0) AS avg_pnl_pct,
            COALESCE(AVG(duration_sec), 0) AS avg_duration_sec
        FROM journal_trades
        """
    ).fetchone()

    wins = cur.execute("SELECT COUNT(*) AS c FROM journal_trades WHERE pnl_usdt > 0").fetchone()["c"]
    losses = cur.execute("SELECT COUNT(*) AS c FROM journal_trades WHERE pnl_usdt < 0").fetchone()["c"]

    conn.close()

    result = dict(summary)
    result["wins"] = wins
    result["losses"] = losses
    return result
