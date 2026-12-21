#!/bin/bash

set -euo pipefail

main() {
    cd "$HOME/TaskFlow-API"
    git fetch --tags
    tag=$(git describe --tags --abbrev=0 origin/main)
    new=$(git rev-parse "$tag^{commit}")
    deployed=$(cat ~/.taskflow-deployed)

    if [ "$new" = "$deployed" ]; then
        echo "No new commits to deploy."
        exit 0
    fi

    echo "Deploying new commit: $new"
    
    if ! git diff --quiet "$deployed" "$new" -- migrations scripts/deploy.sh; then
        echo "Database migrations or deployment script changed. Please run the deployment manually."
        exit 1
    fi

    git merge --ff-only "$new"
    docker compose build app web
    docker compose up -d app web

    curl -fsS --retry 10 --retry-delay 3 --retry-all-errors -o /dev/null http://127.0.0.1:8080/api/docs
    echo "$new" > ~/.taskflow-deployed
}

main "$@"; exit