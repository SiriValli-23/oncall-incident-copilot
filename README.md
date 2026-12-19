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
Alert: `auth-service login requests failing with 500 after certificate renewal`

**Memory OFF** (generic advice):
```
No past incident match. Generic advice:
1. Verify the new certificate is correctly installed and not expired; check its validity dates and SAN entries.
2. Ensure the full certificate chain (intermediate and root) is present and correctly configured in the auth-service TLS settings.
3. Restart or reload the auth-service to pick up the new certificate and confirm the process exits without errors.
4. Examine auth-service logs and upstream proxy logs for TLS handshake failures or related stack traces.
5. If the issue persists, revert to the previous certificate backup and redeploy to restore service functionality.
6. After resolution, add a post-renewal checklist to the runbook to prevent recurrence.
```

**Memory ON** (Hindsight recalled INC-1094):
```
Matches past incident: auth-service login requests returned 500 errors following a TLS certificate renewal
1. Skip: Restart auth-service (failed before)
2. Reinstall the full TLS certificate chain on the auth-service ingress.
3. Reload or roll the ingress controller to pick up the new chain.
4. Verify the service returns 200 OK for login requests.
5. Monitor logs for 500 errors for the next few minutes.
```

**What changed:** with memory, the agent skips the restart that already failed in a previous incident and goes straight to the fix that worked.

---

Alert: `payment-service pods need a restart at 23:30 UTC`

**Memory OFF** tells the engineer to run `kubectl rollout restart` at 23:30.

**Memory ON** recalls the team rule and defers the restart until after the settlement window (23:00-01:00 UTC), suggesting scaling or load balancer changes instead. That avoids the duplicate settlement batches caused by an earlier incident.

## Stack

Python, Hindsight Cloud (memory), Groq with `openai/gpt-oss-120b` (LLM), Band AI desktop.
