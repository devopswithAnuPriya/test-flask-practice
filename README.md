# Student Registration System: CI/CD to AWS

Flask + MongoDB app. Every push to `main` runs GitHub Actions:
test → build → push to ECR → deploy to EC2 → email.

## Run locally
Create `.env` with `MONGO_URI` (include the database name) and `SECRET_KEY`, then:

    pip install -r requirements.txt
    python -m pytest
    python app.py        # http://localhost:5000, health check at /health

## Prerequisites
- **ECR:** a private repository.
- **MongoDB Atlas:** a cluster and user; allow the EC2 public IP under Network Access.
- **EC2:** Amazon Linux 2023 with an Elastic IP.
  - IAM instance role with `AmazonEC2ContainerRegistryReadOnly`.
  - Security group: inbound TCP 5000 and 22.
  - Docker: `sudo dnf install -y docker && sudo systemctl enable --now docker && sudo usermod -aG docker ec2-user`
- **IAM user for the pipeline:** permission to push to the ECR repository
  (`AmazonEC2ContainerRegistryPowerUser`).

## Secrets
Add under Settings → Secrets and variables → Actions:

| Secret | Value |
|---|---|
| AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY | pipeline IAM user keys |
| AWS_REGION | e.g. ap-south-1 |
| ECR_REPOSITORY | repository name only |
| EC2_HOST, EC2_USER | Elastic IP, ec2-user |
| EC2_SSH_KEY | full contents of the .pem file |
| MONGO_URI, SECRET_KEY | application settings |
| SMTP_SERVER | e.g. smtp.gmail.com (port 587) |
| SMTP_USERNAME, SMTP_PASSWORD | sender address and app password |
| MAIL_TO | recipient |

## How deployment connects, and why
The pipeline uses **SSH**: it is simple, easy to debug and needs no SSM setup.
The trade-off is that port 22 must be reachable from GitHub's runners, whose IPs
change, so it is open to the internet with key-only login. SSM would avoid that.

`scripts/deploy.sh` pulls the image, replaces the `flask-app` container and polls
`/health` (which also pings MongoDB). If it never succeeds, the run fails.
The previous container is not restored automatically.

## Manual deployment
From your machine, in the repository (replace the placeholders):

    REGISTRY=<account-id>.dkr.ecr.<region>.amazonaws.com
    IMAGE=$REGISTRY/<repo>:$(git rev-parse HEAD)
    aws ecr get-login-password --region <region> | docker login -u AWS --password-stdin $REGISTRY
    docker build -t $IMAGE . && docker push $IMAGE
    scp -i key.pem scripts/deploy.sh ec2-user@<host>:
    ssh -i key.pem ec2-user@<host> "bash deploy.sh $IMAGE"

`~/app.env` on the instance must contain `MONGO_URI=...` and `SECRET_KEY=...` (no quotes).
