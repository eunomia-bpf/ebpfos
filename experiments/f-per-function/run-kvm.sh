#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
run=${1:?result directory required}
image=${2:?kernel image required}
mkdir -p "$run/rootfs/bin" "$run/rootfs/proc" "$run/rootfs/sys" "$run/rootfs/dev" "$run/rootfs/objects" "$run/rootfs/fields"
if [ -n "${F_LIBBPF_STATIC:-}" ]; then
  gcc -O2 -Wall -I "$root/kernel/tools/include/uapi" -I "$root/kernel/tools/lib" -o "$run/rootfs/f-load" \
    "$root/experiments/f-per-function/load.c" "$F_LIBBPF_STATIC" -lelf -lz -lzstd
else
  gcc -O2 -Wall -I "$root/kernel/tools/include/uapi" -I "$root/kernel/tools/lib" -o "$run/rootfs/f-load" \
    "$root/experiments/f-per-function/load.c" -l:libbpf.so.1 -lelf -lz
fi
gcc -O2 -static -o "$run/rootfs/f-exit" "$root/experiments/e1-carrier/exit.c"
if [ "${F_USE_L1:-0}" = 1 ]; then
  : > "$run/rootfs/component_mode"
fi
if [ "${F_DUAL_ENTRY:-0}" = 1 ]; then
  : > "$run/rootfs/dual_entry"
fi
if [ "${F_LIBBPF_DEBUG:-1}" = 0 ]; then
  : > "$run/rootfs/quiet_libbpf"
else
  rm -f "$run/rootfs/quiet_libbpf"
fi
if [ -n "${F_CASE_TIMEOUT:-}" ]; then
  printf '%s\n' "$F_CASE_TIMEOUT" > "$run/rootfs/case_timeout"
fi
cp /usr/bin/busybox "$run/rootfs/bin/busybox"
ln -sf busybox "$run/rootfs/bin/sh"
ldd "$run/rootfs/f-load" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$run/rootfs$(dirname "$lib")"
  cp -L "$lib" "$run/rootfs$lib"
done
python3 - "$run" <<'PY'
import json
import pathlib
import shutil
import sys
run = pathlib.Path(sys.argv[1])
with (run / "rootfs/cases").open("w") as manifest:
    for case in json.loads((run / "cases.json").read_text()):
        if not case["object"]:
            continue
        key = f'{case["unit"]}__{case["function"]}__{case["mode"]}'
        shutil.copyfile(case["object"], run / "rootfs/objects" / (key + ".o"))
        if case.get("fields"):
            shutil.copyfile(case["fields"], run / "rootfs/fields" / (key + ".tsv"))
        manifest.write(key + "\n")
PY
cat > "$run/rootfs/init" <<'INIT'
#!/bin/sh
export PATH=/bin:/usr/bin
export E1_LOG_LEVEL=2
if [ -f /quiet_libbpf ]; then
  export E1_LIBBPF_DEBUG=0
fi
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
printf 'F_GUEST_BEGIN\n'
/bin/busybox uname -a
if [ -f /component_mode ]; then
  export E1_COMPONENT=1
fi
if [ -f /dual_entry ]; then
  export E1_DUAL_ENTRY=1
fi
for key in $(/bin/busybox cat /cases); do
  printf 'F_CASE_BEGIN %s\n' "$key"
  if [ -f "/fields/$key.tsv" ]; then
    export E1_FIELD_DECLS="/fields/$key.tsv"
  else
    unset E1_FIELD_DECLS
  fi
  if [ -f /case_timeout ]; then
    /bin/busybox timeout -s KILL "$(/bin/busybox cat /case_timeout)" /f-load "/objects/$key.o"
  else
    /f-load "/objects/$key.o"
  fi
  printf 'F_CASE_RC %s %s\n' "$key" "$?"
  printf 'F_CASE_END %s\n' "$key"
done
printf 'F_GUEST_END\n'
/bin/busybox sleep 3
/f-exit
INIT
chmod +x "$run/rootfs/init"
test -e "$run/rootfs/dev/console" || mknod "$run/rootfs/dev/console" c 5 1
test -e "$run/rootfs/dev/null" || mknod "$run/rootfs/dev/null" c 1 3
(cd "$run/rootfs" && find . -print | cpio -o -H newc 2> "$run/cpio.log" | gzip -1 > "$run/initramfs.cpio.gz")
sha256sum "$image" > "$run/kernel-image.sha256"
git -C "$root/kernel" rev-parse HEAD > "$run/kernel-head.txt"
set +e
timeout 600 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3072 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 -kernel "$image" \
  -initrd "$run/initramfs.cpio.gz" -append 'console=ttyS0 init=/init panic=-1' \
  -nographic -no-reboot > "$run/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit-code.txt"
test "$rc" -eq 1
grep -q '^F_GUEST_END' "$run/guest.log"
