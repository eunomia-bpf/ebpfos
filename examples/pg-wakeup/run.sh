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

/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mountpoint -q /sys/fs/cgroup || /bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir -p /sys/fs/cgroup/postgres-point-read
echo 0 > /sys/fs/cgroup/postgres-point-read/cgroup.procs
for app in initdb pg_ctl pgbench; do command -v "$app"; done > /output/database.paths
pgbench --version > /output/database.version
/bin/busybox stat -c '%n %s' "$(command -v initdb)" "$(command -v pg_ctl)" "$(command -v pgbench)" "$(command -v postgres)" >> /output/application-files.txt
mkdir -p /tmp/pg/data /tmp/pg/socket
mkdir -p /etc
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
grep -q '^postgres:' /etc/passwd || echo 'postgres:x:1000:1000:postgres:/tmp/pg:/bin/sh' >> /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group
grep -q '^postgres:' /etc/group || echo 'postgres:x:1000:' >> /etc/group
chown -R postgres /tmp/pg
su -s /bin/sh -c 'initdb -L /usr/local/pgsql/share -D /tmp/pg/data --no-locale -A trust' postgres > /output/database-init.txt 2>&1
su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -l /tmp/pg/server.log -o "-k /tmp/pg/socket -h 127.0.0.1 -c shared_buffers=128MB" -w start' postgres > /output/database-start.txt 2>&1
echo 0 > /sys/fs/cgroup/cgroup.procs
pgbench -i -s1 -h 127.0.0.1 -U postgres postgres > /output/database-prepare.txt 2>&1

mkdir -p /sys/fs/bpf /output/native /output/component
/bin/busybox mountpoint -q /sys/fs/bpf || /bin/busybox mount -t bpf bpf /sys/fs/bpf
cat /sys/fs/cgroup/postgres-point-read/cgroup.procs > /output/postgres-server-pids
for pid in $(cat /output/postgres-server-pids); do cat /proc/$pid/cgroup; done > /output/postgres-server-cgroups
echo CASE_REALTIME_START > /dev/console
set +e
/bin/sh /workspace/native.sh
native_rc=$?
echo "$native_rc" > /output/native/launch.rc
python3 /workspace/run.py > /output/publication.stdout 2>/output/publication.stderr
component_rc=$?
echo "$component_rc" > /output/component/launch.rc
echo CASE_REALTIME_END > /dev/console
set -e
cat /tmp/pg/data/postmaster.pid > /output/postgres.pid
su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop' postgres > /output/database-stop.txt 2>&1
cp /tmp/pg/server.log /output/database-server.log


echo done > /output/done
dmesg > /output/dmesg

[ "$native_rc" = 0 ] && [ "$component_rc" = 0 ]
