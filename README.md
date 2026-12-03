# Lab 14 — Observability with Docker Compose

A Flask app serves `/api/orders`, exposes Prometheus metrics, and writes JSON request logs. Prometheus and Alertmanager evaluate and route alerts to a local webhook. Alloy reads the Compose containers' logs and ships them to Loki. Grafana loads both data sources and the RED dashboard from this repository.

## Run locally

Requires Docker Compose v2 or later, `curl` and `openssl`. On Windows, run the commands inside WSL with Docker Desktop integration enabled.

```sh
printf 'GRAFANA_PASSWORD=%s\n' "$(openssl rand -hex 12)" > .env
docker compose up -d --build
docker compose ps
docker compose exec -T prometheus promtool check rules /etc/prometheus/rules.yml
```

Open Grafana on `http://localhost:3000` as `admin` with the password from `.env`. Prometheus listens on `http://localhost:9090`, Alertmanager on `http://localhost:9093`, and the app on `http://localhost:8000`. The dashboard file is `dashboards/lab14.json`.

## Generate traffic and test the alerts

```sh
while true; do curl -s -o /dev/null http://localhost:8000/api/orders; sleep 0.1; done
```

In another shell, watch `docker compose logs -f webhook`. Use `curl -fsS -X POST 'http://localhost:8000/chaos?error_rate=0.1'` for errors, or `curl -fsS -X POST 'http://localhost:8000/chaos?slow_ms=600'` for latency. Reset both with `curl -fsS -X POST 'http://localhost:8000/chaos?error_rate=0&slow_ms=0'`. The runbooks cover [high error rate](runbooks/high-error-rate.md) and [app downtime](runbooks/app-down.md).

Stop the traffic loop with Ctrl+C. `docker compose down` stops the lab while keeping data volumes.
