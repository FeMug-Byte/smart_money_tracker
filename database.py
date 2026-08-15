import os
import duckdb

DB_DIR = "data"
DB_PATH = os.path.join(DB_DIR, "tracker.duckdb")

def init_db():
    # Ensure the data directory exists
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)

    # Connect to DuckDB (creates the file if it doesn't exist)
    conn = duckdb.connect(DB_PATH)
    
    # Table for raw observed trades from tracked wallets
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            signature VARCHAR PRIMARY KEY,
            wallet_address VARCHAR,
            token_mint VARCHAR,
            tx_type VARCHAR,        -- 'BUY' or 'SELL'
            amount_sol DOUBLE,
            token_amount DOUBLE,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Table for calculated smart money scores & metrics
    conn.execute("""
        CREATE TABLE IF NOT EXISTS wallet_metrics (
            wallet_address VARCHAR PRIMARY KEY,
            total_pnl_usd DOUBLE,
            win_rate DOUBLE,
            total_trades INT,
            tag VARCHAR,            -- 'Smart Money', 'Sniper', 'Insider', etc.
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    conn.close()
    print("✅ DuckDB initialized successfully! Tables created.")

if __name__ == "__main__":
    init_db()
    # --- YOUR EXISTING CODE ---
# Keep whatever code you already had at the top of database.py right here!


# --- ADD THIS NEW SECTION AT THE BOTTOM ---
import duckdb

DB_PATH = "smart_money.duckdb"

def init_paper_trading_tables():
    """Creates the paper trading tables if they don't exist yet."""
    conn = duckdb.connect(DB_PATH)
    
    # 1. Create the trades log table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS paper_trades (
            trade_id VARCHAR PRIMARY KEY,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            symbol VARCHAR NOT NULL,
            trade_type VARCHAR NOT NULL,     -- 'BUY' or 'SELL'
            entry_price DOUBLE NOT NULL,
            exit_price DOUBLE,
            position_size DOUBLE NOT NULL,  -- Amount or lot size
            leverage INT DEFAULT 1,
            stop_loss DOUBLE,
            take_profit DOUBLE,
            status VARCHAR DEFAULT 'OPEN',   -- 'OPEN' or 'CLOSED'
            pnl DOUBLE DEFAULT 0.0,         -- Realized Profit/Loss
            notes VARCHAR
        );
    """)
    
    # 2. Create the account state table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS paper_account (
            account_id VARCHAR PRIMARY KEY,
            initial_balance DOUBLE DEFAULT 10000.0,
            current_balance DOUBLE DEFAULT 10000.0,
            equity DOUBLE DEFAULT 10000.0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # 3. Add a default $10,000 account if one isn't set up yet
    account_exists = conn.execute("SELECT COUNT(*) FROM paper_account").fetchone()[0]
    if account_exists == 0:
        conn.execute("""
            INSERT INTO paper_account (account_id, initial_balance, current_balance, equity)
            VALUES ('MAIN_ACC', 10000.0, 10000.0, 10000.0);
        """)
        print("Initial paper account created with $10,000 balance!")
    else:
        print("Paper trading tables are ready.")

    conn.close()

# Run initialization when executing this file directly
if __name__ == "__main__":
    init_paper_trading_tables()