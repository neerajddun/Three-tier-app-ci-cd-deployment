# Three-Tier App CI/CD Deployment

A three-tier application (nginx frontend, Flask backend, PostgreSQL database) deployed to Kubernetes with a Jenkins CI pipeline and Argo CD GitOps delivery. Jenkins tests, builds, scans and pushes the container images, then commits the new image tags to this repository. Argo CD detects the commit and rolls the change out to the cluster, so Jenkins never needs direct access to Kubernetes.

## Architecture

```mermaid
flowchart LR
    Dev["Developer"] -->|git push| GH[("GitHub repository")]

    subgraph CI["CI: Jenkins"]
        direction TB
        J1["Checkout"] --> J2["Backend unit tests"]
        J2 --> J3["Build images (frontend + backend)"]
        J3 --> J4["Trivy image scan"]
        J4 --> J5["Push images"]
        J5 --> J6["Update GitOps manifests"]
    end

    GH -->|pipeline trigger| J1
    J5 -->|docker push| DH[("Docker Hub<br/>shop-frontend / shop-backend")]
    J6 -->|commit new image tags| GH

    GH -->|Argo CD watches k8s folder| ARGO["Argo CD"]

    subgraph K8S["Kubernetes cluster: namespace shop"]
        direction TB
        ING["Ingress"] --> FE["Frontend<br/>nginx, 2 replicas + HPA"]
        FE -->|/api| BE["Backend<br/>Flask + gunicorn, 2 replicas"]
        BE --> DB[("PostgreSQL<br/>StatefulSet + PVC")]
    end

    ARGO -->|sync manifests| K8S
    DH -->|image pull| K8S
    User["User"] --> ING
```

## Pipeline Flow

```mermaid
flowchart LR
    A["Declarative: Checkout SCM"] --> B["Checkout"]
    B --> C["Backend Unit Tests"]
    C --> D["Build Images"]
    D --> D1["Backend"]
    D --> D2["Frontend"]
    D1 --> E["Trivy Scan"]
    D2 --> E
    E --> F["Push Images"]
    F --> G["Update GitOps Manifests"]
    G --> H["Post Actions: cleanWs"]
```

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

## Pipeline Stages

| Stage | What it does |
|-------|--------------|
| Checkout | Pulls the source from GitHub |
| Backend Unit Tests | Builds the Dockerfile `test` stage, which runs pytest |
| Build Images | Builds the backend and frontend images in parallel, tagged `v1.<build number>` |
| Trivy Scan | Scans both images for CRITICAL vulnerabilities (marks the build UNSTABLE instead of failing) |
| Push Images | Logs in to Docker Hub and pushes both images |
| Update GitOps Manifests | Rewrites the image tags in `k8s/backend/backend.yaml` and `k8s/frontend/frontend.yaml`, commits with `[skip ci]` and pushes to `master` |
| Post Actions | Cleans the Jenkins workspace |

After the manifest commit, Argo CD syncs the change and rolls out the new pods.

## Setup

### 1. Jenkins

Create a Pipeline job from SCM pointing at this repository (branch `master`) and add these credentials:

| Credential ID | Type | Purpose |
|---------------|------|---------|
| `dockerhub-creds` | Username and password | Push images to Docker Hub |
| `github-creds` | Username and personal access token | Push manifest updates to GitHub |

The Jenkins agent needs Docker and Trivy installed. The `GIT_REPO` variable in the Jenkinsfile must not include `https://`, because the pipeline adds the scheme and credentials itself.

### 2. Argo CD

```bash
kubectl create namespace argocd
kubectl apply --server-side --force-conflicts -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl apply -f argocd/application.yaml
```

Open the UI with a port-forward:

```bash
kubectl port-forward svc/argocd-server -n argocd 8082:443
```

Then go to https://localhost:8082 and log in as `admin`. The initial password is stored in the `argocd-initial-admin-secret` secret.

### 3. Database secret

`k8s/db/db-secret.yaml` contains a placeholder password. For anything beyond practice, create the secret by hand and keep the file out of git:

```bash
kubectl create secret generic db-secret -n shop --from-literal=POSTGRES_PASSWORD='<strong-password>'
```

## Access the Application

```bash
kubectl get pods -n shop
kubectl port-forward svc/frontend -n shop 8080:80
```

Open http://localhost:8080. The page shows whether the frontend, backend and database are connected, and lets you add and delete items.

## Run Locally with Docker

```bash
docker network create shop
docker run -d --name db --network shop -e POSTGRES_PASSWORD=pass -e POSTGRES_DB=shop postgres:16-alpine
docker build -t shop-backend backend
docker build -t shop-frontend frontend
docker run -d --name backend --network shop -e DB_HOST=db -e DB_PASSWORD=pass shop-backend
docker run -d --name frontend --network shop -p 8081:80 shop-frontend
```

Open http://localhost:8081.

## Author

Neeraj, DevOps / Cloud Engineer
