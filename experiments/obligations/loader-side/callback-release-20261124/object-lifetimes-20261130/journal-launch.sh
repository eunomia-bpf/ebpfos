/bin/busybox cat /proc/meminfo > /output/meminfo-before-apps
( echo 1 > /proc/sys/kernel/bpf_stats_enabled ) 2>/output/bpf-stats-enable.stderr
echo $? > /output/bpf-stats-enable.rc
PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /measure-observations.py --guest-bpf-stats --definitions /definition-programs.json --stop-file /output/program-counts-stop > /output/program-counts.jsonl 2>/output/program-counts.stderr &
stats_pid=$!
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo CASE_APPLICATIONS_START > /dev/console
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

bb=/bin/busybox
for path in /sys/class/net/*; do
 nic=${path##*/}; mac=$($bb cat "$path/address")
 case "$mac" in
 52:54:00:71:00:01) $bb ifconfig "$nic" 10.71.0.15 netmask 255.255.255.0 up; echo "$nic" > /output/selected-interface ;;
 52:54:00:72:00:01) $bb ifconfig "$nic" 10.72.0.15 netmask 255.255.255.0 up; echo "$nic" > /output/peer-interface ;;
 esac
done
snapshot() {
 for file in /tmp/nginx/nginx.pid /tmp/nginx-selected/nginx.pid /tmp/nginx-peer/nginx.pid /tmp/redis/server.pid; do
  [ -r "$file" ] || continue
  pid=$($bb cat "$file")
  echo "$file $pid" >> /output/server-processes-$1
  $bb cat /proc/$pid/stat >> /output/server-processes-$1
  $bb cat /proc/$pid/cgroup >> /output/server-cgroups-$1
  for child in $($bb cat /proc/$pid/task/$pid/children); do $bb cat /proc/$child/stat >> /output/server-processes-$1; done
 done
 for side in selected peer; do
  nic=$($bb cat /output/$side-interface)
  $bb readlink -f /sys/class/net/$nic/device > /output/$side-device-$1
  $bb readlink -f /sys/class/net/$nic/device/driver > /output/$side-driver-$1
  for counter in rx_packets tx_packets rx_dropped tx_dropped rx_errors tx_errors; do
   echo "$counter $($bb cat /sys/class/net/$nic/statistics/$counter)" >> /output/$side-counters-$1
  done
 done
}
mkdir -p /tmp/nginx/html /tmp/nginx/logs /tmp/redis
$bb mount -t ext4 /dev/vda /tmp/nginx/html
$bb dd if=/dev/zero bs=4096 count=1 2>/dev/null | $bb tr '\000' x > /tmp/nginx/html/index.html
cat > /tmp/nginx/nginx.conf <<'CONF'
user root;
worker_processes 4;
pid /tmp/nginx/nginx.pid;
error_log /tmp/nginx/logs/error.log warn;
events { worker_connections 1024; }
http { access_log off; keepalive_timeout 3600; keepalive_requests 100000000;
server { listen 8080; add_header X-CS2-Connection $connection always;
location / { root /tmp/nginx/html; } } }
CONF
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf
$bb mkdir -p /tmp/nginx/html/redis
redis-server --bind 0.0.0.0 --protected-mode no --port 6379 --save '' --appendonly yes --appendfsync everysec --auto-aof-rewrite-min-size 8mb --auto-aof-rewrite-percentage 50 --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/nginx/html/redis --io-threads 4 --io-threads-do-reads yes
for attempt in $(seq 1 100); do
 if redis-cli ping > /output/redis-ready 2>/output/redis-ready.stderr; then break; fi
 sleep .05
done
grep -qx PONG /output/redis-ready
redis-cli INFO persistence > /output/redis-persistence-before
snapshot before
for knob in busy_poll busy_read; do
 [ ! -r /proc/sys/net/core/$knob ] || echo "$knob $($bb cat /proc/sys/net/core/$knob)" >> /output/busy-poll-defaults
done
$bb stty -F /dev/ttyS0 -echo
bb=/bin/busybox
$bb mkdir -p /data /guestroot /tmp/compile-upper /tmp/compile-work
$bb mount -t ext4 /dev/vdb /data
$bb mount --bind /data /guestroot
$bb mount --bind /proc /guestroot/proc
$bb mount --bind /dev /guestroot/dev
$bb mkdir -p /guestroot/src/kernel-tools/scripts
$bb cp /bpf_doc.py /guestroot/src/kernel-tools/scripts/bpf_doc.py
$bb cp -r /kernel-tools/. /guestroot/src/kernel-tools/

for app in initdb pg_ctl pgbench; do command -v "$app"; done > /output/database.paths
pgbench --version > /output/database.version
/bin/busybox stat -c '%n %s' "$(command -v initdb)" "$(command -v pg_ctl)" "$(command -v pgbench)" "$(command -v postgres)" >> /output/application-files.txt
mkdir -p /data/pg/data /data/pg/socket
mkdir -p /etc
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
grep -q '^postgres:' /etc/passwd || echo 'postgres:x:1000:1000:postgres:/data/pg:/bin/sh' >> /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group
grep -q '^postgres:' /etc/group || echo 'postgres:x:1000:' >> /etc/group
chown -R postgres /data/pg
su -s /bin/sh -c 'initdb -L /usr/local/pgsql/share -D /data/pg/data --no-locale -A trust' postgres > /output/database-init.txt 2>&1
su -s /bin/sh -c 'pg_ctl -D /data/pg/data -l /data/pg/server.log -o "-k /data/pg/socket -h 127.0.0.1 -c shared_buffers=128MB" -w start' postgres > /output/database-start.txt 2>&1
pgbench -i -s1 -h /data/pg/socket -U postgres postgres > /output/database-prepare.txt 2>&1
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T5 -h /data/pg/socket -U postgres postgres > /output/database-warm.txt 2>&1
echo CS2_NETWORK_READY > /dev/console
(
while [ ! -f /output/host-load-active ] && [ ! -f /output/host-finished ]; do $bb sleep .05; done
round=1; rule=1
(/usr/bin/python3.12 /measure-observations.py --guest-loader-capture --moment before --output /output/capture/raw/native/20261130-ext4-native-release-journals/"$round-$rule" --transaction /output/tx-$round-$rule.json --capture-jit-program ext4_alloc_inode --capture-jit-program ext4_destroy_inode --capture-jit-program entry_alloc --capture-work-function retained_entry_release_work --capture-work-function retained_entry_retire_work --capture-release-trace-offset 72 --capture-callback-work-offset 728 --capture-callback-function-offset 752 --capture-callback-object-offsets '{"inode_number": -680, "inode_superblock": -704, "superblock_device": 16, "worker_journals": {"retained_entry_release_work": {"work_offset": 64, "fields": {"count": 376, "code_count": 328, "active": 380, "published": 388, "programs": 312, "code_programs": 320}}, "retained_entry_retire_work": {"work_offset": 152, "fields": {"count": 376, "code_count": 328, "active": 380, "published": 388, "programs": 312, "code_programs": 320}}}}'
) || :

/image-link --result /output/tx-1-1.json --jit-metadata /switch/image.tsv -- $bb sh -c 'trace_root=/sys/kernel/tracing
/bin/busybox mkdir -p "$trace_root"
if [ ! -e "$trace_root/tracing_on" ]; then
 /bin/busybox mount -t tracefs tracefs "$trace_root"
fi
/usr/bin/python3.12 /measure-observations.py --guest-loader-capture --moment live --output /output/capture/raw/native/20261130-ext4-native-release-journals/"$1-$2" --transaction /output/tx-$1-$2.json --capture-jit-program ext4_alloc_inode --capture-jit-program ext4_destroy_inode --capture-jit-program entry_alloc --capture-work-function retained_entry_release_work --capture-work-function retained_entry_retire_work --capture-release-trace-offset 72 --capture-callback-work-offset 728 --capture-callback-function-offset 752 --capture-callback-object-offsets '"'"'{"inode_number": -680, "inode_superblock": -704, "superblock_device": 16, "worker_journals": {"retained_entry_release_work": {"work_offset": 64, "fields": {"count": 376, "code_count": 328, "active": 380, "published": 388, "programs": 312, "code_programs": 320}}, "retained_entry_retire_work": {"work_offset": 152, "fields": {"count": 376, "code_count": 328, "active": 380, "published": 388, "programs": 312, "code_programs": 320}}}}'"'"'

exec /usr/bin/python3.12 /segment-control.py --entry-segments --library /libcomponent.so --marker /dev/console --segment-seconds 30.0 --switches 10 --ready-file /output/segment-ready --go-file /output/segment-workloads-ready --callback-witness' sh 1 1 > /output/link-1-1.log 2>&1 &
loader_pid=$!
(
 previous=''
 while kill -0 "$loader_pid" 2>/dev/null; do
  current=''
  for process in /proc/[0-9]*; do
   [ "$(/bin/busybox cat "$process/comm" 2>/dev/null)" = image-link ] || continue
   current="$current
$(/bin/busybox cat "$process/stat" 2>/dev/null)"
  done
  if [ "$current" != "$previous" ]; then
   /bin/busybox printf 'CS2_LOADER_STAT%s\n' "$current" > /dev/console
   previous=$current
  fi
  /bin/busybox sleep 5
 done
) &

monitor_pid=$!
$bb tail -n +1 -F /output/link-1-1.log > /dev/console &
tail_pid=$!
set +e
while [ ! -e /output/segment-ready ] && kill -0 "$loader_pid" 2>/dev/null; do $bb sleep .05; done
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T690 -r -l --log-prefix=/output/segment-pgbench -h /data/pg/socket -U postgres postgres > /output/database.txt 2>/output/database.stderr &
segment_pg_pid=$!
/usr/bin/python3.12 /segment-control.py --build-loop > /output/segment-build-loop.stdout 2>/output/segment-build-loop.stderr &
segment_build_pid=$!
$bb touch /output/segment-workloads-ready

wait "$loader_pid"
loader_rc=$?
echo "$loader_rc" > /output/segment-loader.rc


kill "$monitor_pid" "$tail_pid" 2>/dev/null
# The original image-link and segment controller have both exited.
if [ -e /output/callback-witness/ready.json ]; then
 echo "CS2_CALLBACK_POST_LOADER $(/bin/busybox cat /proc/uptime)" > /dev/console
 $bb touch /output/callback-witness/go
 while [ ! -e /output/callback-witness/done.json ]; do
  callback_pid=$(/usr/bin/python3.12 -c 'import json; print(json.load(open("/output/callback-witness/ready.json"))["pid"])')
  kill -0 "$callback_pid" 2>/dev/null || break
  $bb sleep .05
 done
fi
$bb touch /output/segment-workloads-stop
/usr/bin/python3.12 /measure-observations.py --guest-loader-capture --moment rollback --output /output/capture/raw/native/20261130-ext4-native-release-journals/"$round-$rule" --transaction /output/tx-$round-$rule.json --capture-jit-program ext4_alloc_inode --capture-jit-program ext4_destroy_inode --capture-jit-program entry_alloc --capture-work-function retained_entry_release_work --capture-work-function retained_entry_retire_work --capture-release-trace-offset 72 --capture-callback-work-offset 728 --capture-callback-function-offset 752 --capture-callback-object-offsets '{"inode_number": -680, "inode_superblock": -704, "superblock_device": 16, "worker_journals": {"retained_entry_release_work": {"work_offset": 64, "fields": {"count": 376, "code_count": 328, "active": 380, "published": 388, "programs": 312, "code_programs": 320}}, "retained_entry_retire_work": {"work_offset": 152, "fields": {"count": 376, "code_count": 328, "active": 380, "published": 388, "programs": 312, "code_programs": 320}}}}'
wait "$segment_build_pid"
echo $? > /output/segment-build-loop.rc
kill -INT "$segment_pg_pid"
wait "$segment_pg_pid"
echo $? > /output/segment-pgbench.rc
pg_amcheck --install-missing --heapallindexed --parent-check --jobs=4 -h /data/pg/socket -U postgres postgres > /output/segment-pg-check.txt 2>/output/segment-pg-check.stderr
echo $? > /output/segment-pg-check.rc
su -s /bin/sh -c 'pg_ctl -D /data/pg/data -m fast -w stop' postgres > /output/segment-pg-stop.txt 2>&1


snapshot rollback-1
$bb touch /output/upgrade-done
$bb printf '
CS2_UPGRADE_DONE
' > /dev/console
) &
upgrade_pid=$!

while :; do
 read command < /dev/ttyS0
 set -- $command
 case "$1" in
 CS2_WORKLOAD_START) $bb touch /output/host-load-active ;;
 CS2_NETWORK_FINISH) $bb touch /output/host-finished ;;
 CS2_MEASUREMENT_DONE) $bb touch /output/measurement-done ;;
 CS2_WITNESS_GO) $bb touch /output/witness-go-$2-$3 ;;
 CS2_WITNESS_RELEASE) $bb touch /output/witness-release-$2-$3 ;;
 esac
 [ ! -f /output/host-finished ] || [ ! -f /output/upgrade-done ] || break
done
redis-cli INFO persistence > /output/redis-persistence-after
wait "$upgrade_pid"
snapshot after
redis-cli info replication > /output/master-final-replication
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
redis-cli shutdown nosave
echo baseline-complete > /output/complete

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
