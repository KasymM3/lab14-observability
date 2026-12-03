# AppDown

Prometheus could not scrape `lab14-app` for 30 seconds, or it had no matching target. Orders may be unavailable. Alertmanager groups the outage separately and suppresses related error and latency alerts while AppDown is active.

1. Query `up{job="lab14-app"}` and open Prometheus **Status → Target health**. Check the scrape error and confirm the target is `lab14-app:8000`.
2. Run `docker compose ps -a lab14-app` and `docker compose logs --tail=40 lab14-app`. If the container is up, check `curl -fsS http://localhost:8000/healthz` and `curl -fsS http://localhost:8000/metrics`.
3. For an intentional stop, run `docker compose start lab14-app`. If it exits again, read its startup logs and review the most recent configuration or image change before restarting.
4. Confirm `/healthz` responds, `up{job="lab14-app"}` returns `1`, and `docker compose logs --tail=20 webhook` eventually shows `[RESOLVED] AppDown`.

If the service stays down, escalate to the Compose host or app owner with the scrape error and startup logs. Coordinate a rollback if a recent change triggered the outage.
