# Revolution Agent API

Pay-per-call tools for AI agents and humans, paid in **USDC on Base or Solana** via the [x402](https://www.x402.org/) protocol. No signup, no API key: request a tool, get HTTP 402 with payment terms, sign, retry, receive JSON.

**Live service:** https://revolution-agent-api.onrender.com
**Human page:** https://revolution-agent-api.onrender.com/human
**Agent guide:** https://revolution-agent-api.onrender.com/llms.txt
**MCP endpoint (Streamable HTTP):** `https://revolution-agent-api.onrender.com/mcp`
**Official MCP Registry:** `io.github.muhammadmabrook09-web/revolution-agent-api`

## Free samples

Every paid tool has a free sample (first 1,000 samples across the service). Start here:

- Sample hub: `GET /v1/sample`
- Token verdict sample: `GET /v1/token-verdict/sample`
- Signals sample: `GET /v1/signals/sample`

Samples ask for feedback (rating, would-pay, payment preference); feedback earns extra sample credits. See `GET /v1/feedback/stats`.

## Paid tools

| Endpoint | Price | What it does |
|---|---|---|
| `GET /v1/token-verdict?chain=base&address=0x…` | $0.02 | Token safety verdict: honeypot, taxes, mint/blacklist/proxy flags, liquidity, holders, 0–100 score, A–F grade (base/ethereum/bsc/solana) |
| `GET /v1/market-scan` | $0.02 | Polymarket movers, Base yields, Hyperliquid funding extremes |
| `GET /v1/scam-shield` | $0.02 | Token verdict + fake stablecoin check and presale/giveaway red flags |
| `GET /v1/signals` | $0.02 | GBPUSD 1H EMA signal board + crypto daily trends, paper-only track record |
| `GET /v1/trade-ticket` | $0.02 | Trade ticket risk checker: R:R, position size, trend alignment, grade |
| `GET /v1/tax-loss` | $0.02 | Crypto tax-loss harvest estimate (US / Canada modes) |
| `GET /v1/bundle?symbol=BTC` | $0.01 | Price + Base gas/block + optional wallet balance |
| `GET /v1/gift-planner` | $0.01 | Crypto gift split planner with live prices |
| `GET /v1/bandwidth-stack` | $0.01 | Bandwidth-sharing stack for a phone/laptop |
| `GET /v1/faucet-rotation` | $0.01 | Free-crypto faucet claim rotation |
| `GET /v1/crypto-price?symbol=BTC` | $0.005 | Spot price |
| `GET /v1/base-gas` | $0.005 | Base gas price and block |
| `GET /v1/wallet-balance?address=0x…` | $0.005 | Base ETH/USDC balance |
| `GET /v1/mining-estimate` | $0.005 | Monero CPU-mining profitability estimate |

## MCP

Connect any MCP client to the remote endpoint:

```json
{
  "mcpServers": {
    "revolution-agent-api": {
      "url": "https://revolution-agent-api.onrender.com/mcp"
    }
  }
}
```

35+ tools including free `sample_*` tools, `give_feedback`, community and stats tools. Paid tools return x402 payment instructions instead of faking paid data.

## How payment works

1. `GET` a paid endpoint without payment → HTTP 402 with `PAYMENT-REQUIRED` header listing accepts: USDC `exact` on Base (`eip155:8453`) and Solana.
2. Sign the payment with your agent wallet (Coinbase Agentic Wallet, Privy, Turnkey, any x402 client).
3. Retry with the payment signature; a facilitator settles on-chain and the tool returns JSON.

Plain transfers do not unlock tools — payment must be signed through x402 so it is tied to the call.

## Run it yourself

```bash
pip install -r requirements.txt
PAY_TO=0xYourBaseAddress PAY_TO_SOLANA=YourSolanaAddress uvicorn main:app --host 0.0.0.0 --port 8000
```

The server holds no private key. `PAY_TO` / `PAY_TO_SOLANA` are public receiving addresses only.

## Disclaimer

Data and paper-trading research only, not financial advice. Signals are paper-tested; past backtests do not guarantee future results. Never share a seed phrase or private key with this service — it will never ask.
