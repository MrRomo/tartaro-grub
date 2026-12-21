#!/bin/bash
# The lab: this repo's menu in a VM with Secure Boot on, started by tartaro's own signed shim and GRUB.
#
#   lab/run.sh          everything below (fetch only the first time)
#   lab/run.sh fetch    copy the boot files from tartaro, and its kernel from Ubuntu's archive
#   lab/run.sh shots    pictures of the menu at 1440p, 1080p and 720p
#   lab/run.sh boot     pictures of what the Ubuntu and Windows entries start
#   lab/run.sh undo     install.sh and uninstall.sh: a failure and a removal must leave GRUB as it was
#
# Needs podman. Reads tartaro over ssh without sudo and changes nothing there. Pictures go to lab/out.
set -euo pipefail
LAB="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$LAB/.." && pwd)"
: "${LAB:?}" "${REPO:?}"
HOST=${TARTARO:-mrromo@tartaro.local} IMAGE=tartaro-grub-lab
SSH="ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=5 -o ServerAliveCountMax=3"
mkdir -p "$LAB/cache" "$LAB/out"

box () { podman run --rm --hostname tartaro -v "$REPO:/repo:ro" -v "$LAB/cache:/cache:ro" -v "$LAB/out:/out" "$@"; }

ready () {
    podman info >/dev/null 2>&1 || { echo "podman no responde: podman machine start" >&2; exit 1; }
    podman image exists $IMAGE || podman build -t $IMAGE -f "$LAB/Containerfile" "$LAB"
    [ "$1" = fetch ] || [ -f "$LAB/cache/kernel.deb" ] || fetch
}

fetch () {
    echo "Copio los ficheros de arranque de $HOST"
    local deb
    deb=$($SSH "$HOST" 'k=linux-image-$(uname -r); echo "${k}_$(dpkg-query -W -f "\${Version}" "$k")_amd64.deb"') \
        || { echo "$HOST no responde" >&2; exit 1; }
    rm -rf "$LAB/cache/host" "$LAB/cache/kernel.deb"; mkdir -p "$LAB/cache/host"
    $SSH "$HOST" 'tar -C / -cf - etc/grub.d etc/default/grub etc/default/grub.d \
        usr/share/grub/grub-mkconfig_lib boot/grub/x86_64-efi boot/grub/unicode.pf2 boot/grub/fonts \
        boot/efi/EFI/ubuntu boot/efi/EFI/Boot boot/efi/EFI/Microsoft/Boot/bootmgfw.efi' | tar -xf - -C "$LAB/cache/host"
    # The lab starts from Ubuntu's own menu, also when this one is already installed there.
    rm -f "$LAB/cache/host/etc/grub.d/09_mrromo" "$LAB/cache/host/etc/default/grub.d/99-mrromo.cfg"
    chmod +x "$LAB"/cache/host/etc/grub.d/[0-9]*
    kernel_deb "$deb"
}

# The signed kernel, from Ubuntu's archive or a mirror; Secure Boot checks it when the lab starts it.
kernel_deb () {
    local base
    for base in https://archive.ubuntu.com/ubuntu https://mirrors.edge.kernel.org/ubuntu; do
        curl -fsSL --connect-timeout 8 -o "$LAB/cache/kernel.part" "$base/pool/main/l/linux-signed/$1" || continue
        mv "$LAB/cache/kernel.part" "$LAB/cache/kernel.deb"; return
    done
    echo "no encuentro $1 en el archivo de Ubuntu" >&2; exit 1
}

disk () { box $IMAGE bash /repo/lab/mkdisk.sh > "$LAB/out/disk.log" 2>&1 || { tail -20 "$LAB/out/disk.log" >&2; exit 1; }; }
# vm NAME VIDEO_MB WIDTH HEIGHT step...: less video memory leaves the bigger modes out
vm () { box -e NAME="$1" -e VGAMEM="$2" $IMAGE bash /repo/lab/boot.sh "${@:3}" 2>&1 | sed "s/^/[$1] /"; }
together () { local bad=0 p; for p in "$@"; do wait "$p" || bad=1; done; return $bad; }

shots () {
    rm -f "$LAB"/out/menu-*.png; disk
    vm 1440 64 2560 1440 menu sleep:2 shot:menu-1440 key:down key:down key:ret sleep:2 key:down shot:menu-1440-advanced & a=$!
    vm 1080  8 1920 1080 menu sleep:2 shot:menu-1080 key:down key:down key:ret sleep:2 key:down shot:menu-1080-advanced & b=$!
    vm 720   4 1280  720 menu sleep:2 shot:menu-720 key:e sleep:2 shot:menu-720-edit & c=$!
    together $a $b $c
}

boot () {
    rm -f "$LAB"/out/boot-*.png; disk
    vm ubuntu  64 2560 1440 menu sleep:22 shot:boot-ubuntu & a=$!
    vm windows 64 2560 1440 menu key:down key:ret sleep:6 shot:boot-windows & b=$!
    together $a $b
    echo "Lo correcto en boot-ubuntu.png es un kernel panic (no hay disco raíz) y en boot-windows.png el"
    echo "error 0xc000000f de Windows Boot Manager (no hay BCD): los dos llegaron a arrancar."
}

undo () { box $IMAGE bash /repo/lab/undo.sh; }

[ $# -gt 0 ] || set -- shots boot undo
ready "$1"
for step; do case $step in
    fetch|shots|boot|undo) echo "== $step"; $step;;
    *) sed -n '2,11s/^# \{0,1\}//p' "$0"; exit 2;;
esac; done
ls "$LAB"/out/*.png 2>/dev/null || true
