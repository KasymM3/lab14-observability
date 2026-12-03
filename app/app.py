import json
import logging
import os
import random
import socket
import sys
import time
import uuid
from datetime import datetime, timezone

import flask.cli
from flask import Flask, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)
version = os.getenv("APP_VERSION", "dev")
faults = {
    "error_rate": float(os.getenv("ERROR_RATE", "0")),
    "slow_ms": int(os.getenv("SLOW_MS", "0")),
}
requests = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
latency = Histogram(
    "http_request_duration_seconds", "Request latency", ["method", "route"],
    buckets=(0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 1, 2.5, 5),
)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "msg": record.getMessage(),
            **getattr(record, "fields", {}),
        })


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("lab14")
log.addHandler(handler)
log.setLevel(logging.INFO)
logging.getLogger("werkzeug").disabled = True
flask.cli.show_server_banner = lambda *args: None


@app.before_request
def start_request():
    g.start = time.perf_counter()
    g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]


@app.after_request
def observe(response):
    route = request.url_rule.rule if request.url_rule else "unmatched"
    if route == "/metrics":
        return response
    elapsed = time.perf_counter() - g.start
    status = response.status_code
    requests.labels(request.method, route, str(status)).inc()
    latency.labels(request.method, route).observe(elapsed)
    response.headers["X-Request-ID"] = g.request_id
    log.log(logging.ERROR if status >= 500 else logging.INFO, "request", extra={
        "fields": {
            "request_id": g.request_id, "method": request.method, "path": request.path,
            "status": status, "duration_ms": round(elapsed * 1000, 1),
        },
    })
    return response


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/version")
def get_version():
    return {"version": version, "host": socket.gethostname()}


@app.get("/api/orders")
def orders():
    current = faults
    time.sleep(random.uniform(0.01, 0.06) + current["slow_ms"] / 1000)
    if random.random() < current["error_rate"]:
        log.error("database timeout", extra={"fields": {"request_id": g.request_id}})
        return {"error": "database timeout"}, 503
    return {"orders": [{"id": i, "total": 1000 * i} for i in range(1, 4)]}


@app.post("/chaos")
def chaos():
    global faults
    try:
        error_rate = float(request.args.get("error_rate", faults["error_rate"]))
        slow_ms = int(request.args.get("slow_ms", faults["slow_ms"]))
    except ValueError:
        return {"error": "Expected a numeric error_rate and an integer slow_ms"}, 400
    if not (0 <= error_rate <= 1 and 0 <= slow_ms <= 5000):
        return {"error": "Use error_rate in [0, 1] and slow_ms in [0, 5000]"}, 400
    faults = {"error_rate": error_rate, "slow_ms": slow_ms}
    log.warning("chaos changed", extra={"fields": {"request_id": g.request_id, **faults}})
    return faults


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, threaded=True)
