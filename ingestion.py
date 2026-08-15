from datetime import datetime
import random
import time
import duckdb

DB_PATH = "smart_money.duckdb"

WALLETS = [
    "5Q544fKrFoe6tsEbD7S8EmxGTJYyF44w5Q",
    "7Ytt92V9n2z6fHk8n29sJkWgS4VpQ37K8w",
    "2kM56P9zLqN34aYtW1vR8zK9pX38sL11vM",
    "9xQeWvG816bUx9EPjHmaT23yLv75D182aQ",
    "3aR7Z8n4M2vX9kW1vQ8pL37sK29pM11vL3",
]

TOKENS = ["SOL", "BONK", "JUP", "WIF", "RAY"]


def log_swap(wallet, token, side, amt_usd, price, pnl=0.0):
    """Inserts an incoming DEX swap into DuckDB."""
    conn = duckdb.connect(DB_PATH)
    tx_hash = f"tx_sol_live_{int(time.time() * 1000)}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    token_amt = round(amt_usd / price, 4)

    conn.execute(
        "INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [tx_hash, timestamp, wallet, token, side, amt_usd, token_amt, price, pnl],
    )
    conn.close()
    print(
        f"[{timestamp}] Logged {side} swap: {wallet[:6]}... {token} (${amt_usd:,.2f})"
    )


def start_ingestion_loop(interval_seconds=3):
    """Simulates a continuous websocket stream emitting DEX swaps."""
    print("🚀 Starting Solana transaction stream listener...")
    while True:
        w = random.choice(WALLETS)
        t = random.choice(TOKENS)
        side = random.choice(["BUY", "SELL"])
        amt_usd = round(random.uniform(500, 15000), 2)
        price = round(random.uniform(0.1, 190.0), 4)
        pnl = round(random.uniform(-1000, 5000), 2) if side == "SELL" else 0.0

        log_swap(w, t, side, amt_usd, price, pnl)
        time.sleep(interval_seconds)


if __name__ == "__main__":
    start_ingestion_loop()