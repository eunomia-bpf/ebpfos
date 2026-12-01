exec 2>/output/controller.stderr
set -e
# A retained whole loaded version holds one program descriptor per loaded
# program (1,023 for the full loop package), and image-link restores the fd
# limit it inherited before it execs that holder. Raise it here, in the script
# that starts image-link, so the limit the holder inherits is the raised one.
# Order matters, and "soft first" is wrong. A guest starts at
# RLIMIT_NOFILE = INR_OPEN_CUR 1024 soft / INR_OPEN_MAX 4096 hard
# (kernel/include/uapi/linux/fs.h), so `ulimit -Sn 65535` is above the
# current hard limit, fails EINVAL, and `set -e` turns that into a dead init
# (job 1678: `sh: error setting limit: Invalid argument`, launch.rc 1, empty
# run/). Raise the hard limit first, then the soft one; repeat, because a
# raised hard limit only lifts the soft one's ceiling. Each step is tolerant
# so a kernel cap that refuses the hard limit still leaves the script running
# at whatever the kernel grants; the load then fails on its own if that is
# too low, which is a real result rather than a dead init.
ulimit -Hn 65535 || :
ulimit -Sn 65535 || :
ulimit -Hn 65535 || :
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin
export LUA_PATH="/usr/local/share/lua/5.1/?.lua"
for app in mkdir chown cat cp grep seq sleep dmesg su uname; do
  if ! command -v "$app" >/dev/null 2>&1; then /bin/busybox ln -s busybox "/bin/$app"; fi
done
if [ ! -e /bin/sh ]; then /bin/busybox ln -s busybox /bin/sh; fi
uname -a > /output/uname
/bin/busybox mkdir -p /tmp /dev/shm
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox mount -t tmpfs none /dev/shm
/bin/busybox chmod 1777 /tmp /dev/shm
mkdir -p /etc
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group
/bin/busybox ip link set lo up

set -eu
python3 /workspace/probe.py original
/usr/local/bin/image-link --result /output/publication.json --jit-metadata /usr/share/ebpfos/examples/bbr-local-port/package/image.tsv -- python3 -m tools.eval.composition.controller --library /usr/share/ebpfos/libcomponent.so --bpftool /usr/local/bin/bpftool --retained-version bbr-local-port --retention-result /output/retention.json --retained-command python3 /workspace/probe.py published
python3 /workspace/probe.py rollback
python3 - <<'VERIFY'
import json
from pathlib import Path
out=Path('/output');rows=[json.loads((out/(p+'.json')).read_text()) for p in ['original','published','rollback']]
assert rows[1]['algorithms']['8080']=='bbr'
assert rows[1]['algorithms']['8081']==rows[0]['algorithms']['8081']
assert rows[2]['algorithms']==rows[0]['algorithms']
pub=json.loads((out/'publication.json').read_text())
assert pub['returncode']==pub['publication_error']==pub['restoration_error']==0
assert pub['linked_entries']==pub['restored_entries']>0
result=dict(observations=rows,publication=pub,isolation_is_verification=False)
(out/'result.json').write_text(json.dumps(result)+'\n');print(json.dumps(result))
VERIFY
