"""Revolution Agent API - production x402 seller (Base mainnet USDC).

Payments settle through the PayAI facilitator, which allows ordinary
exact payments on mainnet without portal signup or API key, starting
with 1,000 free credits. Funds go directly to PAY_TO (mabrook's
Coinbase USDC address on Base). This server holds no private key.
"""
import os
import re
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
}

@app.get("/")
async def root():
    return {"service": "Revolution Agent API", "payTo": PAY_TO, "network": "base", "asset": "USDC",
            "endpoints": [{"path": p.split(" ", 1)[1], "price_usdc": PRICES[p.split(" ", 1)[1]]} for p in routes]}

def _discovery():
    return {"x402Version": 2, "payTo": PAY_TO, "network": NETWORK, "asset": "USDC",
            "resources": [{"path": p.split(" ", 1)[1], "method": "GET",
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
        "",
        "## Free endpoints",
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
