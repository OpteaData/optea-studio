#!/usr/bin/env bash
# Install (or remove with --remove) a systemd user timer that runs `bin/studio due` every 5 minutes during the
# publishing window. The runner itself decides what is due (studio/agenda.py), so the timer can be generous.
#   scripts/install-timer.sh            install / update
#   scripts/install-timer.sh --remove   uninstall
# Needs the machine on (and the user logged in, or `loginctl enable-linger $USER`) during the window.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
NAME=optea-studio-due

if [[ "${1:-}" == "--remove" ]]; then
  systemctl --user disable --now "$NAME.timer" 2>/dev/null || true
  rm -f "$UNIT_DIR/$NAME.service" "$UNIT_DIR/$NAME.timer"
  systemctl --user daemon-reload
  echo "removed $NAME"; exit 0
fi

# window and time zone from .env (defaults match studio/config.py)
val() { grep -E "^$1=" "$ROOT/.env" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d "\"'" || true; }
TZ_="$(val STUDIO_TZ)"; TZ_="${TZ_:-UTC}"
WIN="$(val STUDIO_WINDOW)"; WIN="${WIN:-19:30-21:00}"
H0="${WIN%%:*}"; END="${WIN#*-}"; H1="${END%%:*}"
H0=$((10#$H0)); H1=$((10#$H1))

mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/$NAME.service" <<EOF
[Unit]
Description=optea-studio: publish the scheduled reel that is due

[Service]
Type=oneshot
WorkingDirectory=$ROOT
ExecStart=$ROOT/bin/studio due
EOF
cat > "$UNIT_DIR/$NAME.timer" <<EOF
[Unit]
Description=optea-studio: check the publishing agenda every 5 minutes during the window

[Timer]
OnCalendar=*-*-* $H0..$H1:00/5:00 $TZ_
AccuracySec=30s

[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now "$NAME.timer"
systemctl --user list-timers "$NAME.timer" --no-pager
echo "logs: journalctl --user -u $NAME.service   ·   agenda log: <STUDIO_SCHEDULED_DIR>/agenda.log"
