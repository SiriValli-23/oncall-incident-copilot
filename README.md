# On-Call Incident Copilot

An incident response agent that **learns from every incident**, including the fixes that failed and the rules your team follows, using [Hindsight](https://github.com/vectorize-io/hindsight) as its memory layer.

## The problem

When production breaks at 2am, the answer usually exists somewhere: an old incident, a post-mortem, a Slack thread. A generic LLM can't see any of it, so it gives textbook advice and may even suggest the restart that already failed twice.

## What it does

- Recalls similar past incidents and reuses the exact fix and numbers.
- Remembers **failed** fixes and tells the engineer to skip them.
- Respects team rules (for example, "never restart during the settlement window").
- Gets smarter live: engineers save verified resolutions with `learn`, and the next similar incident is matched.
- `compare` shows Memory OFF and Memory ON side by side.

## How Hindsight is used

| Hindsight call | Where                         | Purpose                                                                           |
| -------------- | ----------------------------- | --------------------------------------------------------------------------------- |
| `retain`       | `seed.py`, `learn` command    | Stores past incidents, failed fixes, team rules and engineer-verified resolutions |
| `recall`       | `get_memories()` in `main.py` | Retrieves the most relevant memories for each new incident                        |

Design decision: **the agent never saves its own answers.** Only engineer-confirmed knowledge is retained, which keeps memory trustworthy and avoids a self-reinforcing feedback loop.

## Architecture

```
Engineer --> main.py --> Hindsight recall --> memories
                   \                              |
                    +--> Groq LLM (prompt + memories) --> short, specific advice
Engineer --learn--> Hindsight retain  (memory grows)
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env      # add your keys
python seed.py            # run once
python main.py
```

## Demo

```
compare payment-service CPU is high, but only on one pod
compare auth-service login requests failing with 500 after certificate renewal
learn Incident: <new incident, root cause, fix, what failed>
compare <the same new incident>     # now recalled
```

Or type `demo` for the scripted walkthrough.

## Example: Memory OFF vs ON

Paste your real terminal output here.

## Stack

Python, Hindsight Cloud (memory), Groq with `openai/gpt-oss-120b` (LLM), Band AI desktop.
