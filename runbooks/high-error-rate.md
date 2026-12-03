# HighErrorRate

Prometheus saw more than 2% HTTP 5xx responses for a minute while the app was receiving more than 0.5 requests per second. Some orders may fail even though the app still responds to health checks.

1. Query `up{job="lab14-app"}` in Prometheus. Follow the [AppDown runbook](app-down.md) if the target is down.
2. Query `job:http_errors:ratio_rate1m{job="lab14-app"}` and `sum by (route) (rate(http_requests_total{job="lab14-app",status=~"5.."}[1m]))`. Check the ratio and identify the failing route.
3. In Grafana Explore, run `{service="lab14-app"} | json | status >= 500`. Copy a request ID and filter with `{service="lab14-app"} |= "<request_id>"`. In the lab this shows a database timeout message and a 503 request line.
4. Reset the lab fault with `curl -fsS -X POST 'http://localhost:8000/chaos?error_rate=0'`. Keep traffic flowing and watch `docker compose logs --tail=20 webhook` for `[RESOLVED] HighErrorRate` as the evaluation window clears.

If errors persist with the fault off, contact the app owner with the start time, route and one request ID. Ask the database owner to check the dependency if the logs still show timeouts.

## HighLatencyP95

If the latency alert links here, open **p95 by route** and check which route went over 0.5 s. Use `{service="lab14-app"} | json | duration_ms > 500` in Loki to compare individual requests. Reset the lab delay with `curl -fsS -X POST 'http://localhost:8000/chaos?slow_ms=0'`. If p95 stays elevated with the delay off, send the app owner the route and a sample request ID.
