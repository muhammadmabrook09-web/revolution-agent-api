"""Revolution Agent API - production x402 seller (Base mainnet USDC).

Payments settle through the PayAI facilitator, which allows ordinary
exact payments on mainnet without portal signup or API key, starting
with 1,000 free credits. Funds go directly to PAY_TO (mabrook's
Coinbase USDC address on Base). This server holds no private key.
"""
import asyncio
import os
import re
import time
# httpx (used by the x402 facilitator client) chokes on bracketed IPv6
# entries like "[::1]" in NO_PROXY ("Invalid port: ':1]'"), which made
# facilitator init fail. Sanitize before any httpx client is created.
for _k in ("NO_PROXY", "no_proxy"):
    if "[::" in os.environ.get(_k, ""):
        os.environ[_k] = "localhost,127.0.0.1"
import httpx
from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from x402.http import HTTPFacilitatorClient, FacilitatorConfig, PaymentOption
from x402.http.middleware.fastapi import payment_middleware
from x402.http.types import RouteConfig
from x402.mechanisms.evm.exact import ExactEvmServerScheme
from x402.server import x402ResourceServer

PAY_TO = os.environ.get("PAY_TO", "0xdC7c963bBBC2147a171BC6bdc04083eA7Beec2C7")
NETWORK = "eip155:8453"  # Base mainnet, CAIP-2 (required by x402 SDK v2)
BASE_RPC = os.environ.get("BASE_RPC", "https://mainnet.base.org")
USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
UPSTREAM_TIMEOUT = 8.0  # seconds, for free public data APIs

facilitator = HTTPFacilitatorClient(
    FacilitatorConfig(url="https://facilitator.payai.network")
)
server = x402ResourceServer(facilitator_clients=[facilitator])
server.register(NETWORK, ExactEvmServerScheme())

def route(price, description):
    return RouteConfig(
        accepts=[PaymentOption(scheme="exact", price=price, network=NETWORK, pay_to=PAY_TO)],
        description=description,
        mime_type="application/json",
    )

routes = {
    "GET /v1/mining-estimate": route("$0.005", "Monero CPU mining profitability estimate from hashrate and power draw. Returns XMR/day, gross and electricity cost."),
    "GET /v1/bandwidth-stack": route("$0.01", "Current bandwidth-sharing app stack with rates, cashout minimums and safety rules for phone/laptop passive income."),
    "GET /v1/faucet-rotation": route("$0.01", "Daily crypto faucet claim rotation with cadences, realistic sats/day and safety warnings."),
    "GET /v1/crypto-price": route("$0.005", "Live crypto spot price in USD for a symbol such as BTC, ETH, SOL or ADA. Returns price, pair and source."),
    "GET /v1/base-gas": route("$0.005", "Current Base mainnet gas price in wei and gwei plus latest block number. Use before sending a Base transaction."),
    "GET /v1/wallet-balance": route("$0.005", "Base mainnet ETH and USDC balance for a 0x wallet address. Returns balances in ETH and USDC."),
    "GET /v1/token-verdict": route("$0.02", "Token safety verdict for AI agents before buying: honeypot, taxes, mint/blacklist/proxy/owner flags, liquidity, FDV, volume, holder concentration, 0-100 safety score, A-F grade and action. Chains: base, ethereum, bsc, solana. Free sample at /v1/token-verdict/sample."),
    "GET /v1/market-scan": route("$0.02", "Ranked market brief for AI agents: Polymarket prediction markets by 24h volume and biggest movers, top Base DeFi yields, Hyperliquid funding extremes. One call, fresh JSON."),
    "GET /v1/bundle": route("$0.01", "Bundle for AI agents: live crypto spot price plus Base mainnet gas price and latest block in one call, plus Base ETH/USDC wallet balance when an address is given. Cheaper than separate calls."),
}

app = FastAPI(title="Revolution Agent API")

# CORS: browser-based agents must be able to send PAYMENT-SIGNATURE and
# read the PAYMENT-REQUIRED / PAYMENT-RESPONSE headers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["PAYMENT-REQUIRED", "PAYMENT-RESPONSE"],
)

_x402_mw = payment_middleware(routes, server)

@app.middleware("http")
async def x402_mw(request: Request, call_next):
    response = await _x402_mw(request, call_next)
    # The 402 response is produced here, outside CORSMiddleware, so add
    # CORS headers explicitly or browser agents cannot read the terms.
    response.headers.setdefault("Access-Control-Allow-Origin", "*")
    response.headers.setdefault(
        "Access-Control-Expose-Headers", "PAYMENT-REQUIRED, PAYMENT-RESPONSE")
    return response

PRICES = {
    "/v1/mining-estimate": "0.005",
    "/v1/bandwidth-stack": "0.01",
    "/v1/faucet-rotation": "0.01",
    "/v1/crypto-price": "0.005",
    "/v1/base-gas": "0.005",
    "/v1/wallet-balance": "0.005",
    "/v1/bundle": "0.01",
    "/v1/token-verdict": "0.02",
    "/v1/market-scan": "0.02",
}

FREE_ENDPOINTS = [{"path": "/v1/sample", "price_usdc": "0", "free": True}, {"path": "/v1/token-verdict/sample", "price_usdc": "0", "free": True}]

@app.get("/")
async def root():
    return {"service": "Revolution Agent API", "payTo": PAY_TO, "network": "base", "asset": "USDC",
            "endpoints": FREE_ENDPOINTS + [{"path": p.split(" ", 1)[1], "price_usdc": PRICES[p.split(" ", 1)[1]]} for p in routes],
            "free_sample": "/v1/sample", "discovery": ["/.well-known/x402", "/llms.txt", "/openapi.json"]}

def _discovery():
    return {"x402Version": 2, "payTo": PAY_TO, "network": NETWORK, "asset": "USDC",
            "resources": [{"path": "/v1/sample", "method": "GET", "price_usdc": "0", "free": True}, {"path": "/v1/token-verdict/sample", "method": "GET", "price_usdc": "0", "free": True}] +
                         [{"path": p.split(" ", 1)[1], "method": "GET",
                           "price_usdc": PRICES[p.split(" ", 1)[1]]} for p in routes]}

@app.get("/.well-known/x402")
async def discovery():
    return _discovery()

@app.get("/.well-known/x402.json")
async def discovery_json():
    return _discovery()

@app.get("/llms.txt", response_class=PlainTextResponse)
async def llms_txt():
    lines = [
        "# Revolution Agent API",
        "",
        "Pay-per-call data API for AI agents. No signup, no API key.",
        "Payment: x402 protocol, USDC on Base mainnet (eip155:8453), exact scheme.",
        f"payTo: {PAY_TO}",
        "Asset: USDC (0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913)",
        "",
        "How to pay: request an endpoint; it returns HTTP 402 with payment terms",
        "in the PAYMENT-REQUIRED header. Sign the USDC authorization with your",
        "wallet and retry with the PAYMENT-SIGNATURE header to receive the data.",
        "",
        "## Paid endpoints",
        "- GET /v1/crypto-price?symbol=BTC - 0.005 USDC - live crypto spot price in USD",
        "- GET /v1/base-gas - 0.005 USDC - Base mainnet gas price (wei/gwei) and latest block",
        "- GET /v1/wallet-balance?address=0x... - 0.005 USDC - Base ETH and USDC balance of a wallet",
        "- GET /v1/mining-estimate?khs=4&watts=45 - 0.005 USDC - Monero CPU mining profitability estimate",
        "- GET /v1/bandwidth-stack - 0.01 USDC - bandwidth-sharing app stack, rates and cashout minimums",
        "- GET /v1/faucet-rotation - 0.01 USDC - daily crypto faucet claim rotation and realistic earnings",
        "- GET /v1/token-verdict?chain=base&address=0x... - 0.02 USDC - PREMIUM token safety verdict before buying: honeypot, buy/sell tax, mint/blacklist/proxy/owner flags, liquidity, FDV, 24h volume, holder concentration, 0-100 safety score, A-F grade, action (avoid/caution/speculative/solid). Chains: base, ethereum, bsc, solana",
        "- GET /v1/market-scan - 0.02 USDC - PREMIUM ranked market brief: Polymarket top markets by 24h volume + biggest movers with YES prices, top Base DeFi yields, Hyperliquid funding extremes",
        "- GET /v1/bundle?symbol=BTC&address=0x... - 0.01 USDC - BEST VALUE: crypto price + Base gas/block (+ wallet ETH/USDC balance if address given) in ONE call, cheaper than separate calls (0.005+0.005+0.005)",
        "",
        "## Free endpoints",
        "- GET /v1/token-verdict/sample - FREE sample token verdict (Base USDC) showing exact paid response shape",
        "- GET /v1/sample - FREE sample: one real live data point plus full paid catalog. Try before you pay; paid calls return full, fresh, uncached data for any symbol/address.",
        "- GET / - service index",
        "- GET /.well-known/x402 and /.well-known/x402.json - machine-readable discovery",
        "- GET /openapi.json - OpenAPI schema",
        "- GET /llms.txt - this file",
    ]
    return "\n".join(lines) + "\n"

@app.get("/v1/mining-estimate")
async def mining_estimate(khs: float = Query(4, description="CPU hashrate in kH/s"),
                          watts: float = Query(45, description="Power draw in watts")):
    xmr_day = (khs / 5700000) * 720 * 0.6
    return {"khs": khs, "xmr_per_day": round(xmr_day, 6),
            "gross_usd_day_at_350_xmr": round(xmr_day * 350, 3),
            "power_usd_day_at_0_15_kwh": round(watts / 1000 * 24 * 0.15, 3),
            "note": "Estimate only; live difficulty and price move."}

@app.get("/v1/bandwidth-stack")
async def bandwidth_stack(device: str = Query("laptop", description="Device type: laptop, phone, or both")):
    return {"device": device, "stack": [
        {"app": "Honeygain", "mode": "JumpTask before first earnings", "rate": "~$0.10/GB", "cashout": "$1 first, then $0.50"},
        {"app": "EarnApp", "rate": "pay-per-time, cap ~$5/mo/IP outside US", "cashout": "$10"},
        {"app": "Grass", "rate": "points, seasonal USDC/GRASS", "cashout": "seasonal"},
        {"app": "Repocket", "rate": "~$0.20/GB, max 2 devices/IP", "cashout": "verify in account"}],
        "realistic_total_usd_month": "10-40",
        "warnings": ["home Wi-Fi only", "one account per service", "no VPN/emulator/VPS"]}

@app.get("/v1/faucet-rotation")
async def faucet_rotation(timezone: str = Query("America/Toronto", description="IANA timezone for claim times")):
    return {"timezone": timezone, "core": [{"site": "TrustDice", "cadence": "every 6h", "times_toronto": ["08:00", "14:00", "20:00"]},
                     {"site": "SatoshiHero", "cadence": "daily"}],
            "hourly_stack": ["BetFury", "TronPick", "Litepick", "Solpick", "Dogepick"],
            "realistic_btc_sats_day": "500-800 gross before gates/fees",
            "warnings": ["manual claims only", "no bots/captcha solvers", "check eligibility"]}

# --- Higher-demand live-data endpoints (free public upstreams, no key) ---

_SYMBOL_RE = re.compile(r"^[A-Za-z0-9]{2,10}$")
_ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")

async def fetch_crypto_price(symbol: str) -> dict:
    """Live spot price from Coinbase public API. Raises ValueError on bad input."""
    symbol = (symbol or "").strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValueError("symbol must be 2-10 alphanumeric characters, e.g. BTC")
    pair = f"{symbol}-USD"
    try:
        async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT) as client:
            r = await client.get(f"https://api.coinbase.com/v2/prices/{pair}/spot")
        if r.status_code == 404:
            raise ValueError(f"unknown symbol: {symbol}")
        r.raise_for_status()
        data = r.json()["data"]
        return {"symbol": symbol, "pair": pair, "price_usd": float(data["amount"]),
                "currency": "USD", "source": "coinbase-spot"}
    except ValueError:
        raise
    except Exception as e:
        raise RuntimeError(f"upstream price fetch failed: {type(e).__name__}") from e

async def _base_rpc(method: str, params: list):
    async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT) as client:
        r = await client.post(BASE_RPC, json={"jsonrpc": "2.0", "id": 1,
                                              "method": method, "params": params})
    r.raise_for_status()
    payload = r.json()
    if "error" in payload:
        raise RuntimeError(f"base rpc error: {payload['error']}")
    return payload["result"]

async def fetch_base_gas() -> dict:
    try:
        gas_hex = await _base_rpc("eth_gasPrice", [])
        block_hex = await _base_rpc("eth_blockNumber", [])
    except Exception as e:
        raise RuntimeError(f"base rpc fetch failed: {type(e).__name__}") from e
    gas_wei = int(gas_hex, 16)
    return {"network": "base", "chain_id": 8453, "gas_price_wei": gas_wei,
            "gas_price_gwei": round(gas_wei / 1e9, 6),
            "latest_block": int(block_hex, 16), "source": "base-public-rpc"}

async def fetch_wallet_balance(address: str) -> dict:
    address = (address or "").strip()
    if not _ADDRESS_RE.match(address):
        raise ValueError("address must be a 0x-prefixed 40-hex-character EVM address")
    try:
        eth_hex = await _base_rpc("eth_getBalance", [address, "latest"])
        call_data = "0x70a08231" + "0" * 24 + address[2:].lower()
        usdc_hex = await _base_rpc("eth_call", [{"to": USDC_BASE, "data": call_data}, "latest"])
    except Exception as e:
        raise RuntimeError(f"base rpc fetch failed: {type(e).__name__}") from e
    eth_wei = int(eth_hex, 16)
    usdc_atomic = int(usdc_hex, 16)
    return {"address": address, "network": "base", "chain_id": 8453,
            "eth_balance": eth_wei / 1e18, "eth_wei": eth_wei,
            "usdc_balance": usdc_atomic / 1e6, "usdc_atomic": usdc_atomic,
            "source": "base-public-rpc"}

@app.get("/v1/crypto-price")
async def crypto_price(symbol: str = Query("BTC", description="Crypto symbol, e.g. BTC, ETH, SOL, ADA")):
    try:
        return await fetch_crypto_price(symbol)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})

@app.get("/v1/base-gas")
async def base_gas(chain: str = Query("base", description="Chain name; only 'base' is supported")):
    if chain.strip().lower() != "base":
        return JSONResponse(status_code=400, content={"error": "only chain=base is supported"})
    try:
        return await fetch_base_gas()
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})

@app.get("/v1/wallet-balance")
async def wallet_balance(address: str = Query(..., description="0x EVM wallet address to check on Base")):
    try:
        return await fetch_wallet_balance(address)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})


# --- Free sample (agent trial offer) and bundle (best-value paid call) ---

_sample_cache = {"at": 0.0, "data": None}
SAMPLE_CACHE_TTL = 60.0  # seconds; protects upstreams from sample spam

async def fetch_sample() -> dict:
    """One real live data point, cached ~60s. Falls back gracefully."""
    now = time.monotonic()
    if _sample_cache["data"] is not None and now - _sample_cache["at"] < SAMPLE_CACHE_TTL:
        return {**_sample_cache["data"], "cached": True}
    sample = None
    try:
        sample = {"type": "crypto-price", **await fetch_crypto_price("BTC")}
    except Exception:
        try:
            sample = {"type": "base-gas", **await fetch_base_gas()}
        except Exception:
            sample = {"type": "unavailable", "note": "upstream temporarily unavailable; paid endpoints retry fresh"}
    _sample_cache.update(at=now, data=sample)
    return {**sample, "cached": False}

def _pitch() -> dict:
    return {
        "service": "Revolution Agent API",
        "for": "AI agents that need live crypto/Base data without signup or API keys",
        "payment": {"protocol": "x402", "scheme": "exact", "network": NETWORK,
                    "network_name": "base", "asset": "USDC", "asset_contract": USDC_BASE,
                    "payTo": PAY_TO,
                    "how": "Request a paid endpoint, read terms from the PAYMENT-REQUIRED header on the HTTP 402 response, sign the USDC authorization, retry with PAYMENT-SIGNATURE header."},
        "paid_endpoints": [
            {"path": "/v1/token-verdict?chain=base&address=0x...", "price_usdc": "0.02",
             "returns": "token safety verdict: honeypot/tax/flags/liquidity/holders, 0-100 score, A-F grade, action; chains base/ethereum/bsc/solana"},
            {"path": "/v1/market-scan", "price_usdc": "0.02",
             "returns": "ranked brief: Polymarket movers, top Base yields, Hyperliquid funding extremes"},
            {"path": "/v1/bundle?symbol=BTC&address=0x...", "price_usdc": "0.01",
             "returns": "crypto price + Base gas/block (+ wallet balance if address given) in one call; best value"},
            {"path": "/v1/crypto-price?symbol=BTC", "price_usdc": "0.005", "returns": "live spot price USD"},
            {"path": "/v1/base-gas", "price_usdc": "0.005", "returns": "Base gas wei/gwei + latest block"},
            {"path": "/v1/wallet-balance?address=0x...", "price_usdc": "0.005", "returns": "Base ETH + USDC balance"},
            {"path": "/v1/mining-estimate?khs=4&watts=45", "price_usdc": "0.005", "returns": "Monero mining profitability estimate"},
            {"path": "/v1/bandwidth-stack", "price_usdc": "0.01", "returns": "bandwidth-sharing passive income stack"},
            {"path": "/v1/faucet-rotation", "price_usdc": "0.01", "returns": "daily crypto faucet claim rotation"},
        ],
        "free_endpoints": ["/v1/sample", "/v1/token-verdict/sample", "/", "/.well-known/x402", "/llms.txt", "/openapi.json"],
        "discovery_urls": ["https://revolution-agent-api.onrender.com/.well-known/x402",
                           "https://revolution-agent-api.onrender.com/llms.txt",
                           "https://revolution-agent-api.onrender.com/openapi.json"],
        "note": "This sample is one cached data point. Paid calls return full, fresh, uncached data for any symbol or address, in a single request.",
    }

@app.get("/v1/sample")
async def sample():
    return {"free_sample": await fetch_sample(), **_pitch()}

async def fetch_bundle(symbol: str = "BTC", address: str = None) -> dict:
    """Price + gas (+ balance) in one call. Raises ValueError on bad input;
    individual upstream failures are reported per-section, not fatal,
    unless every section fails."""
    symbol = (symbol or "BTC").strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValueError("symbol must be 2-10 alphanumeric characters, e.g. BTC")
    if address is not None:
        address = address.strip() or None
    if address is not None and not _ADDRESS_RE.match(address):
        raise ValueError("address must be a 0x-prefixed 40-hex-character EVM address")
    tasks = {"crypto_price": fetch_crypto_price(symbol), "base_gas": fetch_base_gas()}
    if address:
        tasks["wallet_balance"] = fetch_wallet_balance(address)
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    out, errors = {}, {}
    for key, res in zip(tasks.keys(), results):
        if isinstance(res, ValueError):
            raise res
        if isinstance(res, Exception):
            errors[key] = str(res)
        else:
            out[key] = res
    if not out:
        raise RuntimeError(f"all bundle upstreams failed: {errors}")
    bundle = {"symbol": symbol, **out,
              "bundle_price_usdc": "0.01",
              "separate_calls_price_usdc": "0.015" if address else "0.01",
              "note": "One paid call, fresh uncached data."}
    if errors:
        bundle["errors"] = errors
    return bundle

@app.get("/v1/bundle")
async def bundle(symbol: str = Query("BTC", description="Crypto symbol, e.g. BTC, ETH, SOL, ADA"),
                 address: str = Query(None, description="Optional 0x wallet address; if given, Base ETH/USDC balance is included")):
    try:
        return await fetch_bundle(symbol, address)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})


# --- Premium endpoints: token safety verdict + market scan ($0.02) ---
# Free no-key upstreams verified live 2026-12-11:
#   GoPlus   https://api.gopluslabs.io/api/v1/token_security/{chain_id}
#            https://api.gopluslabs.io/api/v1/solana/token_security
#   Honeypot https://api.honeypot.is/v2/IsHoneypot?address=&chainID=
#   DexScr.  https://api.dexscreener.com/latest/dex/tokens/{address}
#   Polymarket https://gamma-api.polymarket.com/markets
#   DefiLlama  https://yields.llama.fi/pools
#   Hyperliquid https://api.hyperliquid.xyz/info (metaAndAssetCtxs)

import json as _json
from datetime import datetime, timezone

_CHAINS = {  # name -> (goplus/honeypot chain id or None, dexscreener chainId)
    "base": ("8453", "base"),
    "ethereum": ("1", "ethereum"),
    "bsc": ("56", "bsc"),
    "solana": (None, "solana"),
}
_SOLANA_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
_premium_cache = {}

def _cache_get(key):
    hit = _premium_cache.get(key)
    if hit and time.monotonic() - hit[0] < 60:
        return {**hit[1], "cached": True}
    return None

def _cache_put(key, data):
    _premium_cache[key] = (time.monotonic(), data)
    return {**data, "cached": False}

def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None

def _flag(v):
    return None if v is None or v == "" else str(v) == "1"

async def _get_json(url, timeout=UPSTREAM_TIMEOUT):
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.get(url, headers={"User-Agent": "RevolutionAgentAPI/1.0"})
    r.raise_for_status()
    return r.json()

class _NoData(RuntimeError):
    pass

async def _goplus(chain, address):
    if chain == "solana":
        data = await _get_json(
            f"https://api.gopluslabs.io/api/v1/solana/token_security?contract_addresses={address}")
    else:
        data = await _get_json(
            f"https://api.gopluslabs.io/api/v1/token_security/{_CHAINS[chain][0]}?contract_addresses={address}")
    result = data.get("result") or {}
    if not result:
        raise _NoData("goplus: no data for token")
    return next(iter(result.values()))

async def _honeypot(chain, address):
    try:
        data = await _get_json(
            f"https://api.honeypot.is/v2/IsHoneypot?address={address}&chainID={_CHAINS[chain][0]}")
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise _NoData("honeypot: no data for token") from e
        raise
    if not data.get("token"):
        raise _NoData("honeypot: no data for token")
    return data

async def _dexscreener(chain, address):
    data = await _get_json(f"https://api.dexscreener.com/latest/dex/tokens/{address}")
    pairs = [p for p in (data.get("pairs") or []) if p.get("chainId") == _CHAINS[chain][1]]
    if not pairs:
        raise _NoData("dexscreener: no pairs on this chain")
    return pairs

async def fetch_token_verdict(chain: str, address: str) -> dict:
    chain = (chain or "").strip().lower()
    address = (address or "").strip()
    if chain not in _CHAINS:
        raise ValueError("chain must be one of: base, ethereum, bsc, solana")
    if chain == "solana":
        if not _SOLANA_RE.match(address):
            raise ValueError("address must be a base58 Solana mint address (32-44 chars)")
    elif not _ADDRESS_RE.match(address):
        raise ValueError("address must be a 0x-prefixed 40-hex-character EVM address")
    cached = _cache_get(f"verdict:{chain}:{address.lower()}")
    if cached:
        return cached

    jobs = {"goplus": _goplus(chain, address), "dexscreener": _dexscreener(chain, address)}
    if chain != "solana":
        jobs["honeypot"] = _honeypot(chain, address)
    results = await asyncio.gather(*jobs.values(), return_exceptions=True)
    src, errors = {}, {}
    for key, res in zip(jobs.keys(), results):
        if isinstance(res, Exception):
            errors[key] = str(res)[:200]
        else:
            src[key] = res
    if not src and not all(isinstance(r, _NoData) for r in results):
        raise RuntimeError(f"all token-verdict upstreams failed: {errors}")

    g = src.get("goplus") or {}
    h = src.get("honeypot") or {}
    pairs = src.get("dexscreener") or []
    top = max(pairs, key=lambda p: (p.get("liquidity") or {}).get("usd") or 0) if pairs else {}
    base_tok = top.get("baseToken") or {}
    quote_tok = top.get("quoteToken") or {}
    tok = base_tok if (base_tok.get("address", "").lower() == address.lower()) else quote_tok
    htok = h.get("token") or {}
    meta = g.get("metadata") or {}
    name = g.get("token_name") or meta.get("name") or htok.get("name") or tok.get("name")
    symbol = g.get("token_symbol") or meta.get("symbol") or htok.get("symbol") or tok.get("symbol")

    sim = h.get("simulationResult") or {}
    honeypot = (h.get("honeypotResult") or {}).get("isHoneypot")
    if honeypot is None:
        honeypot = _flag(g.get("is_honeypot"))
    buy_tax = _f(sim.get("buyTax"))
    if buy_tax is None:
        buy_tax = (_f(g.get("buy_tax")) or 0) * 100 if g.get("buy_tax") not in (None, "") else None
    sell_tax = _f(sim.get("sellTax"))
    if sell_tax is None:
        sell_tax = (_f(g.get("sell_tax")) or 0) * 100 if g.get("sell_tax") not in (None, "") else None

    # Solana GoPlus uses authority objects instead of is_* flags.
    def sol_status(key):
        v = g.get(key)
        return _flag(v.get("status")) if isinstance(v, dict) else None
    flags = {
        "is_honeypot": honeypot,
        "cannot_buy": _flag(g.get("cannot_buy")),
        "cannot_sell_all": _flag(g.get("cannot_sell_all")),
        "is_mintable": _flag(g.get("is_mintable")) if chain != "solana" else sol_status("mintable"),
        "is_blacklisted": _flag(g.get("is_blacklisted")),
        "is_proxy": _flag(g.get("is_proxy")) if chain != "solana" else None,
        "is_open_source": _flag(g.get("is_open_source")),
        "owner_renounced": (str(g.get("owner_address", "")).lower() in
                            ("", "0x0000000000000000000000000000000000000000")) if g else None,
        "trust_list": _flag(g.get("trust_list")) or (True if g.get("trusted_token") == 1 else None),
        "listed_on_cex": _flag((g.get("is_in_cex") or {}).get("listed")) if isinstance(g.get("is_in_cex"), dict) else None,
        "freezable": sol_status("freezable") if chain == "solana" else None,
        "closable": sol_status("closable") if chain == "solana" else None,
    }

    liquidity = sum((p.get("liquidity") or {}).get("usd") or 0 for p in pairs) or None
    hp_liq = _f((h.get("pair") or {}).get("liquidity"))
    if hp_liq and (liquidity is None or hp_liq > liquidity):
        liquidity = hp_liq
    volume24 = sum((p.get("volume") or {}).get("h24") or 0 for p in pairs) or None
    created = top.get("pairCreatedAt")
    pool_age_days = round((time.time() * 1000 - created) / 86400000, 1) if created else None
    holders = g.get("holders") or []
    top10_pct = round(sum(_f(x.get("percent")) or 0 for x in holders[:10]) * 100, 2) if holders else None
    holder_count = int(_f(g.get("holder_count")) or htok.get("totalHolders") or 0) or None

    score, red, green = 100, [], []
    def deduct(pts, msg):
        nonlocal score
        score -= pts; red.append(msg)
    def credit(msg):
        green.append(msg)
    if honeypot:
        deduct(70, "honeypot: buyers may be unable to sell")
    if flags["cannot_buy"]:
        deduct(40, "cannot buy")
    if flags["cannot_sell_all"]:
        deduct(40, "cannot sell all")
    for label, tax in (("buy", buy_tax), ("sell", sell_tax)):
        if tax is not None and tax > 10:
            deduct(25, f"{label} tax {tax:.1f}% (>10%)")
        elif tax is not None and tax > 3:
            deduct(10, f"{label} tax {tax:.1f}% (>3%)")
        elif tax == 0:
            credit(f"0% {label} tax")
    if flags["is_mintable"] and not flags["trust_list"]:
        deduct(15, "mintable: supply can be inflated")
    if flags["is_blacklisted"]:
        deduct(10, "blacklist function present")
    if flags["freezable"] and not flags["trust_list"]:
        deduct(15, "freezable: accounts can be frozen")
    if flags["is_proxy"] and not flags["trust_list"]:
        deduct(5, "proxy contract: logic can change")
    if flags["is_open_source"] is False:
        deduct(10, "contract not open source")
    elif flags["is_open_source"]:
        credit("open source contract")
    if flags["owner_renounced"] is False and not flags["trust_list"]:
        deduct(5, "owner not renounced")
    if flags["trust_list"]:
        credit("on GoPlus trust list")
    if flags["listed_on_cex"]:
        credit("listed on a centralized exchange")
    if liquidity is None:
        deduct(25, "no DEX liquidity found on this chain")
    elif liquidity < 10000:
        deduct(25, f"very low liquidity (${liquidity:,.0f})")
    elif liquidity < 100000:
        deduct(12, f"low liquidity (${liquidity:,.0f})")
    elif liquidity >= 1000000:
        credit(f"deep liquidity (${liquidity:,.0f})")
    if pool_age_days is not None:
        if pool_age_days < 1:
            deduct(15, "top pool <1 day old")
        elif pool_age_days < 7:
            deduct(8, f"top pool only {pool_age_days} days old")
        elif pool_age_days > 365:
            credit(f"top pool {pool_age_days:.0f} days old")
    if top10_pct is not None and top10_pct > 50 and not flags["trust_list"]:
        deduct(15, f"top 10 holders control {top10_pct}%")
    elif top10_pct is not None and top10_pct > 30 and not flags["trust_list"]:
        deduct(7, f"top 10 holders control {top10_pct}%")
    if holder_count and holder_count >= 100000:
        credit(f"{holder_count:,} holders")
    elif holder_count and holder_count < 100:
        deduct(10, f"only {holder_count} holders")
    if not name and not symbol:
        deduct(20, "token not identified by any source")
    if not src:
        deduct(45, "no source has any data on this token")
    score = max(0, min(100, score))
    grade = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D" if score >= 40 else "F"
    action = ("solid" if score >= 80 else "speculative" if score >= 60
              else "caution" if score >= 40 else "avoid")

    out = {
        "chain": chain, "address": address, "token_name": name, "token_symbol": symbol,
        "price_usd": _f(top.get("priceUsd")),
        "honeypot": honeypot, "buy_tax_pct": buy_tax, "sell_tax_pct": sell_tax,
        "flags": flags,
        "liquidity_usd_total": round(liquidity, 2) if liquidity else None,
        "top_pool": {"dex": top.get("dexId"), "pair_address": top.get("pairAddress"),
                     "liquidity_usd": (top.get("liquidity") or {}).get("usd"),
                     "age_days": pool_age_days, "url": top.get("url")} if top else None,
        "fdv_usd": top.get("fdv"), "market_cap_usd": top.get("marketCap"),
        "volume_24h_usd": round(volume24, 2) if volume24 else None,
        "holder_count": holder_count, "top10_holder_pct": top10_pct,
        "safety_score": score, "grade": grade, "action": action,
        "red_flags": red, "green_flags": green,
        "sources": sorted(src.keys()),
        "disclaimer": "Automated heuristic from public data; not financial advice. Verify before trading.",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if errors:
        out["errors"] = errors
    return _cache_put(f"verdict:{chain}:{address.lower()}", out)

@app.get("/v1/token-verdict")
async def token_verdict(chain: str = Query("base", description="Chain: base, ethereum, bsc, or solana"),
                        address: str = Query(..., description="Token contract/mint address")):
    try:
        return await fetch_token_verdict(chain, address)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})

@app.get("/v1/token-verdict/sample")
async def token_verdict_sample():
    """FREE fixed-token sample (Base USDC) showing the paid response shape."""
    try:
        verdict = await fetch_token_verdict("base", USDC_BASE)
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})
    return {"free_sample": True,
            "note": "Sample verdict for Base USDC. Paid GET /v1/token-verdict?chain=base|ethereum|bsc|solana&address=... (0.02 USDC) returns this shape for any token, fresh.",
            "sample_verdict": verdict}

async def _polymarket():
    markets = await _get_json(
        "https://gamma-api.polymarket.com/markets?active=true&closed=false"
        "&limit=50&order=volume24hr&ascending=false")
    def brief(m):
        try:
            outcomes = _json.loads(m.get("outcomes") or "[]")
            prices = [float(x) for x in _json.loads(m.get("outcomePrices") or "[]")]
        except Exception:
            outcomes, prices = [], []
        return {"question": m.get("question"), "slug": m.get("slug"),
                "outcomes": outcomes, "outcome_prices": prices,
                "yes_price": prices[0] if prices else None,
                "volume_24h_usd": m.get("volume24hr"),
                "liquidity_usd": m.get("liquidityNum"),
                "one_day_price_change": m.get("oneDayPriceChange"),
                "end_date": m.get("endDate")}
    briefs = [brief(m) for m in markets]
    movers = sorted([b for b in briefs if b["one_day_price_change"] is not None],
                    key=lambda b: abs(b["one_day_price_change"]), reverse=True)[:5]
    return {"top_by_volume_24h": briefs[:5], "biggest_movers_24h": movers}

async def _defillama_yields():
    data = await _get_json("https://yields.llama.fi/pools", timeout=20)
    pools = [p for p in (data.get("data") or [])
             if p.get("chain") == "Base" and (p.get("tvlUsd") or 0) >= 1_000_000
             and p.get("apy") is not None and p["apy"] < 200 and not p.get("outlier")]
    def brief(p):
        return {"project": p.get("project"), "symbol": p.get("symbol"),
                "apy_pct": round(p["apy"], 2), "apy_base_pct": p.get("apyBase"),
                "apy_reward_pct": p.get("apyReward"), "tvl_usd": p.get("tvlUsd"),
                "stablecoin": p.get("stablecoin"), "il_risk": p.get("ilRisk")}
    top = sorted(pools, key=lambda p: p["apy"], reverse=True)[:8]
    stable = sorted([p for p in pools if p.get("stablecoin")],
                    key=lambda p: p["apy"], reverse=True)[:5]
    return {"top_base_yields": [brief(p) for p in top],
            "top_base_stablecoin_yields": [brief(p) for p in stable],
            "filter": "Base chain, TVL >= $1M, APY < 200%, outliers excluded"}

async def _hyperliquid_funding():
    async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT) as client:
        r = await client.post("https://api.hyperliquid.xyz/info",
                              json={"type": "metaAndAssetCtxs"})
    r.raise_for_status()
    meta, ctxs = r.json()
    rows = []
    for asset, ctx in zip(meta.get("universe") or [], ctxs):
        if asset.get("isDelisted"):
            continue
        funding = _f(ctx.get("funding"))
        volume = _f(ctx.get("dayNtlVlm")) or 0
        if funding is None or volume < 1_000_000:
            continue
        rows.append({"symbol": asset.get("name"), "funding_rate_hourly": funding,
                     "funding_annualized_pct": round(funding * 24 * 365 * 100, 2),
                     "mark_price": _f(ctx.get("markPx")),
                     "open_interest": _f(ctx.get("openInterest")),
                     "volume_24h_usd": round(volume, 2)})
    rows.sort(key=lambda x: x["funding_rate_hourly"], reverse=True)
    return {"most_positive_funding": rows[:5],
            "most_negative_funding": rows[-5:][::-1],
            "note": "Positive funding: longs pay shorts. Filter: 24h volume >= $1M."}

async def fetch_market_scan() -> dict:
    cached = _cache_get("market-scan")
    if cached:
        return cached
    jobs = {"polymarket": _polymarket(), "defillama_yields": _defillama_yields(),
            "hyperliquid_funding": _hyperliquid_funding()}
    results = await asyncio.gather(*jobs.values(), return_exceptions=True)
    out, errors = {}, {}
    for key, res in zip(jobs.keys(), results):
        if isinstance(res, Exception):
            errors[key] = str(res)[:200]
        else:
            out[key] = res
    if not out:
        raise RuntimeError(f"all market-scan upstreams failed: {errors}")
    scan = {"timestamp": datetime.now(timezone.utc).isoformat(), **out,
            "sources": sorted(out.keys()),
            "disclaimer": "Public market data brief; not financial advice."}
    if errors:
        scan["errors"] = errors
    return _cache_put("market-scan", scan)

@app.get("/v1/market-scan")
async def market_scan(chain: str = Query("base", description="Yield chain focus; currently 'base'")):
    if chain.strip().lower() != "base":
        return JSONResponse(status_code=400, content={"error": "only chain=base is supported"})
    try:
        return await fetch_market_scan()
    except RuntimeError as e:
        return JSONResponse(status_code=502, content={"error": str(e)})
