import time
import pandas as pd
import streamlit as st
import tracker_backend as backend
import safety
import executor

# -------------------------------------------------------------------
# Page Config & Custom Styling
# -------------------------------------------------------------------
st.set_page_config(
    page_title="Smart Money Copy Trader & Position Manager",
    page_icon="⚡",
    layout="wide",
)

st.title("⚡ Smart Money Copy Trader & Active Position Manager")
st.caption(
    "Real-Time Solana Wallet Tracking | Pre-Execution Safety Guards | Automated Trading & PnL Engine"
)

# Initialize active positions session state storage if not existing
if "active_positions" not in st.session_state:
    st.session_state.active_positions = {}
    # Structure:
    # {
    #   "TOKEN_MINT": {
    #       "entry_price": float,
    #       "raw_amount": int,
    #       "buy_tx": str,
    #       "timestamp": str
    #   }
    # }

# -------------------------------------------------------------------
# Sidebar Control Panel
# -------------------------------------------------------------------
st.sidebar.header("⚙️ Execution Settings")

mode = st.sidebar.radio(
    "Select Execution Mode:",
    ["1. Semi-Automated (Manual Confirmation)", "2. 100% Fully Automated"],
    help="Semi-Auto asks for approval before sending swaps. Fully Auto trades signals instantly.",
)

st.sidebar.markdown("---")
st.sidebar.subheader("🛡️ Risk Guard Controls")

min_liquidity_filter = st.sidebar.slider(
    "Min Liquidity Guard ($)",
    min_value=1000,
    max_value=100000,
    value=5000,
    step=1000,
    help="Tokens below this liquidity pool size will be blocked automatically.",
)

default_trade_amount = st.sidebar.number_input(
    "Fixed Trade Size (SOL):",
    min_value=0.001,
    max_value=10.0,
    value=0.01,
    step=0.005,
)

max_slippage = st.sidebar.slider(
    "Max Slippage Tolerance (%)",
    min_value=0.5,
    max_value=10.0,
    value=1.5,
    step=0.5,
)

# -------------------------------------------------------------------
# Main UI Tabs
# -------------------------------------------------------------------
tab_leaderboard, tab_positions, tab_terminal = st.tabs(
    ["🏆 Smart Money Leaderboard", "📊 Active Positions & PnL", "💻 Execution Terminal"]
)

# -------------------------------------------------------------------
# TAB 1: Smart Money Leaderboard
# -------------------------------------------------------------------
with tab_leaderboard:
    st.subheader("📊 Top Performing Tracked Smart Money Wallets")

    if st.button("🔄 Refresh Wallet Leaderboard", use_container_width=True):
        st.cache_data.clear()

    wallets_df = backend.get_top_smart_wallets()

    if not wallets_df.empty:
        st.dataframe(
            wallets_df,
            column_config={
                "wallet_address": st.column_config.TextColumn("Wallet Address"),
                "win_rate": st.column_config.ProgressColumn(
                    "Win Rate", format="%.0f%%", min_value=0, max_value=100
                ),
                "total_pnl_sol": st.column_config.NumberColumn("Total PnL (SOL)", format="%.2f SOL"),
                "total_trades": st.column_config.NumberColumn("Total Trades"),
            },
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.warning("No tracked wallet data found in database.")

# -------------------------------------------------------------------
# TAB 2: Active Positions & Live PnL Tracker
# -------------------------------------------------------------------
with tab_positions:
    st.subheader("📊 Open Positions & Live PnL Manager")

    # Emergency Panic Sell All Button
    col_panic, col_blank = st.columns([1, 3])
    with col_panic:
        if st.button("🚨 EMERGENCY PANIC SELL ALL", type="primary", use_container_width=True):
            if not st.session_state.active_positions:
                st.info("No active positions to sell.")
            else:
                st.warning("⚠️ Liquidating all open positions back to SOL...")
                sold_tokens = []
                for token_mint, pos in list(st.session_state.active_positions.items()):
                    st.write(f"Selling {token_mint[:8]}...")
                    tx = executor.execute_jupiter_sell(token_mint, pos["raw_amount"])
                    if tx:
                        st.success(f"Sold {token_mint[:8]}! TX: {tx}")
                        sold_tokens.append(token_mint)
                    else:
                        st.error(f"Failed to sell {token_mint[:8]}")
                
                # Remove sold tokens from state
                for token_mint in sold_tokens:
                    del st.session_state.active_positions[token_mint]
                st.rerun()

    st.markdown("---")

    if not st.session_state.active_positions:
        st.info("No active open positions currently being tracked.")
    else:
        # Build active positions view
        for token_mint, pos_data in list(st.session_state.active_positions.items()):
            with st.container():
                col_info, col_pnl, col_action = st.columns([3, 2, 2])

                entry_price = pos_data["entry_price"]
                current_price = executor.get_token_price_in_sol(token_mint)
                
                if entry_price > 0 and current_price > 0:
                    pnl_pct = ((current_price - entry_price) / entry_price) * 100.0
                else:
                    pnl_pct = 0.0

                with col_info:
                    st.markdown(f"**Token Mint:** `{token_mint}`")
                    st.caption(f"Entry Price: `{entry_price:.6f} SOL` | Opened: {pos_data.get('timestamp', 'N/A')}")

                with col_pnl:
                    pnl_color = "green" if pnl_pct >= 0 else "red"
                    st.markdown(f"Current Price: `{current_price:.6f} SOL`")
                    st.markdown(f"Live PnL: **:{pnl_color}[{pnl_pct:+.2f}%]**")

                with col_action:
                    if st.button(f"🔴 Sell Position", key=f"sell_{token_mint}", use_container_width=True):
                        st.info(f"Selling position {token_mint[:8]}...")
                        tx_hash = executor.execute_jupiter_sell(token_mint, pos_data["raw_amount"])
                        if tx_hash:
                            st.success(f"Position Liquidated! TX: {tx_hash}")
                            del st.session_state.active_positions[token_mint]
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Failed to execute sell order.")
            st.divider()

# -------------------------------------------------------------------
# TAB 3: Execution Terminal
# -------------------------------------------------------------------
with tab_terminal:
    if "1. Semi-Automated" in mode:
        st.subheader("🎯 Semi-Automated Execution Terminal")
        st.info("Manual Safety Check & Trade Dispatch Mode")

        col_input, col_action = st.columns([3, 1])

        with col_input:
            target_token = st.text_input(
                "Enter Solana Target Token Mint Address:",
                value="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
                placeholder="Paste token address...",
            )

        with col_action:
            st.write(" ")
            st.write(" ")
            if st.button("🚀 Confirm & Execute Swap", use_container_width=True):
                slippage_bps = int(max_slippage * 100)

                st.info("🔍 Running pre-execution safety checks...")
                is_safe, status_msg = safety.run_full_safety_check(
                    token_mint=target_token, min_liquidity=min_liquidity_filter
                )

                if not is_safe:
                    st.error(f"🛑 Trade Cancelled by Safety Guard: {status_msg}")
                else:
                    st.success(f"✅ Safety Verified: {status_msg}")
                    
                    # Fetch entry price before buying
                    entry_price = executor.get_token_price_in_sol(target_token)

                    # Execute Jupiter Buy
                    tx_hash = executor.execute_jupiter_buy(
                        target_token_mint=target_token,
                        amount_in_sol=default_trade_amount,
                        slippage_bps=slippage_bps,
                    )

                    if tx_hash:
                        st.balloons()
                        st.success(f"🎉 Trade Executed Successfully!")
                        st.markdown(f"**Solscan Link:** [View Transaction](https://solscan.io/tx/{tx_hash})")

                        # Record position in state tracker
                        raw_token_amount = int(default_trade_amount * 1_000_000_000) # Estimate raw amount
                        st.session_state.active_positions[target_token] = {
                            "entry_price": entry_price,
                            "raw_amount": raw_token_amount,
                            "buy_tx": tx_hash,
                            "timestamp": time.strftime("%H:%M:%S"),
                        }
                    else:
                        st.error("❌ Swap Execution Failed. Check terminal logs.")

    else:
        st.subheader("🤖 100% Fully Automated Listener Mode")
        st.warning("⚠️ Autonomous Execution Active! Bot will auto-execute trades when signals arrive.")

        st.markdown(f"**Active Liquidity Filter:** `${min_liquidity_filter:,.2f}`")
        st.markdown(f"**Auto Trade Size:** `{default_trade_amount} SOL`")

        col_run, col_stop = st.columns(2)
        start_auto = col_run.button("▶️ Start Auto Listener", type="primary", use_container_width=True)
        stop_auto = col_stop.button("⏹️ Pause Listener", use_container_width=True)

        log_box = st.empty()

        if start_auto:
            st.session_state["auto_running"] = True

        if stop_auto:
            st.session_state["auto_running"] = False

        if st.session_state.get("auto_running", False):
            log_box.code("--> [Auto-Loop Active] Listening for smart wallet swap transactions...")
            
            # Poll signals
            latest_signal = backend.get_latest_wallet_signal()
            if latest_signal:
                detected_token_mint = latest_signal["token_mint"]
                log_box.code(f"--> [SIGNAL DETECTED] Smart Wallet copied! Token: {detected_token_mint}")

                # Run safety inspection
                is_safe, status_msg = safety.run_full_safety_check(
                    token_mint=detected_token_mint, min_liquidity=min_liquidity_filter
                )

                if is_safe:
                    log_box.code(f"--> ✅ Safety Passed: {status_msg}\n--> Executing auto-buy...")
                    
                    entry_price = executor.get_token_price_in_sol(detected_token_mint)
                    tx_hash = executor.execute_jupiter_buy(
                        target_token_mint=detected_token_mint,
                        amount_in_sol=default_trade_amount,
                        slippage_bps=int(max_slippage * 100),
                    )

                    if tx_hash:
                        log_box.code(f"--> 🎉 Auto-Buy Successful! TX: https://solscan.io/tx/{tx_hash}")
                        # Record position in state tracker
                        st.session_state.active_positions[detected_token_mint] = {
                            "entry_price": entry_price,
                            "raw_amount": int(default_trade_amount * 1_000_000_000),
                            "buy_tx": tx_hash,
                            "timestamp": time.strftime("%H:%M:%S"),
                        }
                    else:
                        log_box.code("--> ❌ Auto-Buy Execution Failed.")
                else:
                    log_box.code(f"--> 🛑 SAFETY BLOCKED: {status_msg}\n--> Trade skipped.")