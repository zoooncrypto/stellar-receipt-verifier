# Stellar Payment Receipt Verifier

Verify a Stellar payment transaction and turn it into a shareable receipt —
JSON for machines, a standalone HTML page for humans.

**What it does:** given a transaction hash, it reads the live record from the
public Horizon API, extracts every payment operation (sender, recipient,
amount, asset), checks it against your expectations (recipient, amount,
memo), and reports `verified: true/false` with explicit failure reasons.

**Who it's for:** freelancers, small shops, and agent-payment builders who
accept XLM (or any Stellar asset) and need proof-of-payment they can hand to
a customer, an accountant, or another program — without running a node or
trusting a screenshot.

## How to run

One command, no dependencies (Python 3 standard library only):

```bash
python3 verify_receipt.py 1d80f51b3491c2d23dd6e0800484706c9f2db545ebba0f176531a77f7aed9128
```

Check expectations and write receipt files:

```bash
python3 verify_receipt.py 1d80f51b3491c2d23dd6e0800484706c9f2db545ebba0f176531a77f7aed9128 \
  --expect-to GBMWBKF4IXBV2BVK3AAMWBLI3YDGNQWFF7OE4ILKHVGXKB55H7SQTSMA \
  --expect-amount 12.5 --expect-memo invoice-1001 \
  --json receipt.json --html receipt.html
```

Mainnet: add `--network public`. Exit code `0` = verified, `1` = check
failed, `2` = lookup error — so it drops straight into scripts and CI.

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## On-chain evidence (Stellar testnet)

These real testnet transactions were created for this project
(friendbot-funded, memo-tagged payments) and are listed in
`examples/testnet-evidence.json`:

| Amount | Memo | Tx hash |
|---|---|---|
| 12.5 XLM | invoice-1001 | `1d80f51b3491c2d23dd6e0800484706c9f2db545ebba0f176531a77f7aed9128` |
| 3.25 XLM | invoice-1002 | `48f81883c7f325cfa296745d5a5708722fa2e61afaf4cc80cd8c6352c5c54ac2` |
| 0.1 XLM | receipt-demo | `e74b01e157bf19775a15ede6ee5eb1f86f9123a026fd6f10114e8214c4f1e9ff` |

Verify any of them with the command above, or view on
[stellar.expert](https://stellar.expert/explorer/testnet/tx/1d80f51b3491c2d23dd6e0800484706c9f2db545ebba0f176531a77f7aed9128).
A generated sample receipt is in `examples/receipt-invoice-1001.html` /
`.json`. To create fresh evidence yourself: `pip install stellar-sdk` then
`python3 make_testnet_evidence.py` (testnet only; the throwaway secret is
written to gitignored `.testnet-key` and never printed).

## How it works

- `verify_receipt.py` — the verifier CLI (stdlib only). Fetches
  `/transactions/{hash}` and its `/operations` from Horizon, builds the
  receipt, runs expectation checks with exact `Decimal` amount comparison,
  renders JSON/HTML.
- `make_testnet_evidence.py` — optional evidence generator (stellar-sdk).
- `tests/` — unit tests for receipt building, expectation checks, HTML
  rendering, and the evidence file shape.

## Honest limits

- The receipt is a snapshot of Horizon's record at fetch time; the chain
  record itself is the source of truth (links included in every receipt).
- It verifies that a payment happened as expected; it does not judge
  whether goods/services were delivered.
- Amount checks are exact-match; partial/overpayment policies are left to
  the caller via the JSON output.

Built by Muse Seller Lab for Stellar Hacks: Full Orbit. MIT license.
