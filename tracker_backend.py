import sqlite3
import pandas as pd

DB_PATH = "smart_money.db"


def get_db_connection():
    """Returns a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_top_smart_wallets() -> pd.DataFrame:
    """Fetches the leaderboard of top performing smart wallets.

    Returns a pandas DataFrame.
    """
    try:
        conn = get_db_connection()
        query = """
            SELECT 
                wallet_address,
                win_rate,
                total_pnl_sol,
                total_trades
            FROM smart_wallets
            ORDER BY total_pnl_sol DESC
            LIMIT 20
        """
        df = pd.read_sql_query(query, conn)
        conn.close()

        if not df.empty:
            return df

    except Exception as e:
        print(f"[-] Database fetch error: {e}")

    # Fallback mock data if database table is empty or not yet seeded
    mock_data = {
        "wallet_address": [
            "5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1",
            "7G21K2aGqTj6tU5e1MvL5kY7rB7pE3mW2qN1xzybapC8",
            "9A12B3cD4eF5gH6iJ7kL8mN9oP0qR1sT2uV3wX4yZ5a6",
        ],
        "win_rate": [78.5, 69.2, 84.1],
        "total_pnl_sol": [142.50, 89.10, 210.45],
        "total_trades": [45, 32, 61],
    }
    return pd.DataFrame(mock_data)


def get_latest_wallet_signal() -> dict:
    """Fetches the most recent trade signal from tracked smart wallets.

    Returns a dictionary with token_mint details or None.
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT token_mint, wallet_address, timestamp 
            FROM trade_signals 
            ORDER BY timestamp DESC 
            LIMIT 1
        """)
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "token_mint": row["token_mint"],
                "wallet_address": row["wallet_address"],
                "timestamp": row["timestamp"],
            }
    except Exception as e:
        print(f"[-] Signal fetch error: {e}")

    return None