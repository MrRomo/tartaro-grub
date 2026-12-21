#!/bin/bash
# Installs tartaro's boot menu. Run as root: sudo bash install.sh
# It never touches the EFI partition, the boot order or the GRUB binaries, and it does not reboot.
# Anything that fails puts everything back as it was.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

say () { printf '\033[1;36m>\033[0m %s\n' "$*"; }
die () { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" = 0 ] || die "hace falta root: sudo bash $0"
[ "$(hostname)" = tartaro ] || die "este equipo no es tartaro"
[ -d /sys/firmware/efi ] || die "este equipo no arrancó por UEFI"
for f in theme/theme.txt theme/advanced.txt theme/main-1440.png theme/main-1080.png 09_mrromo 99-mrromo.cfg uninstall.sh; do
    [ -f "$f" ] || die "falta $f"
done

backup=/var/backups/grub-mrromo/$(date +%Y%m%d-%H%M%S)
mkdir -p "$backup/default"
cp -a /boot/grub/grub.cfg /etc/grub.d "$backup/"
cp -a /etc/default/grub /etc/default/grub.d "$backup/default/"
[ ! -d /boot/grub/themes/mrromo ] || cp -a /boot/grub/themes/mrromo "$backup/theme"
say "Copia de seguridad en $backup"

rollback () {
    trap - ERR
    printf '\033[1;31mFalló: dejo GRUB como estaba.\033[0m\n' >&2
    rm -rf /etc/grub.d/09_mrromo /etc/default/grub.d/99-mrromo.cfg /boot/grub/themes/mrromo
    cp -a "$backup/grub.d/." /etc/grub.d/
    cp -a "$backup/default/grub.d/." /etc/default/grub.d/
    [ ! -d "$backup/theme" ] || cp -a "$backup/theme" /boot/grub/themes/mrromo
    cp -a "$backup/grub.cfg" /boot/grub/grub.cfg
    rm -f /boot/grub/grub.cfg.new
    exit 1
}
trap rollback ERR

say "Instalo el tema en /boot/grub/themes/mrromo"
rm -rf /boot/grub/themes/mrromo
install -d -m 755 /boot/grub/themes/mrromo/icons
install -m 644 theme/*.png theme/*.txt /boot/grub/themes/mrromo/
install -m 644 theme/icons/*.png /boot/grub/themes/mrromo/icons/

say "Instalo el menú"
install -m 755 09_mrromo /etc/grub.d/09_mrromo
install -m 644 99-mrromo.cfg /etc/default/grub.d/99-mrromo.cfg
chmod a-x /etc/grub.d/10_linux /etc/grub.d/30_uefi-firmware

update-grub

for want in "^menuentry 'Ubuntu server 26.04'" "^menuentry 'Windows 11'" "^submenu 'Advanced options'" "themes/mrromo/theme.txt" "bootmgfw.efi"; do
    grep -q -- "$want" /boot/grub/grub.cfg || { echo "grub.cfg no contiene: $want" >&2; false; }
done
sync
trap - ERR

say "Entradas del menú:"
grep -E "^(menuentry|submenu) " /boot/grub/grub.cfg | cut -d"'" -f2 | sed 's/^/    /'
say "Listo. Se verá en el próximo arranque. Para volver atrás: sudo bash $PWD/uninstall.sh"
