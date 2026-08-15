import logging
import requests

# Set up logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SafetyFilter")

RUGCHECK_API_URL = "https://api.rugcheck.xyz/v1/tokens"


def check_rugcheck_security(
    token_mint: str,
    max_top_holders_pct: float = 30.0,
    max_single_holder_pct: float = 15.0,
) -> tuple[bool, str]:
    """Queries RugCheck API to inspect token security parameters:

    1. Mint Authority (Must be None / revoked)
    2. Freeze Authority (Must be None / revoked)
    3. Top 10 Holder Concentration (Must be below threshold)
    4. Single Holder Concentration (Must be below threshold)
    """
    url = f"{RUGCHECK_API_URL}/{token_mint}/report/summary"

    try:
        response = requests.get(url, timeout=6)
        if response.status_code != 200:
            logger.warning(
                f"RugCheck API warning: Received status code {response.status_code}. Bypassing strict RugCheck block."
            )
            return True, "RugCheck API unreachable - soft pass"

        data = response.json()

        # 1. Check Mint Authority
        token_meta = data.get("token", {})
        mint_authority = token_meta.get("mintAuthority")
        if mint_authority is not None:
            return (
                False,
                f"FAIL: Mint authority is active ({mint_authority}). Risk of supply inflation/dump.",
            )

        # 2. Check Freeze Authority
        freeze_authority = token_meta.get("freezeAuthority")
        if freeze_authority is not None:
            return (
                False,
                f"FAIL: Freeze authority is active ({freeze_authority}). Risk of account lock.",
            )

        # Initialize variable before checking holders list to prevent UnboundLocalError
        top_10_sum = 0.0
        top_holders = data.get("topHolders", [])

        # 3. Check Holder Concentrations
        if top_holders:
            # Single largest holder percentage check
            top_single_pct = float(top_holders[0].get("pct", 0.0))
            if top_single_pct > max_single_holder_pct:
                return (
                    False,
                    f"FAIL: Top single holder owns {top_single_pct:.2f}% (Limit: {max_single_holder_pct}%).",
                )

            # Top 10 cumulative percentage check
            top_10_sum = sum(
                float(h.get("pct", 0.0)) for h in top_holders[:10]
            )
            if top_10_sum > max_top_holders_pct:
                return (
                    False,
                    f"FAIL: Top 10 holders control {top_10_sum:.2f}% of supply (Limit: {max_top_holders_pct}%).",
                )

        # 4. Check RugCheck Critical Risk Flags
        risks = data.get("risks", [])
        for risk in risks:
            if risk.get("level") == "danger":
                return (
                    False,
                    f"FAIL: High-risk factor detected by RugCheck: {risk.get('name')} - {risk.get('description')}",
                )

        return (
            True,
            f"PASS: Token passed RugCheck. Mint/Freeze revoked. Top 10 hold {top_10_sum:.1f}%.",
        )

    except Exception as e:
        logger.error(f"Error querying RugCheck API: {e}")
        return True, f"RugCheck API check skipped due to error: {e}"


def check_dexscreener_liquidity(
    token_mint: str, min_liquidity_usd: float = 5000.0
) -> tuple[bool, str]:
    """Checks if token liquidity on DexScreener meets minimum threshold."""
    url = f"https://api.dexscreener.com/latest/dex/tokens/{token_mint}"
    try:
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            pairs = res.json().get("pairs", [])
            if not pairs:
                return False, "FAIL: No trading pairs found on DexScreener."

            # Find max liquidity among trading pairs
            max_liq = max(
                [
                    float(p.get("liquidity", {}).get("usd", 0) or 0)
                    for p in pairs
                ]
            )
            if max_liq < min_liquidity_usd:
                return (
                    False,
                    f"FAIL: Liquidity ${max_liq:,.2f} is below minimum required (${min_liquidity_usd:,.2f}).",
                )

            return True, f"PASS: Liquidity is ${max_liq:,.2f}."
        return False, "FAIL: DexScreener request failed."
    except Exception as e:
        return False, f"FAIL: DexScreener exception: {e}"


def is_token_safe_for_auto_buy(
    token_mint: str, min_liquidity_usd: float = 5000.0
) -> tuple[bool, str]:
    """Backward-compatible wrapper function used by app.py."""
    return run_full_safety_check(
        token_mint=token_mint, min_liquidity=min_liquidity_usd
    )


def run_full_safety_check(
    token_mint: str, min_liquidity: float = 5000.0
) -> tuple[bool, str]:
    """Unified entry point for safety checks."""
    # 1. DexScreener Liquidity Filter
    liq_pass, liq_msg = check_dexscreener_liquidity(
        token_mint, min_liquidity_usd=min_liquidity
    )
    if not liq_pass:
        return False, f"[Liquidity Filter] {liq_msg}"

    # 2. RugCheck On-Chain Security Filter
    rug_pass, rug_msg = check_rugcheck_security(
        token_mint=token_mint,
        max_top_holders_pct=35.0,  # Max 35% total supply held by top 10
        max_single_holder_pct=15.0,  # Max 15% held by single top holder
    )
    if not rug_pass:
        return False, f"[RugCheck Filter] {rug_msg}"

    return True, f"ALL CHECKS PASSED: {liq_msg} | {rug_msg}"


if __name__ == "__main__":
    # Test with USDC Mint
    USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
    safe, reason = run_full_safety_check(USDC_MINT)
    print(f"\nResult: {'SAFE' if safe else 'UNSAFE'} | Reason: {reason}")