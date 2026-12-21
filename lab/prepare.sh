# Sourced in the lab's container: lays tartaro's boot files over /, stands in for what needs its real
# disks, and leaves a copy of the package in /root/pkg.
set -e
cp -a /cache/host/. /
ROOT_UUID=$(awk '/fs_uuid/ { print $2; exit }' /boot/efi/EFI/ubuntu/grub.cfg)   # GRUB's image looks for it
ESP_UUID=1AB0-2026

dpkg-deb -x /cache/kernel.deb /kernel
image=$(ls /kernel/boot/vmlinuz-*); version=${image##*/vmlinuz-}
for v in "$version" 1.0.0-1-generic; do                                          # and an older one
    cp "$image" "/boot/vmlinuz-$v"
    cpio -o -H newc 2>/dev/null < /dev/null | gzip > "/boot/initrd.img-$v"
done

mkdir -p /dev/disk/by-uuid; touch "/dev/disk/by-uuid/$ROOT_UUID"
rm -f /usr/sbin/grub-probe
cat > /usr/sbin/grub-probe <<P
#!/bin/bash
# Answers as tartaro's disks would.
t= d=
while [ \$# -gt 0 ]; do case "\$1" in
  --target=*) t=\${1#*=};; -t|--target) t=\$2; shift;; --device|-d) ;; *) d=\$1;; esac; shift; done
esp=; case "\$d" in /boot/efi*|/dev/nvme1n1p1) esp=1;; esac
case "\$t" in
  device)  [ \$esp ] && echo /dev/nvme1n1p1 || echo /dev/nvme1n1p4;;
  fs_uuid) [ \$esp ] && echo $ESP_UUID || echo $ROOT_UUID;;
  fs)      [ \$esp ] && echo fat || echo ext2;;
  partmap) echo gpt;;
esac
P
mv /usr/bin/uname /usr/bin/uname.real
printf '#!/bin/sh\n[ "$1" = -m ] && echo x86_64 || exec /usr/bin/uname.real "$@"\n' > /usr/bin/uname
printf '#!/bin/sh\nset -e\nexec grub-mkconfig -o /boot/grub/grub.cfg "$@"\n' > /usr/sbin/update-grub
chmod 755 /usr/sbin/grub-probe /usr/bin/uname /usr/sbin/update-grub
python3 -c "h=b'# GRUB Environment Block\n'; open('/boot/grub/grubenv','wb').write(h+b'#'*(1024-len(h)))"

mkdir /root/pkg; cp -r /repo/09_mrromo /repo/99-mrromo.cfg /repo/install.sh /repo/uninstall.sh /repo/theme /root/pkg/
sed -i '/sys\/firmware\/efi/d' /root/pkg/install.sh                              # a container has no UEFI
update-grub                                                                      # Ubuntu's own menu
