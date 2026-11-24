#!/bin/sh
# Container entrypoint.
# Cloud volumes are usually mounted owned by root. When started as root, fix the data
# directory's ownership, then drop privileges to the unprivileged "carenexa" user.
set -e
if [ "$(id -u)" = "0" ]; then
  mkdir -p /data
  chown -R carenexa:carenexa /data
  exec runuser -u carenexa -- "$@"
fi
exec "$@"
