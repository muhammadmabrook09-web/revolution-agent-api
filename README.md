# Revolution Agent API

[![Settlement-verified on PayAPI Market](https://payapi.market/badge/revolution-agent-api-read-web-page-as-clean-text.svg)](https://payapi.market/api/revolution-agent-api-read-web-page-as-clean-text)

50 pay-per-call decision tools for AI agents (exact price per tool below, $0.001-$3.50 USDC; Blackjack Coach licences $19/$49/$250), paid via x402 on Base or Solana. No signup, no API key, **no free samples** - pay per call, get JSON verdict.

**Live:** https://revolution-agent-api.onrender.com
**Agent guide:** https://revolution-agent-api.onrender.com/llms.txt
**MCP:** `https://revolution-agent-api.onrender.com/mcp`
**Price menu:** https://revolution-agent-api.onrender.com/v1/sample
**Wishlist preorder:** https://revolution-agent-api.onrender.com/v1/wishlist - tell us what tool you wish existed, first 25 requesters get first access at launch price.
**Official MCP Registry:** `io.github.muhammadmabrook09-web/revolution-agent-api`

## Paid tools (exact prices; full menu at /v1/sample)

| Endpoint | Price USDC | Tool |
|---|---:|---|
| `GET /v1/token-verdict` | $0.01 | Token Safety Verdict |
| `GET /v1/token-exitability` | $0.014 | Token Exitability Verdict (can you actually sell at size?) |
| `GET /v1/pre-sign-check` | $0.014 | Pre-Sign Transaction / Approval Risk Check |
| `GET /v1/market-scan` | $0.014 | Market Scan Brief |
| `GET /v1/bundle` | $0.007 | Price + Gas + Wallet Bundle (best value) |
| `GET /v1/crypto-price` | $0.0035 | Live Crypto Price |
| `GET /v1/base-gas` | $0.0035 | Base Gas Price |
| `GET /v1/wallet-balance` | $0.0035 | Base Wallet Balance |
| `GET /v1/mining-estimate` | $0.0035 | Monero Mining Profitability Estimate |
| `GET /v1/bandwidth-stack` | $0.007 | Bandwidth-Sharing Income Stack |
| `GET /v1/faucet-rotation` | $0.007 | Daily Crypto Faucet Rotation |
| `GET /v1/scam-shield` | $0.014 | Holiday Scam Shield |
| `GET /v1/tax-loss` | $0.014 | Year-End Tax-Loss Harvest Estimate |
| `GET /v1/gift-planner` | $0.007 | Crypto Gift Planner |
| `GET /v1/signals` | $0.014 | Trading Signal Board (GBPUSD EMA + Crypto Trend) |
| `GET /v1/trade-ticket` | $0.014 | Trade Ticket Risk Checker (Revolution Trade Desk, paper) |
| `GET /v1/hyperliquid-scan` | $0.007 | Hyperliquid Dislocation Scanner |
| `GET /v1/polymarket-edge` | $0.007 | Polymarket Executable-Edge Check |
| `GET /v1/package-verdict` | $0.007 | Package Install Verdict (npm/PyPI) |
| `GET /v1/x402-preflight` | $0.0035 | x402 Buy-or-Skip Preflight |
| `GET /v1/sanctions-check` | $0.007 | OFAC Sanctions Check (name / wallet) |
| `GET /v1/utility` | $0.0025 | Utility Bundle (ping/time/ip/uuid/hash) |
| `GET /v1/text-verdict` | $0.0035 | Text Verdict (sentiment/keywords/readability) |
| `GET /v1/model-quote` | $0.001 | LLM Model Cost Quote (cheapest route) |
| `GET /v1/lp-verdict` | $0.014 | LP Pool Score + Carry Verdict |
| `GET /v1/web-read` | $0.0025 | Read Web Page as Clean Text |
| `GET /v1/weather` | $0.0025 | Weather Forecast for a City |
| `GET /v1/tx-receipt` | $0.0025 | Base Transaction Receipt Check |
| `GET /v1/bundle-all` | $0.0977 | 20 Agent Tools in One Call |

## How payment works
1. GET a paid endpoint -> HTTP 402 with PAYMENT-REQUIRED terms (USDC exact, Base + Solana).
2. Sign with agent wallet, retry with payment signature, facilitator settles, tool returns JSON.
Plain transfers do not unlock tools.

## MCP
```json
{"mcpServers":{"revolution-agent-api":{"url":"https://revolution-agent-api.onrender.com/mcp"}}}
```

Data/research only, not financial advice. Never share seed/private key - this service never asks.
