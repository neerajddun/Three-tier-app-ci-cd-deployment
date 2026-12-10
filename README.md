# Three-Tier App CI/CD Deployment

A three-tier application (nginx frontend, Flask backend, PostgreSQL database) deployed to Kubernetes with a Jenkins CI pipeline and Argo CD GitOps delivery. Jenkins tests, builds, scans and pushes the container images, then commits the new image tags to this repository. Argo CD detects the commit and rolls the change out to the cluster, so Jenkins never needs direct access to Kubernetes.

## Pipeline Run

Jenkins stage view of a successful run. All stages passed, including the parallel image builds, the Trivy scan, the Docker Hub push, and the GitOps manifest update.

![Jenkins pipeline stage view](screenshot_1a7725.png)

## Argo CD Deployment

Argo CD synced the manifest commit made by Jenkins and rolled out the new images to the `shop` namespace.

![Argo CD application tree](screenshot_45fe7f.png)
## Tech Stack

| Area | Tools |
|------|-------|
| Frontend | nginx, HTML and JavaScript |
| Backend | Python, Flask, gunicorn, psycopg2 |
| Database | PostgreSQL 16 (StatefulSet with a persistent volume) |
| CI | Jenkins (declarative pipeline) |
| Image security | Trivy |
| Registry | Docker Hub |
| CD | Argo CD (GitOps) |
| Orchestration | Kubernetes (Deployments, StatefulSet, HPA, Ingress, NetworkPolicies) |

## Repository Structure

```
.
├── Jenkinsfile                  # CI pipeline
├── argocd/
│   └── application.yaml         # Argo CD Application (watches the k8s folder)
├── backend/
│   ├── Dockerfile               # base, test and runtime stages
│   ├── app.py                   # Flask API
│   ├── test_app.py              # pytest unit tests
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── Dockerfile
│   ├── index.html               # UI
│   └── nginx.conf               # serves the page, proxies /api to the backend
├── k8s/
│   ├── namespace.yaml
│   ├── app-ingress.yaml
│   ├── network-policies.yaml
│   ├── db/                      # db.yaml, db-secret.yaml
│   ├── backend/                 # backend.yaml (Deployment + Service)
│   └── frontend/                # frontend.yaml (Deployment + Service + HPA)
└── docs/images/                 # README screenshots
```



Open http://localhost:8081.

## Author

Neeraj, DevOps / Cloud Engineer
