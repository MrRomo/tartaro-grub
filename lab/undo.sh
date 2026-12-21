#!/bin/bash
# In the container: a failed install and a removal must leave exactly what was there
source /repo/lab/prepare.sh >/dev/null 2>&1; set +e
pkg=/root/pkg bad=0
state () { ls -l /etc/grub.d /etc/default/grub.d | awk '{ print $1, $9 }'; ls /boot/grub/themes 2>/dev/null; md5sum < /boot/grub/grub.cfg; }
pass () { echo "PASS $1"; }
fail () { echo "FAIL $1"; tail -5 /tmp/log; bad=1; }
installs () { bash $pkg/install.sh >/tmp/log 2>&1; }
same () { [ "$(state)" = "$1" ]; }
stock=$(state); cp $pkg/09_mrromo /tmp/good

echo 'echo "menuentry {"' >> $pkg/09_mrromo
! installs && same "$stock" && pass "error de sintaxis: revierte" || fail "error de sintaxis"
cp /tmp/good $pkg/09_mrromo

mv /boot/efi/EFI/Microsoft /tmp/ms
! installs && same "$stock" && pass "falta Windows: revierte" || fail "falta Windows"
mv /tmp/ms /boot/efi/EFI/Microsoft

installs && ours=$(state) && installs && same "$ours" && pass "instalar dos veces da lo mismo" || fail "instalar dos veces"

echo false >> $pkg/09_mrromo
! installs && same "$ours" && pass "una actualización fallida conserva el menú instalado" || fail "actualización fallida"
cp /tmp/good $pkg/09_mrromo

bash $pkg/uninstall.sh >/tmp/log 2>&1 && same "$stock" && pass "desinstalar vuelve al menú de Ubuntu" || fail "desinstalar"

installs; grep -q 1.0.0-1-generic /boot/grub/grub.cfg && rm /boot/*1.0.0-1-generic && update-grub >/tmp/log 2>&1 \
    && ! grep -q 1.0.0-1-generic /boot/grub/grub.cfg && pass "un kernel desinstalado sale del menú" || fail "kernel desinstalado"
exit $bad
