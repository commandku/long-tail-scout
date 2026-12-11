#!/usr/bin/env python3
"""
Long Tail Scout: an AI agent that watches long tail Solana tokens.

Data core: CoinGecko API onchain endpoints for the Solana network
(trending pools plus pool market data). Five independent voices vote on
every token: liquidity, volume, buy pressure, trend, and risk. A token
only becomes a candidate when at least four of the five voices agree.

Safety boundary: read only. No private keys, no wallet, no signing,
no real trades. The agent explains its decision and stops there.
Solana usage: every candidate carries its Solana mint address, a Solscan
link, and an optional onchain existence check through a public Solana
RPC endpoint.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SAMPLE_PATH = BASE_DIR / "sample_data.json"
REPORT_PATH = BASE_DIR / "last_report.json"

CG_DEMO_BASE = "https://api.coingecko.com/api/v3"
CG_PRO_BASE = "https://pro-api.coingecko.com/api/v3"
SOLANA_RPC = "https://api.mainnet-beta.solana.com"

MIN_LIQUIDITY_USD = 75_000
MIN_VOLUME_24H_USD = 50_000
MIN_BUY_PRESSURE = 1.30
MAX_RISK_SCORE = 30
VOTES_NEEDED = 4


@dataclass
class Token:
    name: str
    symbol: str
    mint: str
    price_usd: float
    liquidity_usd: float
    volume_24h_usd: float
    buys_24h: int
    sells_24h: int
    price_change_1h: float
    price_change_24h: float
    fdv_usd: float
    pool_age_hours: float

    @property
    def buy_pressure(self) -> float:
        if self.sells_24h <= 0:
            return float(self.buys_24h)
        return self.buys_24h / self.sells_24h

    @property
    def risk_score(self) -> float:
        """0 is calm, 100 is dangerous. Simple transparent heuristic."""
        score = 0.0
        if self.liquidity_usd < MIN_LIQUIDITY_USD:
            score += 35
        elif self.liquidity_usd < 150_000:
            score += 15
        if self.pool_age_hours < 6:
            score += 25
        elif self.pool_age_hours < 24:
            score += 12
        if self.fdv_usd > 0 and self.liquidity_usd / self.fdv_usd < 0.02:
            score += 20
        if abs(self.price_change_1h) > 40:
            score += 20
        elif abs(self.price_change_1h) > 20:
            score += 10
        return min(score, 100.0)


@dataclass
class Vote:
    voice: str
    agree: bool
    reason: str


@dataclass
class Verdict:
    token: Token
    votes: list[Vote] = field(default_factory=list)

    @property
    def yes(self) -> int:
        return sum(1 for v in self.votes if v.agree)

    @property
    def decision(self) -> str:
        if self.yes >= VOTES_NEEDED:
            return "CANDIDATE"
        if self.yes == 3:
            return "WATCH"
        return "SKIP"

    @property
    def summary(self) -> str:
        yes = [v.voice.lower() for v in self.votes if v.agree]
        no = [v.voice.lower() for v in self.votes if not v.agree]
        if self.decision == "CANDIDATE":
            base = f"{self.token.symbol} passed {self.yes} of 5 voices"
            if no:
                return base + f", only {', '.join(no)} said no."
            return base + ", every voice agreed."
        if self.decision == "WATCH":
            return (f"{self.token.symbol} is close, {self.yes} of 5 voices agreed. "
                    f"Waiting on {', '.join(no)}.")
        return (f"{self.token.symbol} was skipped, only {self.yes} of 5 voices agreed. "
                f"The no votes came from {', '.join(no)}.")


def judge(token: Token) -> Verdict:
    votes = [
        Vote(
            "Liquidity",
            token.liquidity_usd >= MIN_LIQUIDITY_USD,
            f"liquidity ${token.liquidity_usd:,.0f} vs floor ${MIN_LIQUIDITY_USD:,}",
        ),
        Vote(
            "Volume",
            token.volume_24h_usd >= MIN_VOLUME_24H_USD,
            f"24h volume ${token.volume_24h_usd:,.0f} vs floor ${MIN_VOLUME_24H_USD:,}",
        ),
        Vote(
            "Buy pressure",
            token.buy_pressure >= MIN_BUY_PRESSURE,
            f"buys/sells {token.buy_pressure:.2f}x vs floor {MIN_BUY_PRESSURE:.2f}x",
        ),
        Vote(
            "Trend",
            token.price_change_1h > 0 and token.price_change_24h > 0,
            f"1h {token.price_change_1h:+.1f}% and 24h {token.price_change_24h:+.1f}%",
        ),
        Vote(
            "Risk",
            token.risk_score <= MAX_RISK_SCORE,
            f"risk score {token.risk_score:.0f} vs ceiling {MAX_RISK_SCORE}",
        ),
    ]
    return Verdict(token=token, votes=votes)


def fetch_json(url: str, headers: dict[str, str]) -> Any:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_from_coingecko(api_key: str, pro: bool) -> list[Token]:
    """Pull trending Solana pools from the CoinGecko onchain API."""
    base = CG_PRO_BASE if pro else CG_DEMO_BASE
    header = "x-cg-pro-api-key" if pro else "x-cg-demo-api-key"
    headers = {"Accept": "application/json", header: api_key}
    url = f"{base}/onchain/networks/solana/trending_pools?page=1"
    return parse_pools(fetch_json(url, headers))


def parse_pools(payload: dict) -> list[Token]:
    tokens: list[Token] = []
    for pool in payload.get("data", []):
        attrs = pool.get("attributes", {})
        rel = pool.get("relationships", {})
        base_token = rel.get("base_token", {}).get("data", {})
        mint = str(base_token.get("id", "")).removeprefix("solana_")
        txns = attrs.get("transactions", {}).get("h24", {})
        created = attrs.get("pool_created_at")
        age_hours = 999.0
        if created:
            try:
                born = datetime.fromisoformat(created.replace("Z", "+00:00"))
                age_hours = (datetime.now(timezone.utc) - born).total_seconds() / 3600
            except ValueError:
                pass
        tokens.append(
            Token(
                name=attrs.get("name", "unknown"),
                symbol=str(attrs.get("name", "?")).split("/")[0].strip(),
                mint=mint,
                price_usd=float(attrs.get("base_token_price_usd") or 0),
                liquidity_usd=float(attrs.get("reserve_in_usd") or 0),
                volume_24h_usd=float((attrs.get("volume_usd") or {}).get("h24") or 0),
                buys_24h=int(txns.get("buys") or 0),
                sells_24h=int(txns.get("sells") or 0),
                price_change_1h=float((attrs.get("price_change_percentage") or {}).get("h1") or 0),
                price_change_24h=float((attrs.get("price_change_percentage") or {}).get("h24") or 0),
                fdv_usd=float(attrs.get("fdv_usd") or 0),
                pool_age_hours=age_hours,
            )
        )
    best: dict[str, Token] = {}
    for token in tokens:
        key = token.mint or token.symbol
        if key not in best or token.liquidity_usd > best[key].liquidity_usd:
            best[key] = token
    return list(best.values())


def load_sample() -> list[Token]:
    rows = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    return [Token(**row) for row in rows]


def solana_mint_exists(mint: str) -> bool | None:
    """Read only onchain check through a public Solana RPC endpoint."""
    if not mint:
        return None
    body = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
         "params": [mint, {"encoding": "base64"}]}
    ).encode()
    req = urllib.request.Request(
        SOLANA_RPC, data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("result", {}).get("value") is not None
    except Exception:
        return None


def render(verdicts: list[Verdict], source: str) -> str:
    lines = [
        "Long Tail Scout report",
        f"Source: {source}",
        f"Scanned: {len(verdicts)} Solana tokens",
        "",
    ]
    for v in sorted(verdicts, key=lambda x: (-x.yes, -x.token.volume_24h_usd)):
        t = v.token
        lines.append(
            f"[{v.decision}] {t.symbol}  votes {v.yes}/5  "
            f"price ${t.price_usd:.6f}  liquidity ${t.liquidity_usd:,.0f}"
        )
        lines.append(f"    {v.summary}")
        for vote in v.votes:
            mark = "yes" if vote.agree else "no "
            lines.append(f"    {mark}  {vote.voice}: {vote.reason}")
        if t.mint:
            lines.append(f"    mint {t.mint}")
            lines.append(f"    https://solscan.io/token/{t.mint}")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Long Tail Scout agent")
    parser.add_argument("--sample", action="store_true",
                        help="run on bundled sample data, no API key needed")
    parser.add_argument("--pro", action="store_true",
                        help="use the CoinGecko pro or analyst base URL")
    parser.add_argument("--verify", action="store_true",
                        help="verify candidate mints on Solana mainnet")
    parser.add_argument("--pools-file",
                        help="read a saved CoinGecko trending pools JSON file")
    args = parser.parse_args()

    if args.pools_file:
        payload = json.loads(Path(args.pools_file).read_text(encoding="utf-8"))
        tokens = parse_pools(payload)
        source = "CoinGecko API onchain trending pools, Solana network, live"
    elif args.sample:
        tokens, source = load_sample(), "bundled sample data (demo mode)"
    else:
        api_key = os.environ.get("COINGECKO_API_KEY", "").strip()
        if not api_key:
            print("Set COINGECKO_API_KEY first, or run with --sample for the demo.")
            return 2
        try:
            tokens = load_from_coingecko(api_key, pro=args.pro)
        except urllib.error.HTTPError as exc:
            print(f"CoinGecko API answered HTTP {exc.code}. Check the key and plan.")
            return 1
        source = "CoinGecko API onchain trending pools, Solana network"

    verdicts = [judge(t) for t in tokens]
    print(render(verdicts, source))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "results": [
            {
                "symbol": v.token.symbol,
                "mint": v.token.mint,
                "decision": v.decision,
                "summary": v.summary,
                "votes_yes": v.yes,
                "votes": [vars(x) for x in v.votes],
                "solscan": f"https://solscan.io/token/{v.token.mint}" if v.token.mint else "",
                "mint_onchain": solana_mint_exists(v.token.mint)
                if args.verify and v.decision == "CANDIDATE" else None,
            }
            for v in verdicts
        ],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved {REPORT_PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
