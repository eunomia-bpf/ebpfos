#!/bin/sh
# Create a GitHub release with three assets. Run it once, after the repository is public:
#   tools/release/publish.sh <tag> [bundle]
#   ebpfos-x86_64.tar.gz        the release bundle (the name `ebpfos fetch` and the README download use)
#   ebpfos-image-x86_64.tar.gz  the kernel images alone: aot.bzImage, native.bzImage, native.btf,
#                               the resolved kernel configuration, LICENSE and initramfs.cpio.gz, the
#                               initramfs for a plain QEMU boot (cut from the bundle)
#   ebpfos-source.tar.gz        corresponding source: this repository at HEAD, the kernel tree at the
#                               pinned commit (kernel/), and the resolved kernel configuration
# Each asset must stay below the GitHub limit of 2 GiB per file.
set -eu
tag=${1:?usage: publish.sh <tag> [bundle]}
bundle=${2:-/workspaces/store/releases/ebpfos-x86_64.tar.gz}
[ "$(basename "$bundle")" = ebpfos-x86_64.tar.gz ] || { echo "bundle file must be named ebpfos-x86_64.tar.gz" >&2; exit 1; }
[ -f "$bundle" ] || { echo "missing bundle $bundle" >&2; exit 1; }
root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d "${TMPDIR:-/var/tmp}/ebpfos-release.XXXXXX")
trap 'rm -rf "$work"' EXIT
config=$root/configs/isolation-kernel.config

# Image kit: members of the bundle plus the configuration they were built with, and an initramfs
# of the busybox from the bundle's root file system with tools/release/initramfs-init as /init.
mkdir "$work/image" "$work/rootfs" "$work/initramfs"
tar -xzf "$bundle" -C "$work/image" aot.bzImage native.bzImage native.btf LICENSE
tar -xzf "$bundle" -C "$work/rootfs" rootfs.tar.gz
tar -xzf "$work/rootfs/rootfs.tar.gz" -C "$work/initramfs" ./bin/busybox
cp "$root/tools/release/initramfs-init" "$work/initramfs/init"
(cd "$work/initramfs" && find . | cpio -o -H newc -R 0:0 --quiet | gzip -9) > "$work/image/initramfs.cpio.gz"
cp "$config" "$work/image/kernel.config"
tar -czf "$work/ebpfos-image-x86_64.tar.gz" -C "$work/image" .

# Source: committed files of this repository, the pinned kernel tree, the resolved configuration.
pin=$(git -C "$root" rev-parse HEAD:kernel)
mkdir "$work/source"
git -C "$root" archive --prefix=ebpfos/ HEAD | tar -x -C "$work/source"
git -C "$root/kernel" archive --prefix=ebpfos/kernel/ "$pin" | tar -x -C "$work/source"
tar -czf "$work/ebpfos-source.tar.gz" -C "$work/source" ebpfos

for asset in "$bundle" "$work/ebpfos-image-x86_64.tar.gz" "$work/ebpfos-source.tar.gz"; do
  size=$(wc -c < "$asset")
  [ "$size" -lt 2147483648 ] || { echo "$asset is $size bytes, over the 2 GiB asset limit" >&2; exit 1; }
done
gh release create "$tag" "$bundle" "$work/ebpfos-image-x86_64.tar.gz" "$work/ebpfos-source.tar.gz" \
  --repo eunomia-bpf/ebpfos --title "$tag" --notes-file "$root/tools/release/RELEASE-NOTES.md"
