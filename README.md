# poc2-sample-app

Sample Python (Flask) service for POC-2: CI with Jenkins, Trivy and Amazon ECR, CD with ArgoCD and Helm on EKS.

| Endpoint | Returns |
|---|---|
| `/` | Greeting, app version, environment and the pod name that answered |
| `/health` | `{"status": "ok"}` for Kubernetes probes and the ALB health check |

## Configuration

| Variable | Default | Set by |
|---|---|---|
| `APP_VERSION` | `dev` | Helm chart (image tag) |
| `APP_ENV` | `dev` | Helm chart |
| `APP_NAME` | `poc2-sample-app` | Helm chart |

## Build and run locally

```bash
docker build -t poc2-sample-app:local .
docker run --rm -p 8080:8080 poc2-sample-app:local
curl http://localhost:8080/
```

The Helm chart that deploys this app lives in the `poc2-gitops` repository.
