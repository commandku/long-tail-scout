# Submission draft

Project name: Long Tail Scout

Track: AI Agents

One line: An AI agent that watches long tail Solana tokens with CoinGecko API
onchain data, where five voices vote and at least four must agree before a
token becomes a candidate.

## What it does

Long Tail Scout scans trending Solana pools and judges every token with five
independent voices: liquidity, volume, buy pressure, trend, and risk. A token
becomes a candidate only when at least four of the five voices agree. Three
yes votes puts it on the watch list. Anything less is skipped. Every decision
comes with a plain word explanation for each voice, so a beginner can follow
why the agent said yes or no.

## Role of the CoinGecko API

CoinGecko API data is the core of every decision. The agent reads the
onchain trending pools endpoint for the Solana network and uses pool
liquidity, 24 hour volume, buy and sell transaction counts, price, price
change, fully diluted valuation, and pool age. Without CoinGecko data the
five voices have nothing to vote on.

## How it uses Solana

The agent is built for the Solana long tail. Every candidate carries its
Solana mint address and a Solscan link, and the agent can verify that a
candidate mint exists on Solana mainnet through a public RPC read. It is
read only by design: no wallet, no signing, no real trades. The agent scouts
and explains, the human decides.

## Links

Repository: https://github.com/commandku/long-tail-scout

Team X: @0xGracetyn

Superteam Earn profile: https://superteam.fun/earn/t/receive

## Demo flow

1. Run the agent on live CoinGecko data.
2. Show the ranked report with candidates, watch list, and skips.
3. Open the dashboard page and walk through one candidate and one skip,
   voice by voice.
4. Show the Solscan link and the mainnet mint verification.

Demo video: https://x.com/0xGracetyn/status/2131459824017985726
