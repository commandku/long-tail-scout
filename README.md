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
