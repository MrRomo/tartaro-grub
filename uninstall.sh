#!/bin/bash
# Takes tartaro's boot menu away and builds Ubuntu's own again. Run as root: sudo bash uninstall.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "hace falta root: sudo bash $0" >&2; exit 1; }
rm -f /etc/grub.d/09_mrromo /etc/default/grub.d/99-mrromo.cfg
chmod a+x /etc/grub.d/10_linux /etc/grub.d/30_uefi-firmware
rm -rf /boot/grub/themes/mrromo
update-grub
echo "GRUB vuelve a ser el de Ubuntu. Las copias siguen en /var/backups/grub-mrromo."
