#!/bin/bash
# As root, from a reviewed checkout: bash ops/install.sh /path/to/dedicated.pub
# This replaces the deployment account's authorized_keys. No proxy changes.
set -euo pipefail
[[ $EUID == 0 && $# == 1 ]] || { echo 'Run as root: bash ops/install.sh PUBLIC_KEY_FILE' >&2; exit 2; }
cd_script=$(dirname "$(realpath "$0")")
key=$(cat -- "$1")
[[ $key =~ ^ssh-ed25519[[:blank:]]+([a-zA-Z0-9+/=]+)([[:blank:]].*)?$ ]] || { echo 'Expected an Ed25519 public key' >&2; exit 1; }
key="ssh-ed25519 ${BASH_REMATCH[1]}"
ssh-keygen -lf - <<<"$key"
/usr/bin/python3 -I -c 'import sys; assert sys.version_info >= (3, 10)'
/usr/bin/curl -q --version >/dev/null
user=westlake-deploy
home=/var/lib/$user
web=/var/www/westlake
receiver=/usr/local/libexec/westlake-deploy
if ! id "$user" &>/dev/null; then
    useradd --system --user-group --home-dir "$home" --no-create-home --shell /bin/sh "$user"
fi
[[ $(id -Gn "$user") == "$user" && $(getent passwd "$user" | cut -d: -f6,7) == "$home:/bin/sh" ]]
passwd --lock "$user"
install -d -o root -g root -m 755 "$home" "$home/.ssh" /usr/local/libexec
install -o root -g root -m 755 "$cd_script/deploy.py" "$receiver"
[[ ! -L $web && ! -L $web/releases && ( ! -e $web/current || -L $web/current ) ]]
install -d -o "$user" -g "$user" -m 755 "$web" "$web/releases"
if [[ -L $web/current ]]; then
    active=$(realpath -e "$web/current")
    [[ -d $active && $(dirname "$active") == "$web/releases" ]]
    chown -h "$user:$user" "$web/current"
fi
# Existing releases must be dedicated static trees, not shared with other sites.
[[ -z $(find "$web/releases" ! -type f ! -type d -print -quit) ]] || { echo 'Unsafe release tree' >&2; exit 1; }
chown -R -h "$user:$user" "$web/releases"
find "$web/releases" -type d -exec chmod 755 {} +
find "$web/releases" -type f -exec chmod 644 {} +
printf 'restrict,command="%s" %s\n' "$receiver" "$key" > "$home/.ssh/authorized_keys"
chown root:root "$home/.ssh/authorized_keys"
chmod 644 "$home/.ssh/authorized_keys"

# Finish an interrupted switch before serving the website after reboot. This
# runs only the reviewed receiver, as the site account, without network access.
unit=westlake-recover.service
cat > "/etc/systemd/system/$unit" <<EOF
[Unit]
Description=Recover interrupted West Lake website deployment
RequiresMountsFor=$web
Before=nginx.service
ConditionPathExists=$web/.pending

[Service]
Type=oneshot
User=$user
Group=$user
ExecStart=$receiver --recover
NoNewPrivileges=yes
PrivateNetwork=yes
ProtectHome=yes
ProtectSystem=strict
ReadWritePaths=$web

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now "$unit"
