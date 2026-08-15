import sys
import duckdb
import polars as pl
from database import init_db, DB_PATH
from metrics import calculate_and_update_metrics

def show_leaderboard():
    """Displays the current wallet metrics ranking from DuckDB."""
    try:
        conn = duckdb.connect(DB_PATH, read_only=True)
        metrics_df = conn.execute("""
            SELECT wallet_address, total_pnl_usd, win_rate, total_trades, tag, last_updated 
            FROM wallet_metrics 
            ORDER BY win_rate DESC, total_pnl_usd DESC
        """).pl()
        conn.close()

        if metrics_df.is_empty():
            print("\n⚠️ No wallet metrics available yet. Process some trades first!")
            return

        print("\n" + "="*70)
        print("      🏆 SMART MONEY WALLET LEADERBOARD 🏆")
        print("="*70)
        # Display formatted Polars dataframe table
        pl.Config.set_tbl_cols(6)
        pl.Config.set_tbl_width_chars(100)
        print(metrics_df)
        print("="*70 + "\n")

    except Exception as e:
        print(f"⚠️ Error reading leaderboard: {e}")

def main():
    # Ensure database tables exist
    init_db()

    print("\n⚡ Welcome to Smart Money Tracker CLI ⚡")
    print("1. View Wallet Leaderboard")
    print("2. Calculate & Update Metrics")
    print("3. Exit")

    choice = input("\nSelect an option (1-3): ").strip()

    if choice == "1":
        show_leaderboard()
    elif choice == "2":
        calculate_and_update_metrics()
    elif choice == "3":
        print("👋 Exiting Smart Money Tracker. Bye!")
        sys.exit(0)
    else:
        print("❌ Invalid option.")

if __name__ == "__main__":
    main()