import os
import time
from dotenv import load_dotenv
from hindsight_client import Hindsight
from groq import Groq

load_dotenv()

hindsight = Hindsight(
    base_url=os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.ai"),
    api_key=os.getenv("HINDSIGHT_API_KEY"),
)
groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
BANK_ID = os.getenv("BANK_ID", "incident-response-v2")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")  # or qwen/qwen3-32b

SYSTEM_PROMPT = """You are a senior SRE on-call copilot.
Rules:
- Plain text only. No markdown.
- Maximum 6 lines, numbered steps.
- If past incidents are provided, the first line must be:
  "Matches past incident: <one-line summary>"
  Reuse the exact fixes and numbers from that incident.
  If a past fix FAILED, say "Skip: <fix> (failed before)".
  Always respect team rules found in the context.
- If nothing in the context applies, the first line must be:
  "No past incident match. Generic advice:"
- Never invent incidents, dates, or numbers that are not in the context."""

DEMO_QUERIES = [
    "payment-service CPU is high and latency is spiking after a traffic surge",
    "payment-service CPU is high, but only on one pod",
    "auth-service login requests failing with 500 after certificate renewal",
    "orders-db replication lag is growing and read replicas are stale",
]


# ---------- Memory layer (Hindsight) ----------

def get_memories(query: str) -> str:
    """Recall relevant past incidents. Never crashes the agent."""
    try:
        results = hindsight.recall(bank_id=BANK_ID, query=query)
        if not results.results:
            return "No relevant past incidents found."
        return "\n".join(f"- {r.text}" for r in results.results[:6])
    except Exception as e:
        return f"No relevant past incidents found. (memory unavailable: {e})"


def learn(text: str):
    """Retain a verified resolution. Only engineer-confirmed knowledge goes in."""
    try:
        hindsight.retain(bank_id=BANK_ID, content=text, context="verified resolution")
        print("Saved to memory.\n")
    except Exception as e:
        print(f"[Warning] Failed to save memory: {e}\n")


# ---------- LLM layer (Groq) ----------

def call_llm(prompt: str, retries: int = 2) -> str:
    extra = {"reasoning_effort": "low"} if "gpt-oss" in MODEL else {}
    last_error = None
    for attempt in range(retries + 1):
        try:
            response = groq.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_completion_tokens=1500,
                **extra,
            )
            answer = (response.choices[0].message.content or "").strip()
            if answer:
                return answer
            last_error = "empty answer"
        except Exception as e:
            last_error = str(e)
            extra = {}  # retry without optional params
        time.sleep(1)
    return f"LLM Error after {retries + 1} attempts: {last_error}"


# ---------- Agent ----------

def ask_agent(user_message: str, use_memory: bool = True, show_recall: bool = True) -> str:
    if use_memory:
        memories = get_memories(user_message)
        if show_recall:
            print("\n----- Recalled from Hindsight -----")
            print(memories)
            print("-----------------------------------\n")
    else:
        memories = "Memory is turned OFF. No past incidents available."

    prompt = f"""Past relevant incidents and team rules:
{memories}

New incident:
{user_message}

Give short practical advice."""
    return call_llm(prompt)


def compare(message: str):
    print("\n===== MEMORY OFF =====")
    print(ask_agent(message, use_memory=False))
    print("\n===== MEMORY ON (Hindsight) =====")
    print(ask_agent(message, use_memory=True))
    print()


def run_demo():
    for i, query in enumerate(DEMO_QUERIES, 1):
        print(f"\n################ DEMO {i}/{len(DEMO_QUERIES)} ################")
        print(f"Incident: {query}")
        compare(query)
        input("Press Enter for next...")
    print("Now teach it something new with: learn <text>, then run compare again.\n")


# ---------- CLI ----------

if __name__ == "__main__":
    print(__doc__)
    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        cmd = user_input.lower()

        if cmd in ("quit", "exit"):
            break
        elif cmd == "demo":
            run_demo()
        elif cmd.startswith("learn "):
            learn(user_input[6:].strip())
        elif cmd.startswith("compare "):
            compare(user_input[8:].strip())
        elif cmd.startswith("off "):
            print(f"\nAgent:\n{ask_agent(user_input[4:].strip(), use_memory=False)}\n")
        else:
            print(f"\nAgent:\n{ask_agent(user_input)}\n")
