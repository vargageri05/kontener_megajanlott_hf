import logging
import os
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, jsonify, request

VERSION = os.environ.get("APP_VERSION", "1.0")
MAX_SECONDS = 15.0
DEFAULT_SECONDS = 5.0

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("app")

app = Flask(__name__)


def is_prime(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def count_primes_for(seconds):
    start = time.monotonic()
    end = start + seconds
    n = 2
    found = 0
    while time.monotonic() < end:
        for _ in range(500):
            if is_prime(n):
                found += 1
            n += 1
    return found, time.monotonic() - start


@app.route("/api/message")
def message():
    return jsonify(
        message="Hello from Python v2!",
        application="Kubernetes homework",
    )


@app.route("/api/info")
def info():
    return jsonify(hostname=socket.gethostname(), version=VERSION)


@app.route("/api/compute")
def compute():
    seconds = request.args.get("seconds", default=DEFAULT_SECONDS, type=float)
    seconds = max(0.0, min(seconds, MAX_SECONDS))
    result, elapsed = count_primes_for(seconds)
    return jsonify(
        hostname=socket.gethostname(),
        execution_time=round(elapsed, 2),
        calculation="prime numbers",
        result=result,
    )


@app.route("/health")
def health():
    return jsonify(status="ok"), 200


def send_request(url, duration):
    started = time.monotonic()
    try:
        response = requests.get(
            url,
            params={"seconds": duration},
            timeout=duration + 30,
        )
        took = time.monotonic() - started
        host = response.json().get("hostname", "?") if response.ok else "?"
        log.info("status=%s backend=%s took=%.2fs", response.status_code, host, took)
        return response.status_code
    except Exception as exc:
        log.error("request failed: %s", exc)
        return None


def run_load_generator():
    try:
        backend_url = os.environ["BACKEND_URL"].rstrip("/")
        interval = float(os.environ["REQUEST_INTERVAL"])
        duration = float(os.environ["COMPUTE_DURATION"])
        concurrency = int(os.environ["CONCURRENT_REQUESTS"])
    except KeyError as exc:
        log.error("missing environment variable: %s", exc)
        sys.exit(1)

    url = backend_url + "/api/compute"
    log.info(
        "load generator started: url=%s interval=%ss duration=%ss concurrency=%s",
        url, interval, duration, concurrency,
    )

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        while True:
            futures = [pool.submit(send_request, url, duration) for _ in range(concurrency)]
            results = [f.result() for f in futures]
            ok = sum(1 for r in results if r == 200)
            log.info("batch finished: %s/%s successful", ok, concurrency)
            time.sleep(interval)


if __name__ == "__main__":
    mode = os.environ.get("APP_MODE", "server")
    if mode == "load-generator":
        run_load_generator()
    elif mode == "server":
        log.info("starting server, version %s", VERSION)
        app.run(host="0.0.0.0", port=5000, threaded=True)
    else:
        log.error("unknown APP_MODE: %s", mode)
        sys.exit(1)
