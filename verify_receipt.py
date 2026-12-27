#!/usr/bin/env python3
"""Stellar Payment Receipt Verifier.

Verify a Stellar transaction (testnet by default) through the public
Horizon API and emit a shareable receipt as JSON and/or a standalone
HTML page. Pure standard library: no install step.

Usage:
    python3 verify_receipt.py <tx_hash>
    python3 verify_receipt.py <tx_hash> --expect-to G... --expect-amount 12.5
    python3 verify_receipt.py <tx_hash> --html receipt.html --json receipt.json
    python3 verify_receipt.py <tx_hash> --network public

Exit codes: 0 = verified, 1 = verification failed, 2 = lookup/usage error.
"""
import argparse
import html
import json
import sys
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation

HORIZON = {
    "testnet": "https://horizon-testnet.stellar.org",
    "public": "https://horizon.stellar.org",
}
EXPLORER = {
    "testnet": "https://stellar.expert/explorer/testnet/tx/",
    "public": "https://stellar.expert/explorer/public/tx/",
}


def fetch_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                "User-Agent": "stellar-receipt-verifier/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def asset_label(op):
    if op.get("asset_type") == "native":
        return "XLM"
    return f"{op.get('asset_code', '?')}:{op.get('asset_issuer', '?')}"


def build_receipt(tx, operations, network):
    payments = []
    for op in operations:
        if op.get("type") in ("payment", "path_payment_strict_receive",
                              "path_payment_strict_send", "create_account"):
            payments.append({
                "type": op["type"],
                "from": op.get("from") or op.get("funder") or op.get("source_account"),
                "to": op.get("to") or op.get("account"),
                "amount": op.get("amount") or op.get("starting_balance"),
                "asset": asset_label(op) if op["type"] != "create_account" else "XLM",
            })
    return {
        "network": network,
        "tx_hash": tx["hash"],
        "successful": bool(tx.get("successful")),
        "ledger": tx.get("ledger"),
        "created_at": tx.get("created_at"),
        "source_account": tx.get("source_account"),
        "fee_charged_stroops": tx.get("fee_charged"),
        "memo_type": tx.get("memo_type"),
        "memo": tx.get("memo"),
        "operation_count": tx.get("operation_count"),
        "payments": payments,
        "explorer_url": EXPLORER[network] + tx["hash"],
        "horizon_url": f"{HORIZON[network]}/transactions/{tx['hash']}",
    }


def check_expectations(receipt, expect_to=None, expect_amount=None, expect_memo=None):
    """Return list of failed checks (empty = all passed)."""
    failures = []
    if not receipt["successful"]:
        failures.append("transaction did not succeed on-chain")
    if expect_to:
        if not any(p["to"] == expect_to for p in receipt["payments"]):
            failures.append(f"no payment to expected recipient {expect_to}")
    if expect_amount is not None:
        try:
            want = Decimal(str(expect_amount))
        except InvalidOperation:
            return [f"invalid expected amount: {expect_amount}"]
        pool = receipt["payments"]
        if expect_to:
            pool = [p for p in pool if p["to"] == expect_to]
        if not any(p["amount"] is not None and Decimal(p["amount"]) == want for p in pool):
            failures.append(f"no payment of expected amount {want}")
    if expect_memo is not None and receipt.get("memo") != expect_memo:
        failures.append(f"memo mismatch: got {receipt.get('memo')!r}, want {expect_memo!r}")
    return failures


def verify(tx_hash, network="testnet", **expect):
    base = HORIZON[network]
    tx = fetch_json(f"{base}/transactions/{tx_hash}")
    ops = fetch_json(f"{base}/transactions/{tx_hash}/operations?limit=200")
    receipt = build_receipt(tx, ops.get("_embedded", {}).get("records", []), network)
    failures = check_expectations(receipt, **expect)
    receipt["verified"] = not failures
    receipt["failures"] = failures
    return receipt


def render_html(receipt):
    rows = "".join(
        "<tr><td>{}</td><td class='mono'>{}</td><td class='mono'>{}</td>"
        "<td>{} {}</td></tr>".format(
            html.escape(p["type"]), html.escape(p["from"] or ""),
            html.escape(p["to"] or ""), html.escape(p["amount"] or ""),
            html.escape(p["asset"]))
        for p in receipt["payments"]) or "<tr><td colspan='4'>No payment operations</td></tr>"
    status = "VERIFIED" if receipt["verified"] else "NOT VERIFIED"
    color = "#0a7d33" if receipt["verified"] else "#b00020"
    fails = "".join(f"<li>{html.escape(f)}</li>" for f in receipt["failures"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Stellar Payment Receipt</title>
<style>body{{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem}}
.mono{{font-family:ui-monospace,monospace;font-size:.8em;word-break:break-all}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.4rem;text-align:left}}
.status{{color:{color};font-weight:700;font-size:1.3rem}}</style></head><body>
<h1>Stellar Payment Receipt</h1>
<p class="status">{status}</p>
{f'<ul>{fails}</ul>' if fails else ''}
<p>Network: {html.escape(receipt['network'])}<br>
Transaction: <span class="mono">{html.escape(receipt['tx_hash'])}</span><br>
Ledger: {receipt['ledger']} &middot; Time (UTC): {html.escape(str(receipt['created_at']))}<br>
Memo: {html.escape(str(receipt['memo']))}<br>
<a href="{html.escape(receipt['explorer_url'])}">View on stellar.expert</a> &middot;
<a href="{html.escape(receipt['horizon_url'])}">Raw Horizon record</a></p>
<table><tr><th>Type</th><th>From</th><th>To</th><th>Amount</th></tr>{rows}</table>
<p><small>Generated by Stellar Payment Receipt Verifier (Muse Seller Lab).
Data read live from the public Horizon API; this page is a snapshot.</small></p>
</body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tx_hash")
    ap.add_argument("--network", choices=sorted(HORIZON), default="testnet")
    ap.add_argument("--expect-to")
    ap.add_argument("--expect-amount")
    ap.add_argument("--expect-memo")
    ap.add_argument("--json", dest="json_path")
    ap.add_argument("--html", dest="html_path")
    args = ap.parse_args(argv)
    try:
        receipt = verify(args.tx_hash, args.network, expect_to=args.expect_to,
                         expect_amount=args.expect_amount, expect_memo=args.expect_memo)
    except urllib.error.HTTPError as e:
        print(f"error: Horizon returned HTTP {e.code} for tx {args.tx_hash}", file=sys.stderr)
        return 2
    except (urllib.error.URLError, TimeoutError) as e:
        print(f"error: could not reach Horizon: {e}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, indent=2))
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2)
    if args.html_path:
        with open(args.html_path, "w", encoding="utf-8") as f:
            f.write(render_html(receipt))
    return 0 if receipt["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
