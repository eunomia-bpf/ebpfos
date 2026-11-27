# Official PREEMPT_RT 7.1.8 kernel for the case 3 comparison (coordinator 2026-11-27)

Source: Debian trixie-backports, linux-signed-amd64 / linux 7.1.8-1~bpo13+1, flavour rt-amd64.
- linux-binary-7.1.8+deb13-rt-amd64 (vmlinuz): https://deb.debian.org/debian/pool/main/l/linux-signed-amd64/ , SHA256 matches the trixie-backports Packages index (2e8b55d0...).
- linux-modules-7.1.8+deb13-rt-amd64 and linux-base-7.1.8+deb13-rt-amd64 (config, System.map): removed from the live pool, fetched from snapshot.debian.org by file hash (sha1 2cb84fd1..., 95ec2888...), which matched.
Nothing compiled. debs/ keeps the three packages; x/ is their plain extraction.

Same release as our kernel (7.1.8). Config: CONFIG_PREEMPT_RT=y, CONFIG_HZ=250, CONFIG_NO_HZ_FULL=y, KVM_GUEST=y (config-highlights.txt). Our Native is HZ 1000.
Debian builds virtio_blk, virtio_net, ext4 and overlay as modules; guest-modules/ holds them decompressed with their dependencies, load-order.txt gives the insmod order (crc16 mbcache jbd2 ext4 virtio_blk failover net_failover virtio_net overlay). vermagic is 7.1.8+deb13-rt-amd64 for all. Add them to the guest initrd the way modules-1390 added overlay.ko for 1395, loaded by /init before the service drive is mounted.
