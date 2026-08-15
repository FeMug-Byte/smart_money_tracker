import os
import time
import base64
import requests
import base58
from dotenv import load_dotenv
from solders.keypair import Keypair
from solders.transaction import VersionedTransaction

# Load secret keys from .env
load_dotenv()

# Mainnet Solana RPC connection
RPC_URL = "https://api.mainnet-beta.solana.com"

# Native SOL mint address on Solana
SOL_MINT = "So11111111111111111111111111111111111111112"


def get_bot_keypair():
    """Loads bot keypair from .env secret key."""
    private_key_str = os.getenv("BOT_PRIVATE_KEY")
    if not private_key_str:
        raise ValueError("BOT_PRIVATE_KEY missing in .env! Run create_wallet.py first.")

    try:
        secret_bytes = base58.b58decode(private_key_str)
        return Keypair.from_bytes(secret_bytes)
    except Exception:
        return Keypair.from_base58_string(private_key_str)


def send_raw_transaction(signed_tx_bytes: bytes) -> str:
    """Broadcasts a signed raw transaction to the Solana network via JSON-RPC."""
    tx_base64 = base64.b64encode(signed_tx_bytes).decode("utf-8")

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "sendTransaction",
        "params": [
            tx_base64,
            {"encoding": "base64", "preflightCommitment": "confirmed"},
        ],
    }

    response = requests.post(RPC_URL, json=payload).json()

    if "result" in response:
        return response["result"]
    else:
        print(f"[-] RPC Broadcast Error: {response.get('error')}")
        return None


def get_token_price_in_sol(token_mint: str) -> float:
    """
    Fetches live token price in SOL using DexScreener & Jupiter APIs with fallback.
    """
    # 1. Primary Source: DexScreener
    try:
        url = f"https://api.dexscreener.com/latest/dex/tokens/{token_mint}"
        res = requests.get(url, timeout=5).json()
        pairs = res.get("pairs", [])
        
        if pairs:
            # Find the best pair paired with SOL or native currency
            sol_pair = next((p for p in pairs if p.get("quoteToken", {}).get("symbol") in ["SOL", "WSOL"]), pairs[0])
            price_native = float(sol_pair.get("priceNative", 0.0))
            if price_native > 0:
                return price_native
    except Exception:
        pass

    # 2. Secondary Fallback Source: Jupiter API
    try:
        url = f"https://price.jup.ag/v4/price?id={token_mint}"
        res = requests.get(url, timeout=5).json()
        price_sol = float(res.get("data", {}).get("price", 0.0))
        if price_sol > 0:
            return price_sol
    except Exception:
        pass

    print(f"[-] Price Fetch Error: Could not retrieve price for {token_mint[:8]}...")
    return 0.0


def execute_jupiter_swap(
    input_mint: str,
    output_mint: str,
    amount_raw: int,
    slippage_bps: int = 100,
) -> str:
    """Executes a swap from input_mint to output_mint on Jupiter DEX."""
    try:
        keypair = get_bot_keypair()
        user_pubkey = str(keypair.pubkey())

        # 1. Fetch Swap Route Quote
        quote_url = (
            f"https://quote-api.jup.ag/v6/quote?"
            f"inputMint={input_mint}&outputMint={output_mint}&amount={amount_raw}&slippageBps={slippage_bps}"
        )
        quote_res = requests.get(quote_url).json()

        if "error" in quote_res or not quote_res:
            print(
                f"[-] Quote Error: {quote_res.get('error', 'Unable to fetch route')}"
            )
            return False

        # 2. Get Swap Transaction Payload
        swap_payload = {
            "quoteResponse": quote_res,
            "userPublicKey": user_pubkey,
            "wrapAndUnwrapSol": True,
        }
        swap_res = requests.post(
            "https://quote-api.jup.ag/v6/swap", json=swap_payload
        ).json()

        if "swapTransaction" not in swap_res:
            print("[-] Failed to retrieve swap transaction payload.")
            return False

        # 3. Sign Transaction
        raw_tx = base64.b64decode(swap_res["swapTransaction"])
        transaction = VersionedTransaction.from_bytes(raw_tx)
        signature = keypair.sign_message(transaction.message)
        signed_tx = VersionedTransaction.populate(
            transaction.message, [signature]
        )

        # 4. Broadcast to Solana Network
        tx_hash = send_raw_transaction(bytes(signed_tx))
        return tx_hash

    except Exception as e:
        print(f"[-] Swap Execution Error: {e}")
        return False


def execute_jupiter_buy(
    target_token_mint: str,
    amount_in_sol: float = 0.01,
    slippage_bps: int = 100,
) -> str:
    """Wrapper function to Buy target token using SOL."""
    lamports = int(amount_in_sol * 1_000_000_000)
    print(
        f"\n[+] BUY ORDER: {amount_in_sol} SOL -> Token: {target_token_mint}"
    )
    return execute_jupiter_swap(SOL_MINT, target_token_mint, lamports, slippage_bps)


def execute_jupiter_sell(
    target_token_mint: str,
    token_amount_raw: int,
    slippage_bps: int = 150,
) -> str:
    """Wrapper function to Sell target token back into SOL."""
    print(f"\n[-] SELL ORDER: Token {target_token_mint} -> SOL")
    return execute_jupiter_swap(
        target_token_mint, SOL_MINT, token_amount_raw, slippage_bps
    )


def monitor_position_tp_sl(
    token_mint: str,
    entry_price_sol: float,
    token_amount_raw: int,
    take_profit_pct: float = 50.0,
    stop_loss_pct: float = 15.0,
    check_interval_sec: int = 5,
):
    """
    Position Manager: Polls price until Take-Profit or Stop-Loss is hit,
    then automatically sells the entire position back into SOL.
    """
    tp_target = entry_price_sol * (1.0 + (take_profit_pct / 100.0))
    sl_target = entry_price_sol * (1.0 - (stop_loss_pct / 100.0))

    print("=" * 60)
    print(f"POSITION MONITOR STARTED: {token_mint[:8]}...")
    print(f"Entry Price   : {entry_price_sol:.6f} SOL")
    print(f"Take-Profit   : {tp_target:.6f} SOL (+{take_profit_pct}%)")
    print(f"Stop-Loss     : {sl_target:.6f} SOL (-{stop_loss_pct}%)")
    print("=" * 60)

    while True:
        current_price = get_token_price_in_sol(token_mint)

        if current_price > 0:
            pnl_pct = (
                (current_price - entry_price_sol) / entry_price_sol
            ) * 100.0
            print(
                f"[Monitor] Current Price: {current_price:.6f} SOL | PnL: {pnl_pct:+.2f}%"
            )

            # Check Take-Profit condition
            if current_price >= tp_target:
                print(
                    f"\n🎯 TAKE-PROFIT TARGET HIT (+{pnl_pct:.2f}%)! Executing Auto-Sell..."
                )
                tx_hash = execute_jupiter_sell(token_mint, token_amount_raw)
                if tx_hash:
                    print(
                        f"[✓] Take-Profit Sold Successfully! https://solscan.io/tx/{tx_hash}"
                    )
                break

            # Check Stop-Loss condition
            elif current_price <= sl_target:
                print(
                    f"\n🛑 STOP-LOSS TARGET HIT ({pnl_pct:.2f}%)! Executing Auto-Sell..."
                )
                tx_hash = execute_jupiter_sell(token_mint, token_amount_raw)
                if tx_hash:
                    print(
                        f"[✓] Stop-Loss Sold Successfully! https://solscan.io/tx/{tx_hash}"
                    )
                break

        time.sleep(check_interval_sec)


if __name__ == "__main__":
    bot_key = get_bot_keypair()
    print("=" * 60)
    print(f"EXECUTOR READY | Loaded Bot Address: {bot_key.pubkey()}")
    print("=" * 60)