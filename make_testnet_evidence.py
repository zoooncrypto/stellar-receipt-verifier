#!/usr/bin/env python3
"""Create real Stellar *testnet* payment transactions as on-chain evidence.

Funds a throwaway account from friendbot (free testnet XLM, no real
money), then sends a few memo-tagged payments. The secret key is written
only to .testnet-key (gitignored) and never printed.

Requires: pip install stellar-sdk
"""
import json
import urllib.error
import urllib.request

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

HORIZON = "https://horizon-testnet.stellar.org"
PAYMENTS = [
    ("12.5000000", "invoice-1001"),
    ("3.2500000", "invoice-1002"),
    ("0.1000000", "receipt-demo"),
]


def friendbot(public_key):
    url = f"https://friendbot.stellar.org?addr={public_key}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 400:  # already funded
            return {"already_funded": True}
        raise


def main():
    server = Server(HORIZON)
    try:
        with open(".testnet-key", encoding="utf-8") as f:
            payer = Keypair.from_secret(f.readline().strip())
            payee = Keypair.from_secret(f.readline().strip())
    except (FileNotFoundError, ValueError):
        payer = Keypair.random()
        payee = Keypair.random()
        with open(".testnet-key", "w", encoding="utf-8") as f:
            f.write(payer.secret + "\n" + payee.secret + "\n")
    print("payer:", payer.public_key)
    print("payee:", payee.public_key)
    friendbot(payer.public_key)
    friendbot(payee.public_key)
    hashes = []
    for amount, memo in PAYMENTS:
        account = server.load_account(payer.public_key)
        tx = (TransactionBuilder(account, Network.TESTNET_NETWORK_PASSPHRASE,
                                 base_fee=server.fetch_base_fee())
              .append_payment_op(payee.public_key, Asset.native(), amount)
              .add_text_memo(memo)
              .set_timeout(60)
              .build())
        tx.sign(payer)
        resp = server.submit_transaction(tx)
        print(amount, "XLM memo", memo, "tx", resp["hash"])
        hashes.append({"amount": amount, "memo": memo, "tx_hash": resp["hash"],
                       "to": payee.public_key, "from": payer.public_key})
    with open("examples/testnet-evidence.json", "w", encoding="utf-8") as f:
        json.dump({"network": "testnet", "payments": hashes}, f, indent=2)
    print("wrote examples/testnet-evidence.json")


if __name__ == "__main__":
    main()
