#!/usr/bin/env sh
# Creates the database and the first accounts. Run once after the first deployment.
# Passwords are printed once. Save them, then change them after first sign-in.
set -e
docker compose run --rm app python -m app.seed
