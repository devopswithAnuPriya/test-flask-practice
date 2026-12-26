#!/bin/bash
# Run on the EC2 instance: bash deploy.sh <full-image-uri>
set -euo pipefail
IMAGE="$1"
REGISTRY="${IMAGE%%/*}"
REGION=$(echo "$REGISTRY" | cut -d. -f4)

aws ecr get-login-password --region "$REGION" | docker login -u AWS --password-stdin "$REGISTRY"
docker pull "$IMAGE"

docker stop flask-app 2>/dev/null || true
docker rm flask-app 2>/dev/null || true
docker run -d --name flask-app --restart unless-stopped \
  -p 5000:5000 --env-file "$HOME/app.env" "$IMAGE"

for attempt in $(seq 1 15); do
  sleep 3
  if curl -fsS --max-time 5 http://localhost:5000/health; then
    echo " Deployment healthy"
    exit 0
  fi
  echo "Attempt $attempt: not healthy yet"
done

echo "Health check failed"
docker logs --tail 50 flask-app
exit 1
