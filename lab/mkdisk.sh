#!/bin/bash
# In the container: installs the package and makes /out/disk.img, laid out like tartaro's system disk
source /repo/lab/prepare.sh
bash /root/pkg/install.sh
cp /boot/grub/grub.cfg /out/grub.cfg; chmod 644 /out/grub.cfg
mkdir -p /stage/boot; cp -a /boot/grub /boot/vmlinuz-* /boot/initrd.img-* /stage/boot/
truncate -s 64M /tmp/esp.img;  mkfs.vfat -F32 -i "${ESP_UUID/-/}" /tmp/esp.img; mcopy -s -i /tmp/esp.img /boot/efi/EFI ::
truncate -s 400M /tmp/root.img; mkfs.ext4 -q -U "$ROOT_UUID" -d /stage /tmp/root.img
truncate -s 470M /tmp/disk.img
sgdisk -n1:2048:+64M -t1:ef00 -n4:133120:+400M -t4:8300 /tmp/disk.img
dd if=/tmp/esp.img of=/tmp/disk.img bs=1M seek=1 conv=notrunc status=none
dd if=/tmp/root.img of=/tmp/disk.img bs=1M seek=65 conv=notrunc status=none
cp --sparse=always /tmp/disk.img /out/disk.img
