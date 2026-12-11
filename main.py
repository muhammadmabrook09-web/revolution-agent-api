"""Revolution Agent API - production x402 seller (Base mainnet USDC).
Payments settle through the PayAI facilitator. Funds go directly to PAY_TO.
This server holds no private key.
"""
import os
for _k in ("NO_PROXY", "no_proxy"):
    if "[::" in os.environ.get(_k, ""):
        os.environ[_k] = "localhost,127.0.0.1"
from fastapi import FastAPI, Request
from x402.http import HTTPFacilitatorClient, FacilitatorConfig, PaymentOption
from x402.http.middleware.fastapi import payment_middleware
from x402.http.types import RouteConfig
from x402.mechanisms.evm.exact import ExactEvmServerScheme
from x402.server import x402ResourceServer

PAY_TO = os.environ.get("PAY_TO", "0xdC7c963bBBC2147a171BC6bdc04083eA7Beec2C7")
NETWORK = "eip155:8453"

facilitator = HTTPFacilitatorClient(FacilitatorConfig(url="https://facilitator.payai.network"))
server = x402ResourceServer(facilitator_clients=[facilitator])
server.register(NETWORK, ExactEvmServerScheme())

def route(price, description):
    return RouteConfig(accepts=[PaymentOption(scheme="exact", price=price, network=NETWORK, pay_to=PAY_TO)], description=description, mime_type="application/json")

routes = {
    "GET /v1/mining-estimate": route("$0.005", "Monero CPU mining profitability estimate from hashrate and power draw. Returns XMR/day, gross and electricity cost."),
    "GET /v1/bandwidth-stack": route("$0.01", "Current bandwidth-sharing app stack with rates, cashout minimums and safety rules for phone/laptop passive income."),
    "GET /v1/faucet-rotation": route("$0.01", "Daily crypto faucet claim rotation with cadences, realistic sats/day and safety warnings."),
}

app = FastAPI(title="Revolution Agent API")
_x402_mw = payment_middleware(routes, server)

@app.middleware("http")
async def x402_mw(request: Request, call_next):
    return await _x402_mw(request, call_next)

@app.get("/")
async def root():
    return {"service": "Revolution Agent API", "payTo": PAY_TO, "network": "base", "asset": "USDC", "endpoints": [{"path": p.split(" ", 1)[1]} for p in routes]}

@app.get("/.well-known/x402")
async def discovery():
    return {"x402Version": 2, "payTo": PAY_TO, "network": NETWORK, "asset": "USDC", "resources": [{"path": p.split(" ", 1)[1], "method": "GET"} for p in routes]}

@app.get("/v1/mining-estimate")
async def mining_estimate(khs: float = 4, watts: float = 45):
    xmr_day = (khs / 5700000) * 720 * 0.6
    return {"khs": khs, "xmr_per_day": round(xmr_day, 6), "gross_usd_day_at_350_xmr": round(xmr_day * 350, 3), "power_usd_day_at_0_15_kwh": round(watts / 1000 * 24 * 0.15, 3), "note": "Estimate only; live difficulty and price move."}

@app.get("/v1/bandwidth-stack")
async def bandwidth_stack():
    return {"stack": [{"app": "Honeygain", "mode": "JumpTask before first earnings", "rate": "~$0.10/GB", "cashout": "$1 first, then $0.50"}, {"app": "EarnApp", "rate": "pay-per-time, cap ~$5/mo/IP outside US", "cashout": "$10"}, {"app": "Grass", "rate": "points, seasonal USDC/GRASS", "cashout": "seasonal"}, {"app": "Repocket", "rate": "~$0.20/GB, max 2 devices/IP", "cashout": "verify in account"}], "realistic_total_usd_month": "10-40", "warnings": ["home Wi-Fi only", "one account per service", "no VPN/emulator/VPS"]}

@app.get("/v1/faucet-rotation")
async def faucet_rotation():
    return {"core": [{"site": "TrustDice", "cadence": "every 6h", "times_toronto": ["08:00", "14:00", "20:00"]}, {"site": "SatoshiHero", "cadence": "daily"}], "hourly_stack": ["BetFury", "TronPick", "Litepick", "Solpick", "Dogepick"], "realistic_btc_sats_day": "500-800 gross before gates/fees", "warnings": ["manual claims only", "no bots/captcha solvers", "check eligibility"]}
