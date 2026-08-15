import base58
from solders.keypair import Keypair


def generate_bot_wallet():
    # Generate a new random Solana Keypair
    account = Keypair()

    pub_key = str(account.pubkey())
    # Format the full keypair as a base58 encoded string
    secret_key = str(account)

    print("=" * 60)
    print("NEW DEDICATED BOT WALLET GENERATED")
    print("=" * 60)
    print(f"Public Address (Send SOL here) : {pub_key}")
    print(f"Secret Key (Saved in .env)     : {secret_key}")
    print("=" * 60)

    # Save keys into your local .env file
    with open(".env", "a") as f:
        f.write(f"\nBOT_PUBLIC_KEY={pub_key}\n")
        f.write(f"BOT_PRIVATE_KEY={secret_key}\n")

    print("[✓] Saved BOT_PUBLIC_KEY and BOT_PRIVATE_KEY to .env file.")


if __name__ == "__main__":
    generate_bot_wallet()