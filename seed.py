import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()

hindsight = Hindsight(
    base_url=os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.ai"),
    api_key=os.getenv("HINDSIGHT_API_KEY"),
)
BANK_ID = os.getenv("BANK_ID", "incident-response-v2")

past_incidents = [
    # ---- payment-service ----
    """Incident INC-1042 (2026-07-14): High CPU on payment-service with latency spike.
Alert: payment-service CPU 91%, p99 latency 2.4s.
Root cause: Sudden increase in payment validation requests filled the in-memory cache.
Service hit the database on every request and the DB connection pool was exhausted.
Resolution: Scaled replicas to 5, increased cache size to 20000, raised DB pool size to 100.
Enabled HPA with CPU target 60%.""",

    """Incident INC-1057 (2026-08-02): payment-service latency above 1 second at peak hours.
Root cause: Missing composite index on transactions(user_id, created_at). Slow queries drove CPU up.
Resolution: Added the composite index. Latency dropped from 1200ms to 180ms.""",

    """Incident INC-1063 (2026-08-19): payment-service pods restarting frequently (CrashLoopBackOff, OOMKilled).
Root cause: Memory leak in the payment validation library after upgrade to 2.4.1.
Resolution: Rolled back to 2.3.8. Fixed upstream in 2.4.3.""",

    """Incident INC-1071 (2026-09-05): High CPU on only ONE payment-service pod, other pods normal.
Root cause: Sticky sessions plus uneven load balancing sent most traffic to one pod.
Resolution: Switched load balancer to least-connection and restarted the overloaded pod.
Note: Scaling replicas did NOT help here because the traffic stayed pinned to the same pod.""",

    """Incident INC-1088 (2026-09-28): payment-service timeouts during a traffic surge.
First attempt FAILED: Restarting the pods only gave 5 minutes of relief and timeouts returned.
Root cause: Downstream fraud-check API had no timeout, so threads piled up.
Resolution: Set a 2s client timeout and added a circuit breaker. Do not rely on restarts for this symptom.""",

    # ---- auth-service ----
    """Incident INC-1094 (2026-10-03): auth-service login requests returning 500 right after TLS certificate renewal.
First attempt FAILED: Restarting auth-service did not fix it.
Root cause: Renewed certificate was deployed without the intermediate certificate chain.
Resolution: Reinstalled the full chain (leaf + intermediate) and reloaded the ingress. Errors stopped in 2 minutes.""",

    """Incident INC-1101 (2026-10-17): auth-service latency spikes every 15 minutes.
Root cause: Token cache TTL of 900s expired for all users at once, causing a thundering herd on the user DB.
Resolution: Added random jitter of +/-120s to the TTL. Spikes disappeared.""",

    """Incident INC-1110 (2026-11-02): auth-service 401 errors for a subset of users after deploy.
Root cause: Clock skew of 3 minutes on two nodes made JWTs look expired.
Resolution: Fixed NTP sync on the nodes and added a 60s leeway to JWT validation.""",

    # ---- orders-db ----
    """Incident INC-1115 (2026-11-09): orders-db read replicas stale, replication lag growing past 300 seconds.
Root cause: A long-running analytics query on the primary blocked replication replay.
Resolution: Killed the query, moved analytics to a dedicated replica. Lag returned to under 2 seconds.""",

    """Incident INC-1123 (2026-11-21): orders-db disk usage at 94% and growing fast.
Root cause: Unrotated WAL archive after a failed backup job.
First attempt FAILED: Deleting old tables freed little space.
Resolution: Fixed the backup job, archived and cleared WAL files. Disk dropped to 61%.""",

    """Incident INC-1130 (2026-12-01): orders-db connection errors 'too many clients' from orders-api.
Root cause: Connection leak in orders-api after a new release, pool never returned connections.
Resolution: Rolled back orders-api and set max connection lifetime to 300s with PgBouncer in front.""",

    # ---- team rules and preferences ----
    """TEAM RULE: Never restart payment-service pods during the settlement window 23:00-01:00 UTC.
Restarts in that window caused duplicate settlement batches in INC-0987. Prefer scaling or load balancer changes.""",

    """TEAM RULE: Any rollback must be announced in #sre-oncall first and needs one approver.
Database schema changes (indexes, migrations) are done only by the DBA on call and never directly in production.""",
]

print(f"Seeding {len(past_incidents)} items into bank '{BANK_ID}'...")
for item in past_incidents:
    hindsight.retain(bank_id=BANK_ID, content=item, context="past incident")
    print("Stored:", item.splitlines()[0][:80])

print("\nDone. Memory is ready. Run: python main.py")
