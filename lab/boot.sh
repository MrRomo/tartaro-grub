#!/bin/bash
# In the container: boot.sh WIDTH HEIGHT step... starts /out/disk.img with Secure Boot on.
# A step is menu (wait for the themed menu), sleep:SECONDS, key:NAME or shot:NAME (to /out/NAME.png).
W=$1 H=$2; shift 2
cp /usr/share/OVMF/OVMF_VARS_4M.ms.fd /tmp/vars.fd; cp /out/disk.img /tmp/disk.img
qemu-system-x86_64 -machine q35,smm=on,accel=tcg -cpu max -m 2048 -smp 1 \
  -global driver=cfi.pflash01,property=secure,value=on -global ICH9-LPC.disable_s3=1 \
  -drive if=pflash,format=raw,unit=0,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd,readonly=on \
  -drive if=pflash,format=raw,unit=1,file=/tmp/vars.fd \
  -drive if=none,id=d,format=raw,file=/tmp/disk.img -device virtio-blk-pci,drive=d,bootindex=0 \
  -vga none -device VGA,edid=on,xres=$W,yres=$H,vgamem_mb=${VGAMEM:-64} -net none -display none \
  -monitor unix:/tmp/mon,server,nowait &
for i in $(seq 50); do [ -S /tmp/mon ] && break; sleep 0.2; done
hmp () { echo "$1" | socat - unix-connect:/tmp/mon >/dev/null; }

# The theme fills the screen with detail; GRUB's text menu, what a broken theme falls back to, does not.
menu () {
    local end=$((SECONDS + 45))
    while [ $SECONDS -lt $end ]; do
        hmp "screendump /tmp/now.png -f png"; sleep 0.5
        [ "$(stat -c %s /tmp/now.png 2>/dev/null || echo 0)" -gt 250000 ] && { echo "menú a los $SECONDS s"; return 0; }
        [ "$SECONDS" -lt 15 ] || cp /tmp/now.png "/out/failed-$NAME.png"
    done
    echo "FAIL: el tema no apareció; última pantalla en lab/out/failed-$NAME.png"; return 1
}

rm -f "/out/failed-$NAME.png"; bad=0
for step; do case $step in
  menu) menu || { bad=1; break; };;
  sleep:*) sleep "${step#*:}";;
  key:*) hmp "sendkey ${step#*:}"; sleep 0.7;;
  shot:*) hmp "screendump /out/${step#*:}.png -f png"; sleep 1;;
esac; done
hmp quit; wait; exit $bad
