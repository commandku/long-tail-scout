# Long Tail Scout

An AI agent that watches long tail Solana tokens and explains, in plain
words, which ones deserve attention and which ones to skip.

Built for the CoinGecko API x Superteam Long Tail hackathon, AI Agents track.

## How it works

1. The agent pulls trending Solana pools from the CoinGecko API onchain
   endpoints. CoinGecko data is the core of every decision.
2. Five independent voices vote on each token: liquidity, volume, buy
   pressure, trend, and risk score.
3. A token only becomes a candidate when at least four of the five voices
   agree. Three yes votes means watch. Anything less means skip.
4. Every candidate carries its Solana mint address and a Solscan link, and
   the agent can verify the mint exists on Solana mainnet through a public
   RPC endpoint.

The agent is read only. No private keys, no wallet connection, no signing,
no real trades. It scouts and explains. The human decides.

## Run the demo

No API key needed for the bundled sample data:

    python3 agent.py --sample

## Run it live

    export COINGECKO_API_KEY=your_key_here
    python3 agent.py
    python3 agent.py --pro --verify

The `--pro` flag switches to the CoinGecko pro base URL used by paid plans
such as Analyst. The `--verify` flag checks candidate mints on Solana
mainnet. Each run also writes `last_report.json`.

## Why Solana

The long tail lives on Solana: thousands of small tokens, fast pools, cheap
verification. The agent speaks Solana natively through mint addresses,
Solscan links, and mainnet RPC reads.

## Dashboard

Run the agent once so `last_report.json` exists, then serve this folder and
open `index.html`:

    python3 -m http.server 8000

The page shows one card per token with the decision and every voice reason.

## Submission material

`SUBMISSION.md` holds the submission text and `VIDEO_SCRIPT.md` holds the
three minute demo script.

## How Coingecko API is used

The agent reads the CoinGecko API onchain trending pools endpoint for the
Solana network on the pro base URL, authenticated with the
`x-cg-pro-api-key` header. Pool liquidity, 24 hour volume, buy and sell
transaction counts, price, price change, fully diluted valuation, and pool
age drive the five voices. Copy `.env.example` to `.env` and put a real key
there for live runs. Never commit a real key.

Data by CoinGecko.

## How Solana is used

Every candidate carries its Solana mint address and a Solscan link, and the
agent verifies candidate mints on Solana mainnet through a public RPC read.
The agent is read only: no wallet, no signing, no real trades.

## Screenshots

![Five voices voting](docs/screenshot-voting.png)

![Live run results](docs/screenshot-live-run.png)

![Solana proof](docs/screenshot-solana.png)

## Demo video

https://x.com/0xGracetyn/status/2131459824017985726
