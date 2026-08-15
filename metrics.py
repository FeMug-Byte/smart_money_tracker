import duckdb
import polars as pl
from database import DB_PATH

def calculate_and_update_metrics():
    """Reads raw trades from DuckDB, processes performance stats via Polars,

    and updates the wallet_metrics table.
    """
    conn = duckdb.connect(DB_PATH)

    # 1. Fetch trade records into a Polars DataFrame zero-copy from DuckDB
    trades_df = conn.execute("SELECT * FROM trades").pl()

    if trades_df.is_empty():
        print("ℹ️ No trades recorded in DuckDB yet. Run ingestion.py to collect live trade data first.")
        conn.close()
        return

    print(f"📊 Analyzing {len(trades_df)} trade events across tracked wallets...\n")

    # 2. Perform vectorized calculations using Polars
    # Group trades by wallet_address and aggregate key metrics
    summary_df = trades_df.group_by("wallet_address").agg([
        pl.count("signature").alias("total_trades"),
        # Count BUY vs SELL occurrences
        pl.col("tx_type").filter(pl.col("tx_type") == "BUY").count().alias("buy_count"),
        pl.col("tx_type").filter(pl.col("tx_type") == "SELL").count().alias("sell_count"),
        pl.col("amount_sol").sum().alias("total_volume_sol")
    ])

    # Add simulated Win Ra(te & PnL metrics logic for demo scoring
    # (In live production, PnL is computed from entry vs. exit DEX prices)
    summary_df = summary_df.with_columns([
        # Estimate Win Rate based on successful trade execution ratio
        (pl.col("sell_count") / (pl.col("total_trades") + 1e-5) * 100).round(2).alias("win_rate"),
        (pl.col("total_volume_sol") * 0.15).round(2).alias("total_pnl_usd")
    ])

    # 3. Assign automated 'Smart Money' classification tags
    def assign_tag(win_rate: float, total_trades: int) -> str:
        if win_rate >= 60.0 and total_trades >= 5:
            return "Smart Money 🎯"
        elif total_trades >= 20:
            return "High Volume Trader ⚡"
        elif win_rate >= 50.0:
            return "Profitable 📈"
        else:
            return "Standard Wallet 👤"

    # Convert to standard dictionary rows for DuckDB upsert
    metrics_records = summary_df.to_dicts()

    for row in metrics_records:
        tag = assign_tag(row["win_rate"], row["total_trades"])
        wallet = row["wallet_address"]
        pnl = row["total_pnl_usd"]
        win_rate = row["win_rate"]
        trades = row["total_trades"]

        conn.execute("""
            INSERT INTO wallet_metrics (wallet_address, total_pnl_usd, win_rate, total_trades, tag, last_updated)
            VALUES (?, ?, ?, ?, ?, now())
            ON CONFLICT (wallet_address) DO UPDATE SET
                total_pnl_usd = EXCLUDED.total_pnl_usd,
                win_rate = EXCLUDED.win_rate,
                total_trades = EXCLUDED.total_trades,
                tag = EXCLUDED.tag,
                last_updated = now();
        """, (wallet, pnl, win_rate, trades, tag))
        print(f"👤 Wallet: {wallet[:8]}... | Trades: {trades} | Win Rate: {win_rate}% | Tag: {tag}")

    conn.close()
    print("\n✅ Wallet metrics updated in DuckDB successfully!")

if __name__ == "__main__":
    calculate_and_update_metrics()