#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ $EUID != 0 ]] || { echo 'Run as normal user / 請勿使用 root'; exit 1; }
source /etc/os-release
[[ $ID == fedora ]] || { echo 'Fedora only / 僅支援 Fedora'; exit 1; }
# Keep the checkout on the local Linux filesystem for persistent Stow links.
case "$(findmnt -T "$PWD" -no FSTYPE)" in exfat|vfat|ntfs*|fuseblk) echo 'Copy project to ~/linux-setup first / 請先複製到家目錄'; exit 1;; esac
sudo dnf install -y python3 python3-pip git
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
exec .venv/bin/python app.py "$@"
