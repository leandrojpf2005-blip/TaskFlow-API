#!/bin/bash

set -euo pipefail

cd "$HOME/TaskFlow-API"

docker compose exec -T db pg_dump -U postgres taskflow | gzip > "$HOME/backups/taskflow_$(date +%Y%m%d_%H%M%S).sql.gz"
ls -t "$HOME"/backups/taskflow_*.sql.gz | tail -n +8 | xargs -r rm --
