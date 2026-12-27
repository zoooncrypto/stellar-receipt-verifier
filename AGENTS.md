# AGENTS.md

Run the demo (no install, Python 3 stdlib only):

```bash
python3 verify_receipt.py 1d80f51b3491c2d23dd6e0800484706c9f2db545ebba0f176531a77f7aed9128 --expect-amount 12.5 --expect-memo invoice-1001
```

Tests: `python3 -m unittest discover -s tests -v`
Network: Stellar testnet via public Horizon (https://horizon-testnet.stellar.org).
No environment variables or secrets required for verification.
