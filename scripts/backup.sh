#!/bin/bash

set -euo pipefail

cd "$HOME/TaskFlow-API"

docker compose exec -T db pg_dump -U postgres taskflow | gzip > "$HOME/backups/taskflow_$(date +%Y%m%d_%H%M%S).sql.gz"
