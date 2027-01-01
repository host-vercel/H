#!/usr/bin/env bash
# Configure this as the Railway service start command: bash /data/mode-agent/start.sh
set -euo pipefail
umask 077
if ! command -v python3 >/dev/null || ! command -v ffmpeg >/dev/null; then
 export DEBIAN_FRONTEND=noninteractive
 apt-get update -qq
 apt-get install -y -qq --no-install-recommends python3 python3-venv python3-pip ffmpeg ca-certificates libssl3 zlib1g
fi
for u in mode-bot mode-api mode-accounts; do id "$u" >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin "$u"; done
mkdir -p /data/mode-agent/root/var/lib/mode-agent /run/mode-telegram-local
for pair in '/data/mode-agent/root/opt/mode-agent:/opt/mode-agent' '/data/mode-agent/root/etc/mode-agent:/etc/mode-agent' '/data/mode-agent/root/var/lib/mode-agent:/var/lib/mode-agent'; do
 src=${pair%%:*}; dst=${pair#*:}
 if [ -e "$dst" ] && [ "$(readlink -f "$dst")" != "$src" ]; then echo "Unexpected existing path $dst" >&2; exit 1; fi
 [ -L "$dst" ] || ln -s "$src" "$dst"
done
chmod 711 /data/mode-agent /data/mode-agent/root
chmod 755 /data/mode-agent/root/opt /data/mode-agent/root/etc /data/mode-agent/root/var /data/mode-agent/root/var/lib /var/lib/mode-agent
chmod 700 /etc/mode-agent
for dir in bot telegram-session; do mkdir -p "/var/lib/mode-agent/$dir"; chown -R mode-bot:mode-bot "/var/lib/mode-agent/$dir"; chmod 700 "/var/lib/mode-agent/$dir"; done
mkdir -p /var/lib/mode-agent/accounts
chown -R mode-accounts:mode-accounts /var/lib/mode-agent/accounts
chmod 700 /var/lib/mode-agent/accounts
chown mode-bot:mode-bot /run/mode-telegram-local; chmod 700 /run/mode-telegram-local
if [ "${1:-}" = '--prepare-only' ]; then exit 0; fi
nohup flock -n /run/mode-agent-supervisor.lock /usr/bin/python3 /data/mode-agent/supervisor.py >>/tmp/mode-agent-supervisor.log 2>&1 </dev/null &
exec /bin/bash /start.sh
