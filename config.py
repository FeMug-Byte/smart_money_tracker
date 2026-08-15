import os
from dotenv import load_dotenv

# Load environment variables from your .env file
load_dotenv()

# Solana RPC Endpoints (reads from .env, falls back to public node if empty)
SOLANA_RPC_URL = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
SOLANA_WSS_URL = os.getenv("SOLANA_WSS_URL", "wss://api.mainnet-beta.solana.com")

# Target Wallets to Monitor (Smart Money / Whales)
# Replace these example public keys with the actual Solana wallet addresses you want to track
TARGET_WALLETS = [
    "5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1",
    "GThL1E1m9B23sXv9sY3QW2T3Y1K3u5Q544fKrFoe6tsE",
]

# Filtering Constraints
MIN_SOL_AMOUNT = 0.5  # Ignore micro-transactions smaller than 0.5 SOL

if __name__ == "__main__":
    print(" Configuration loaded successfully!")
    print(f"RPC Endpoint: {SOLANA_RPC_URL}")
    print(f"Tracking {len(TARGET_WALLETS)} wallets.")