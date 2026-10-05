#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?image required}")
run=$(realpath -m "${2:?raw result directory required}")
vmlinux=$(realpath "${3:?matching vmlinux required}")
build=$root/.build/lk-component-linker/cycle
fs=$build/rootfs
mkdir -p "$build" "$run"
exec 9> "$build/build.lock"
flock 9
if [ "$image" != "$build/image.bzImage" ]; then cp "$image" "$build/image.bzImage"; fi
image=$build/image.bzImage
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys"
"$root/.build/tools/s-bpftool/bpftool" btf dump file "$vmlinux" format c > "$build/vmlinux.h"
clang -target bpf -O2 -g -include "$build/vmlinux.h" -DLK_SIDE=0 -c "$root/experiments/lk-component-linker/cycle.bpf.c" -o "$fs/a.o"
clang -target bpf -O2 -g -include "$build/vmlinux.h" -DLK_SIDE=1 -c "$root/experiments/lk-component-linker/cycle.bpf.c" -o "$fs/b.o"
clang -target bpf -O2 -g -include "$build/vmlinux.h" -DLK_SIDE=1 -DLK_BUMP=9 -c "$root/experiments/lk-component-linker/cycle.bpf.c" -o "$fs/b-new.o"
clang -target bpf -O2 -g -include "$build/vmlinux.h" -DLK_CONTROLLER -c "$root/experiments/lk-component-linker/cycle.bpf.c" -o "$fs/caller.o"
cc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
  -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
  "$root/experiments/lk-component-linker/cycle-runner.c" \
  "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd -o "$fs/bin/runner"
# Resolve actual scalar BTF, then use the source-package matcher/SCC planner.
python3 - "$root" "$fs" "$run" <<'PY'
from pathlib import Path
import importlib.util, json, subprocess, sys
root, fs, run = map(Path, sys.argv[1:])
def module(name):
    spec = importlib.util.spec_from_file_location(name, root/'experiments/lk-component-linker'/f'{name}.py')
    obj = importlib.util.module_from_spec(spec); spec.loader.exec_module(obj); return obj
bridges, packages = module('import-bridges'), module('package-plan')
contracts=[]
for obj, symbol in [('a.o','lk_cycle_a'),('b.o','lk_cycle_b')]:
    raw = subprocess.check_output([str(root/'.build/tools/s-bpftool/bpftool'),'btf','dump','file',str(fs/obj),'format','raw'],text=True)
    ret,args=bridges.function_type(bridges.parse_btf(raw),symbol)
    contracts.append({'symbol':symbol,'btf':[{'prototype':ret+'('+','.join(args)+')','type_versions':{}}]})
paths=[]
for index in range(2):
    path=run/('package-'+str(index)); path.mkdir(exist_ok=True); paths.append(path)
    symbol=contracts[index]['symbol']
    (path/'entries.tsv').write_text('symbol\tentry\tpolicy\n'+symbol+'\tlk_cycle_entry\tglobal\n')
    (path/'interfaces.json').write_text(json.dumps({'exports':[contracts[index]],'imports':[contracts[1-index]]},indent=2)+'\n')
plan=packages.plan(paths)
assert len(plan['dependency_order'])==1 and plan['dependency_order'][0]['stubs_first']
(run/'bindings.json').write_text(json.dumps(plan,indent=2)+'\n')
print('LK_CYCLE_PLAN actual_scalar_BTF=matched scc_components=2 stubs_first=1')
PY
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
ldd "$fs/bin/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do mkdir -p "$fs$(dirname "$lib")"; cp -L "$lib" "$fs$lib"; done
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/bin/runner
echo "LK_GUEST_RC=$?"
while true; do /bin/busybox sleep 1; done
INIT
chmod +x "$fs/init"
test -e "$fs/dev/console" || mknod "$fs/dev/console" c 5 1
test -e "$fs/dev/null" || mknod "$fs/dev/null" c 1 3
(cd "$fs" && find . -print0 | cpio --null -o -H newc 2> "$run/cpio.log") |
  gzip -1 > "$build/initramfs.gz"
sha256sum "$image" > "$run/image.sha256"
clang --version > "$run/compiler.txt"
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 3G \
  -kernel "$image" -initrd "$build/initramfs.gz" -nographic -no-reboot \
  -append 'console=ttyS0 panic=-1 quiet init=/init' > "$run/console.log" 2>&1 &
guest=$!
trap 'kill "$guest" 2>/dev/null || true' EXIT HUP INT TERM
for second in $(seq 1 90); do
  if grep -q '^LK_GUEST_RC=' "$run/console.log"; then break; fi
  if ! kill -0 "$guest" 2>/dev/null; then break; fi
  sleep 1
done
kill "$guest" 2>/dev/null || true
wait "$guest" 2>/dev/null || true
trap - EXIT HUP INT TERM
python3 - "$fs" "$build/initramfs.gz" <<'PY'
from pathlib import Path
import shutil, sys
shutil.rmtree(Path(sys.argv[1]))
Path(sys.argv[2]).unlink()
PY
grep -q '^LK_CPUS 4' "$run/console.log"
grep -q '^LK_CYCLE_PASS' "$run/console.log"
grep -q '^LK_GUEST_RC=0' "$run/console.log"
echo "LK_CYCLE_KVM_PASS $run"
