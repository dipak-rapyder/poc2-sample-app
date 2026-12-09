"""POC-2 sample application: a small HTTP service for the EKS CI/CD pipeline."""

import os
import socket

from flask import Flask, jsonify

app = Flask(__name__)

APP_NAME = os.getenv("APP_NAME", "poc2-sample-app")
APP_VERSION = os.getenv("APP_VERSION", "dev")
APP_ENV = os.getenv("APP_ENV", "dev")


@app.get("/")
def index():
    """Return a greeting plus details that show which pod and version answered."""
    return jsonify(
        message=f"Hello from {APP_NAME} - v2 deployed by GitOps",
        version=APP_VERSION,
        environment=APP_ENV,
        pod=socket.gethostname(),
    )


@app.get("/health")
def health():
    """Health endpoint for Kubernetes probes and the ALB target group."""
    return jsonify(status="ok"), 200


if __name__ == "__main__":
    # Local run only; in the container the app is served by gunicorn.
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
