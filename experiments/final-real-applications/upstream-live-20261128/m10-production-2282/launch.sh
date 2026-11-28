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
redis-server --bind 0.0.0.0 --protected-mode no --port 6379 --save '' --appendonly no --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/redis --io-threads 4 --io-threads-do-reads yes
for attempt in $(seq 1 100); do
 if redis-cli ping > /output/redis-ready 2>/output/redis-ready.stderr; then break; fi
 sleep .05
done
grep -qx PONG /output/redis-ready
snapshot before
for knob in busy_poll busy_read; do
 [ ! -r /proc/sys/net/core/$knob ] || echo "$knob $($bb cat /proc/sys/net/core/$knob)" >> /output/busy-poll-defaults
done
$bb stty -F /dev/ttyS0 -echo
(
while [ ! -f /output/host-load-active ]; do /bin/busybox sleep .05; done
trap 'rc=$?; echo $rc > /output/m10-controller.rc; /bin/busybox touch /output/upgrade-done; echo CS2_UPGRADE_DONE > /dev/console' EXIT
exec 2>/output/m10-controller.stderr
$bb cat /proc/meminfo > /output/m10-meminfo-0
set -eu
bb=/bin/busybox
say() { $bb printf 'COMPOSE_SETUP %s\n' "$1" > /dev/ttyS0 2>/dev/null || :; }
$bb ln -s busybox /bin/sh || :
$bb stty -F /dev/ttyS0 raw -echo || :
$bb mkdir -p /data /sys/fs/cgroup /output
say mounted-root
$bb mount -t ext4 /dev/vda /data
say disk-mounted
$bb ifconfig lo 127.0.0.1 up
say loopback-up
if $bb mount -t cgroup2 none /sys/fs/cgroup 2> /output/cgroup.stderr; then
 echo 0 > /output/cgroup.rc
else
 echo 1 > /output/cgroup.rc
fi
say cgroup-$($bb cat /output/cgroup.rc)
$bb mkdir -p /sys/fs/cgroup/left /sys/fs/cgroup/right
# A neutral listener in the controller's own cgroup (the root scope), outside
# both application scopes: each application opens a fresh connection to it from
# inside its own cgroup, so the connect runs under that scope's composition
# while the peer belongs to neither (KOPS, 2026-11-13: a client talking only
# to its own peer may never reach the connect path being specialised).
# -ll, not -l: plain -l exits after one connection, so the port would be
# unbound between iterations and connects from the applications would fail
# (busybox nc documents -ll as the persistent server form).
$bb sh -c 'while [ ! -f /stop-neither ]; do $bb nc -ll -p 5002 > /dev/null; done' &
say neutral-listener
$bb uname -a > /output/uname
$bb cat /proc/kallsyms > /output/kallsyms
$bb sh /start.sh /sys/fs/cgroup/left /bin/busybox sh /workload.sh /data/left \
 /left.rounds /left.stream 5000 /stop-left > /output/left.out 2> /output/left.err &
left=$!
$bb sh /start.sh /sys/fs/cgroup/right /bin/busybox sh /workload.sh /data/right \
 /right.rounds /right.stream 5001 /stop-right > /output/right.out 2> /output/right.err &
right=$!
echo "$left $right" > /output/application.pids
say workloads-started
attempt=0
while [ $attempt -lt 300 ]; do
 if [ -s /left.rounds ] && [ -s /right.rounds ] &&
    [ "$($bb cat /left.rounds)" != 0 ] && [ "$($bb cat /right.rounds)" != 0 ]; then
  break
 fi
 $bb usleep 100000
 attempt=$((attempt + 1))
done
echo "$attempt" > /output/startup-ticks
say progressing-$($bb cat /left.rounds)-$($bb cat /right.rounds)
for side in changed image; do
 : > "/$side/image.tsv"
 for index in 0 1 2 3; do
  [ -f "/$side/$index/image.tsv" ] || continue
  $bb sed "s|^|$index/|" "/$side/$index/image.tsv" >> "/$side/image.tsv"
 done
done
say packages-merged
$bb sh /snap.sh both-before
set +e
$bb cat /proc/meminfo > /output/m10-meminfo-0
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-0 2>&1 &
$bb sh /w.sh plain-0 0 0 64
echo $? > /output/plain-0.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 0 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-0 3 > /output/state-defer-left-c0-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 1 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-0 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-0 0 1 0 > /output/left-c0-0.loader.log 2> /output/left-c0-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-0.rc
/compose-state switch after > /output/switch-after-left-c0-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-0 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-0
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-0 "$($bb cat /output/left-c0-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 1 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-0 3 > /output/state-defer-right-c0-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 2 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-0 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-0 0 1 1 > /output/right-c0-0.loader.log 2> /output/right-c0-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-0.rc
/compose-state switch after > /output/switch-after-right-c0-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-0 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-0
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-0 "$($bb cat /output/right-c0-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 2 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-0 3 > /output/state-defer-left-c1-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 3 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-0 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-0 0 1 2 > /output/left-c1-0.loader.log 2> /output/left-c1-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-0.rc
/compose-state switch after > /output/switch-after-left-c1-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-0 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-0
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-0 "$($bb cat /output/left-c1-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 3 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-0 3 > /output/state-defer-right-c1-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 4 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-0 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-0 0 1 3 > /output/right-c1-0.loader.log 2> /output/right-c1-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-0.rc
/compose-state switch after > /output/switch-after-right-c1-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-0 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-0
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-0 "$($bb cat /output/right-c1-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 4 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-0 3 > /output/state-defer-left-c2-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 5 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-0 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-0 0 1 4 > /output/left-c2-0.loader.log 2> /output/left-c2-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-0.rc
/compose-state switch after > /output/switch-after-left-c2-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-0 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-0
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-0 "$($bb cat /output/left-c2-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 5 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-0 3 > /output/state-defer-right-c2-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 6 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-0 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-0 0 1 5 > /output/right-c2-0.loader.log 2> /output/right-c2-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-0.rc
/compose-state switch after > /output/switch-after-right-c2-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-0 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-0
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-0 "$($bb cat /output/right-c2-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 6 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-0 3 > /output/state-defer-left-c3-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 7 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-0 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-0 0 1 6 > /output/left-c3-0.loader.log 2> /output/left-c3-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-0.rc
/compose-state switch after > /output/switch-after-left-c3-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-0 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-0
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-0 "$($bb cat /output/left-c3-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 7 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-0 3 > /output/state-defer-right-c3-0 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-0 2>&1 &
$bb printf "CS2_SWITCH update_begin 8 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-0 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-0.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-0 0 1 7 > /output/right-c3-0.loader.log 2> /output/right-c3-0.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-0.rc
/compose-state switch after > /output/switch-after-right-c3-0 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-0 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-0
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-0 "$($bb cat /output/right-c3-0.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-0
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-0.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-0 2>&1 || :
$bb printf "CS2_SWITCH update_end 8 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-1 2>&1 &
$bb sh /w.sh plain-1 0 0 65
echo $? > /output/plain-1.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 1 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-1 3 > /output/state-defer-left-c0-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 9 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-1 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-1 0 1 8 > /output/left-c0-1.loader.log 2> /output/left-c0-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-1.rc
/compose-state switch after > /output/switch-after-left-c0-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-1 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-1
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-1 "$($bb cat /output/left-c0-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 9 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-1 3 > /output/state-defer-right-c0-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 10 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-1 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-1 0 1 9 > /output/right-c0-1.loader.log 2> /output/right-c0-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-1.rc
/compose-state switch after > /output/switch-after-right-c0-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-1 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-1
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-1 "$($bb cat /output/right-c0-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 10 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-10
$bb cat /proc/meminfo > /output/m10-meminfo-10
/compose-state defer /output/deferred-left-c1-1 3 > /output/state-defer-left-c1-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 11 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-1 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-1 0 1 10 > /output/left-c1-1.loader.log 2> /output/left-c1-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-1.rc
/compose-state switch after > /output/switch-after-left-c1-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-1 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-1
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-1 "$($bb cat /output/left-c1-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 11 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-1 3 > /output/state-defer-right-c1-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 12 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-1 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-1 0 1 11 > /output/right-c1-1.loader.log 2> /output/right-c1-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-1.rc
/compose-state switch after > /output/switch-after-right-c1-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-1 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-1
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-1 "$($bb cat /output/right-c1-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 12 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-1 3 > /output/state-defer-left-c2-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 13 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-1 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-1 0 1 12 > /output/left-c2-1.loader.log 2> /output/left-c2-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-1.rc
/compose-state switch after > /output/switch-after-left-c2-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-1 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-1
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-1 "$($bb cat /output/left-c2-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 13 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-1 3 > /output/state-defer-right-c2-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 14 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-1 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-1 0 1 13 > /output/right-c2-1.loader.log 2> /output/right-c2-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-1.rc
/compose-state switch after > /output/switch-after-right-c2-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-1 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-1
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-1 "$($bb cat /output/right-c2-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 14 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-1 3 > /output/state-defer-left-c3-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 15 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-1 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-1 0 1 14 > /output/left-c3-1.loader.log 2> /output/left-c3-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-1.rc
/compose-state switch after > /output/switch-after-left-c3-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-1 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-1
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-1 "$($bb cat /output/left-c3-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 15 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-1 3 > /output/state-defer-right-c3-1 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-1 2>&1 &
$bb printf "CS2_SWITCH update_begin 16 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-1 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-1.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-1 0 1 15 > /output/right-c3-1.loader.log 2> /output/right-c3-1.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-1.rc
/compose-state switch after > /output/switch-after-right-c3-1 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-1 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-1
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-1 "$($bb cat /output/right-c3-1.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-1
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-1.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-1 2>&1 || :
$bb printf "CS2_SWITCH update_end 16 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-2 2>&1 &
$bb sh /w.sh plain-2 0 0 66
echo $? > /output/plain-2.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 2 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-2 3 > /output/state-defer-left-c0-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 17 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-2 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-2 0 1 16 > /output/left-c0-2.loader.log 2> /output/left-c0-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-2.rc
/compose-state switch after > /output/switch-after-left-c0-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-2 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-2
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-2 "$($bb cat /output/left-c0-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 17 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-2 3 > /output/state-defer-right-c0-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 18 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-2 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-2 0 1 17 > /output/right-c0-2.loader.log 2> /output/right-c0-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-2.rc
/compose-state switch after > /output/switch-after-right-c0-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-2 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-2
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-2 "$($bb cat /output/right-c0-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 18 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-2 3 > /output/state-defer-left-c1-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 19 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-2 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-2 0 1 18 > /output/left-c1-2.loader.log 2> /output/left-c1-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-2.rc
/compose-state switch after > /output/switch-after-left-c1-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-2 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-2
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-2 "$($bb cat /output/left-c1-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 19 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-2 3 > /output/state-defer-right-c1-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 20 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-2 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-2 0 1 19 > /output/right-c1-2.loader.log 2> /output/right-c1-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-2.rc
/compose-state switch after > /output/switch-after-right-c1-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-2 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-2
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-2 "$($bb cat /output/right-c1-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 20 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-20
$bb cat /proc/meminfo > /output/m10-meminfo-20
/compose-state defer /output/deferred-left-c2-2 3 > /output/state-defer-left-c2-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 21 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-2 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-2 0 1 20 > /output/left-c2-2.loader.log 2> /output/left-c2-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-2.rc
/compose-state switch after > /output/switch-after-left-c2-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-2 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-2
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-2 "$($bb cat /output/left-c2-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 21 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-2 3 > /output/state-defer-right-c2-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 22 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-2 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-2 0 1 21 > /output/right-c2-2.loader.log 2> /output/right-c2-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-2.rc
/compose-state switch after > /output/switch-after-right-c2-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-2 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-2
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-2 "$($bb cat /output/right-c2-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 22 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-2 3 > /output/state-defer-left-c3-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 23 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-2 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-2 0 1 22 > /output/left-c3-2.loader.log 2> /output/left-c3-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-2.rc
/compose-state switch after > /output/switch-after-left-c3-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-2 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-2
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-2 "$($bb cat /output/left-c3-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 23 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-2 3 > /output/state-defer-right-c3-2 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-2 2>&1 &
$bb printf "CS2_SWITCH update_begin 24 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-2 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-2.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-2 0 1 23 > /output/right-c3-2.loader.log 2> /output/right-c3-2.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-2.rc
/compose-state switch after > /output/switch-after-right-c3-2 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-2 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-2
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-2 "$($bb cat /output/right-c3-2.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-2
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-2.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-2 2>&1 || :
$bb printf "CS2_SWITCH update_end 24 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-3 2>&1 &
$bb sh /w.sh plain-3 0 0 67
echo $? > /output/plain-3.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 3 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-3 3 > /output/state-defer-left-c0-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 25 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-3 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-3 0 1 24 > /output/left-c0-3.loader.log 2> /output/left-c0-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-3.rc
/compose-state switch after > /output/switch-after-left-c0-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-3 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-3
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-3 "$($bb cat /output/left-c0-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 25 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-3 3 > /output/state-defer-right-c0-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 26 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-3 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-3 0 1 25 > /output/right-c0-3.loader.log 2> /output/right-c0-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-3.rc
/compose-state switch after > /output/switch-after-right-c0-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-3 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-3
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-3 "$($bb cat /output/right-c0-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 26 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-3 3 > /output/state-defer-left-c1-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 27 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-3 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-3 0 1 26 > /output/left-c1-3.loader.log 2> /output/left-c1-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-3.rc
/compose-state switch after > /output/switch-after-left-c1-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-3 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-3
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-3 "$($bb cat /output/left-c1-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 27 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-3 3 > /output/state-defer-right-c1-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 28 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-3 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-3 0 1 27 > /output/right-c1-3.loader.log 2> /output/right-c1-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-3.rc
/compose-state switch after > /output/switch-after-right-c1-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-3 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-3
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-3 "$($bb cat /output/right-c1-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 28 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-3 3 > /output/state-defer-left-c2-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 29 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-3 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-3 0 1 28 > /output/left-c2-3.loader.log 2> /output/left-c2-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-3.rc
/compose-state switch after > /output/switch-after-left-c2-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-3 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-3
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-3 "$($bb cat /output/left-c2-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 29 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-3 3 > /output/state-defer-right-c2-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 30 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-3 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-3 0 1 29 > /output/right-c2-3.loader.log 2> /output/right-c2-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-3.rc
/compose-state switch after > /output/switch-after-right-c2-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-3 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-3
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-3 "$($bb cat /output/right-c2-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 30 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-30
$bb cat /proc/meminfo > /output/m10-meminfo-30
/compose-state defer /output/deferred-left-c3-3 3 > /output/state-defer-left-c3-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 31 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-3 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-3 0 1 30 > /output/left-c3-3.loader.log 2> /output/left-c3-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-3.rc
/compose-state switch after > /output/switch-after-left-c3-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-3 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-3
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-3 "$($bb cat /output/left-c3-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 31 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-3 3 > /output/state-defer-right-c3-3 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-3 2>&1 &
$bb printf "CS2_SWITCH update_begin 32 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-3 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-3.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-3 0 1 31 > /output/right-c3-3.loader.log 2> /output/right-c3-3.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-3.rc
/compose-state switch after > /output/switch-after-right-c3-3 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-3 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-3
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-3 "$($bb cat /output/right-c3-3.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-3
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-3.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-3 2>&1 || :
$bb printf "CS2_SWITCH update_end 32 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-4 2>&1 &
$bb sh /w.sh plain-4 0 0 68
echo $? > /output/plain-4.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 4 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-4 3 > /output/state-defer-left-c0-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 33 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-4 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-4 0 1 32 > /output/left-c0-4.loader.log 2> /output/left-c0-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-4.rc
/compose-state switch after > /output/switch-after-left-c0-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-4 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-4
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-4 "$($bb cat /output/left-c0-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 33 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-4 3 > /output/state-defer-right-c0-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 34 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-4 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-4 0 1 33 > /output/right-c0-4.loader.log 2> /output/right-c0-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-4.rc
/compose-state switch after > /output/switch-after-right-c0-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-4 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-4
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-4 "$($bb cat /output/right-c0-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 34 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-4 3 > /output/state-defer-left-c1-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 35 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-4 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-4 0 1 34 > /output/left-c1-4.loader.log 2> /output/left-c1-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-4.rc
/compose-state switch after > /output/switch-after-left-c1-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-4 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-4
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-4 "$($bb cat /output/left-c1-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 35 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-4 3 > /output/state-defer-right-c1-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 36 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-4 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-4 0 1 35 > /output/right-c1-4.loader.log 2> /output/right-c1-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-4.rc
/compose-state switch after > /output/switch-after-right-c1-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-4 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-4
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-4 "$($bb cat /output/right-c1-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 36 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-4 3 > /output/state-defer-left-c2-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 37 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-4 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-4 0 1 36 > /output/left-c2-4.loader.log 2> /output/left-c2-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-4.rc
/compose-state switch after > /output/switch-after-left-c2-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-4 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-4
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-4 "$($bb cat /output/left-c2-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 37 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-4 3 > /output/state-defer-right-c2-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 38 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-4 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-4 0 1 37 > /output/right-c2-4.loader.log 2> /output/right-c2-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-4.rc
/compose-state switch after > /output/switch-after-right-c2-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-4 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-4
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-4 "$($bb cat /output/right-c2-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 38 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-4 3 > /output/state-defer-left-c3-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 39 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-4 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-4 0 1 38 > /output/left-c3-4.loader.log 2> /output/left-c3-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-4.rc
/compose-state switch after > /output/switch-after-left-c3-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-4 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-4
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-4 "$($bb cat /output/left-c3-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 39 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-4 3 > /output/state-defer-right-c3-4 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-4 2>&1 &
$bb printf "CS2_SWITCH update_begin 40 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-4 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-4.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-4 0 1 39 > /output/right-c3-4.loader.log 2> /output/right-c3-4.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-4.rc
/compose-state switch after > /output/switch-after-right-c3-4 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-4 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-4
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-4 "$($bb cat /output/right-c3-4.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-4
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-4.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-4 2>&1 || :
$bb printf "CS2_SWITCH update_end 40 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-40
$bb cat /proc/meminfo > /output/m10-meminfo-40
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-5 2>&1 &
$bb sh /w.sh plain-5 0 0 69
echo $? > /output/plain-5.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 5 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-5 3 > /output/state-defer-left-c0-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 41 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-5 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-5 0 1 40 > /output/left-c0-5.loader.log 2> /output/left-c0-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-5.rc
/compose-state switch after > /output/switch-after-left-c0-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-5 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-5
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-5 "$($bb cat /output/left-c0-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 41 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-5 3 > /output/state-defer-right-c0-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 42 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-5 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-5 0 1 41 > /output/right-c0-5.loader.log 2> /output/right-c0-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-5.rc
/compose-state switch after > /output/switch-after-right-c0-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-5 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-5
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-5 "$($bb cat /output/right-c0-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 42 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-5 3 > /output/state-defer-left-c1-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 43 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-5 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-5 0 1 42 > /output/left-c1-5.loader.log 2> /output/left-c1-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-5.rc
/compose-state switch after > /output/switch-after-left-c1-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-5 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-5
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-5 "$($bb cat /output/left-c1-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 43 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-5 3 > /output/state-defer-right-c1-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 44 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-5 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-5 0 1 43 > /output/right-c1-5.loader.log 2> /output/right-c1-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-5.rc
/compose-state switch after > /output/switch-after-right-c1-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-5 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-5
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-5 "$($bb cat /output/right-c1-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 44 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-5 3 > /output/state-defer-left-c2-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 45 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-5 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-5 0 1 44 > /output/left-c2-5.loader.log 2> /output/left-c2-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-5.rc
/compose-state switch after > /output/switch-after-left-c2-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-5 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-5
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-5 "$($bb cat /output/left-c2-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 45 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-5 3 > /output/state-defer-right-c2-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 46 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-5 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-5 0 1 45 > /output/right-c2-5.loader.log 2> /output/right-c2-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-5.rc
/compose-state switch after > /output/switch-after-right-c2-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-5 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-5
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-5 "$($bb cat /output/right-c2-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 46 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-5 3 > /output/state-defer-left-c3-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 47 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-5 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-5 0 1 46 > /output/left-c3-5.loader.log 2> /output/left-c3-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-5.rc
/compose-state switch after > /output/switch-after-left-c3-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-5 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-5
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-5 "$($bb cat /output/left-c3-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 47 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-5 3 > /output/state-defer-right-c3-5 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-5 2>&1 &
$bb printf "CS2_SWITCH update_begin 48 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-5 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-5.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-5 0 1 47 > /output/right-c3-5.loader.log 2> /output/right-c3-5.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-5.rc
/compose-state switch after > /output/switch-after-right-c3-5 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-5 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-5
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-5 "$($bb cat /output/right-c3-5.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-5
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-5.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-5 2>&1 || :
$bb printf "CS2_SWITCH update_end 48 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-6 2>&1 &
$bb sh /w.sh plain-6 0 0 70
echo $? > /output/plain-6.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 6 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-6 3 > /output/state-defer-left-c0-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 49 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-6 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-6 0 1 48 > /output/left-c0-6.loader.log 2> /output/left-c0-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-6.rc
/compose-state switch after > /output/switch-after-left-c0-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-6 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-6
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-6 "$($bb cat /output/left-c0-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 49 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-6 3 > /output/state-defer-right-c0-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 50 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-6 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-6 0 1 49 > /output/right-c0-6.loader.log 2> /output/right-c0-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-6.rc
/compose-state switch after > /output/switch-after-right-c0-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-6 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-6
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-6 "$($bb cat /output/right-c0-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 50 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-50
$bb cat /proc/meminfo > /output/m10-meminfo-50
/compose-state defer /output/deferred-left-c1-6 3 > /output/state-defer-left-c1-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 51 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-6 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-6 0 1 50 > /output/left-c1-6.loader.log 2> /output/left-c1-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-6.rc
/compose-state switch after > /output/switch-after-left-c1-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-6 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-6
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-6 "$($bb cat /output/left-c1-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 51 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-6 3 > /output/state-defer-right-c1-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 52 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-6 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-6 0 1 51 > /output/right-c1-6.loader.log 2> /output/right-c1-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-6.rc
/compose-state switch after > /output/switch-after-right-c1-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-6 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-6
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-6 "$($bb cat /output/right-c1-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 52 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-6 3 > /output/state-defer-left-c2-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 53 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-6 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-6 0 1 52 > /output/left-c2-6.loader.log 2> /output/left-c2-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-6.rc
/compose-state switch after > /output/switch-after-left-c2-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-6 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-6
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-6 "$($bb cat /output/left-c2-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 53 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-6 3 > /output/state-defer-right-c2-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 54 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-6 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-6 0 1 53 > /output/right-c2-6.loader.log 2> /output/right-c2-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-6.rc
/compose-state switch after > /output/switch-after-right-c2-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-6 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-6
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-6 "$($bb cat /output/right-c2-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 54 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-6 3 > /output/state-defer-left-c3-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 55 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-6 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-6 0 1 54 > /output/left-c3-6.loader.log 2> /output/left-c3-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-6.rc
/compose-state switch after > /output/switch-after-left-c3-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-6 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-6
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-6 "$($bb cat /output/left-c3-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 55 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-6 3 > /output/state-defer-right-c3-6 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-6 2>&1 &
$bb printf "CS2_SWITCH update_begin 56 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-6 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-6.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-6 0 1 55 > /output/right-c3-6.loader.log 2> /output/right-c3-6.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-6.rc
/compose-state switch after > /output/switch-after-right-c3-6 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-6 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-6
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-6 "$($bb cat /output/right-c3-6.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-6
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-6.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-6 2>&1 || :
$bb printf "CS2_SWITCH update_end 56 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-7 2>&1 &
$bb sh /w.sh plain-7 0 0 71
echo $? > /output/plain-7.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 7 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-7 3 > /output/state-defer-left-c0-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 57 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-7 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-7 0 1 56 > /output/left-c0-7.loader.log 2> /output/left-c0-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-7.rc
/compose-state switch after > /output/switch-after-left-c0-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-7 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-7
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-7 "$($bb cat /output/left-c0-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 57 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-7 3 > /output/state-defer-right-c0-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 58 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-7 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-7 0 1 57 > /output/right-c0-7.loader.log 2> /output/right-c0-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-7.rc
/compose-state switch after > /output/switch-after-right-c0-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-7 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-7
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-7 "$($bb cat /output/right-c0-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 58 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-7 3 > /output/state-defer-left-c1-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 59 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-7 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-7 0 1 58 > /output/left-c1-7.loader.log 2> /output/left-c1-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-7.rc
/compose-state switch after > /output/switch-after-left-c1-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-7 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-7
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-7 "$($bb cat /output/left-c1-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 59 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-7 3 > /output/state-defer-right-c1-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 60 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-7 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-7 0 1 59 > /output/right-c1-7.loader.log 2> /output/right-c1-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-7.rc
/compose-state switch after > /output/switch-after-right-c1-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-7 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-7
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-7 "$($bb cat /output/right-c1-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 60 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-60
$bb cat /proc/meminfo > /output/m10-meminfo-60
/compose-state defer /output/deferred-left-c2-7 3 > /output/state-defer-left-c2-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 61 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-7 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-7 0 1 60 > /output/left-c2-7.loader.log 2> /output/left-c2-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-7.rc
/compose-state switch after > /output/switch-after-left-c2-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-7 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-7
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-7 "$($bb cat /output/left-c2-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 61 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-7 3 > /output/state-defer-right-c2-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 62 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-7 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-7 0 1 61 > /output/right-c2-7.loader.log 2> /output/right-c2-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-7.rc
/compose-state switch after > /output/switch-after-right-c2-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-7 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-7
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-7 "$($bb cat /output/right-c2-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 62 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-7 3 > /output/state-defer-left-c3-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 63 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-7 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-7 0 1 62 > /output/left-c3-7.loader.log 2> /output/left-c3-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-7.rc
/compose-state switch after > /output/switch-after-left-c3-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-7 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-7
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-7 "$($bb cat /output/left-c3-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 63 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-7 3 > /output/state-defer-right-c3-7 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-7 2>&1 &
$bb printf "CS2_SWITCH update_begin 64 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-7 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-7.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-7 0 1 63 > /output/right-c3-7.loader.log 2> /output/right-c3-7.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-7.rc
/compose-state switch after > /output/switch-after-right-c3-7 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-7 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-7
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-7 "$($bb cat /output/right-c3-7.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-7
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-7.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-7 2>&1 || :
$bb printf "CS2_SWITCH update_end 64 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-8 2>&1 &
$bb sh /w.sh plain-8 0 0 72
echo $? > /output/plain-8.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 8 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-8 3 > /output/state-defer-left-c0-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 65 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-8 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-8 0 1 64 > /output/left-c0-8.loader.log 2> /output/left-c0-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-8.rc
/compose-state switch after > /output/switch-after-left-c0-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-8 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-8
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-8 "$($bb cat /output/left-c0-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 65 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-8 3 > /output/state-defer-right-c0-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 66 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-8 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-8 0 1 65 > /output/right-c0-8.loader.log 2> /output/right-c0-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-8.rc
/compose-state switch after > /output/switch-after-right-c0-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-8 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-8
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-8 "$($bb cat /output/right-c0-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 66 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-8 3 > /output/state-defer-left-c1-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 67 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-8 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-8 0 1 66 > /output/left-c1-8.loader.log 2> /output/left-c1-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-8.rc
/compose-state switch after > /output/switch-after-left-c1-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-8 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-8
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-8 "$($bb cat /output/left-c1-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 67 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-8 3 > /output/state-defer-right-c1-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 68 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-8 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-8 0 1 67 > /output/right-c1-8.loader.log 2> /output/right-c1-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-8.rc
/compose-state switch after > /output/switch-after-right-c1-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-8 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-8
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-8 "$($bb cat /output/right-c1-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 68 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-8 3 > /output/state-defer-left-c2-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 69 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-8 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-8 0 1 68 > /output/left-c2-8.loader.log 2> /output/left-c2-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-8.rc
/compose-state switch after > /output/switch-after-left-c2-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-8 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-8
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-8 "$($bb cat /output/left-c2-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 69 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-8 3 > /output/state-defer-right-c2-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 70 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-8 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-8 0 1 69 > /output/right-c2-8.loader.log 2> /output/right-c2-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-8.rc
/compose-state switch after > /output/switch-after-right-c2-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-8 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-8
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-8 "$($bb cat /output/right-c2-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 70 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-70
$bb cat /proc/meminfo > /output/m10-meminfo-70
/compose-state defer /output/deferred-left-c3-8 3 > /output/state-defer-left-c3-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 71 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-8 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-8 0 1 70 > /output/left-c3-8.loader.log 2> /output/left-c3-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-8.rc
/compose-state switch after > /output/switch-after-left-c3-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-8 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-8
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-8 "$($bb cat /output/left-c3-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 71 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-8 3 > /output/state-defer-right-c3-8 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-8 2>&1 &
$bb printf "CS2_SWITCH update_begin 72 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-8 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-8.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-8 0 1 71 > /output/right-c3-8.loader.log 2> /output/right-c3-8.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-8.rc
/compose-state switch after > /output/switch-after-right-c3-8 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-8 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-8
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-8 "$($bb cat /output/right-c3-8.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-8
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-8.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-8 2>&1 || :
$bb printf "CS2_SWITCH update_end 72 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-9 2>&1 &
$bb sh /w.sh plain-9 0 0 73
echo $? > /output/plain-9.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 9 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-9 3 > /output/state-defer-left-c0-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 73 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-9 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-9 0 1 72 > /output/left-c0-9.loader.log 2> /output/left-c0-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-9.rc
/compose-state switch after > /output/switch-after-left-c0-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-9 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-9
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-9 "$($bb cat /output/left-c0-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 73 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-9 3 > /output/state-defer-right-c0-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 74 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-9 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-9 0 1 73 > /output/right-c0-9.loader.log 2> /output/right-c0-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-9.rc
/compose-state switch after > /output/switch-after-right-c0-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-9 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-9
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-9 "$($bb cat /output/right-c0-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 74 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-9 3 > /output/state-defer-left-c1-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 75 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-9 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-9 0 1 74 > /output/left-c1-9.loader.log 2> /output/left-c1-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-9.rc
/compose-state switch after > /output/switch-after-left-c1-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-9 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-9
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-9 "$($bb cat /output/left-c1-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 75 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-9 3 > /output/state-defer-right-c1-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 76 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-9 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-9 0 1 75 > /output/right-c1-9.loader.log 2> /output/right-c1-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-9.rc
/compose-state switch after > /output/switch-after-right-c1-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-9 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-9
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-9 "$($bb cat /output/right-c1-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 76 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-9 3 > /output/state-defer-left-c2-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 77 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-9 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-9 0 1 76 > /output/left-c2-9.loader.log 2> /output/left-c2-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-9.rc
/compose-state switch after > /output/switch-after-left-c2-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-9 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-9
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-9 "$($bb cat /output/left-c2-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 77 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-9 3 > /output/state-defer-right-c2-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 78 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-9 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-9 0 1 77 > /output/right-c2-9.loader.log 2> /output/right-c2-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-9.rc
/compose-state switch after > /output/switch-after-right-c2-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-9 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-9
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-9 "$($bb cat /output/right-c2-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 78 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-9 3 > /output/state-defer-left-c3-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 79 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-9 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-9 0 1 78 > /output/left-c3-9.loader.log 2> /output/left-c3-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-9.rc
/compose-state switch after > /output/switch-after-left-c3-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-9 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-9
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-9 "$($bb cat /output/left-c3-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 79 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-9 3 > /output/state-defer-right-c3-9 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-9 2>&1 &
$bb printf "CS2_SWITCH update_begin 80 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-9 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-9.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-9 0 1 79 > /output/right-c3-9.loader.log 2> /output/right-c3-9.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-9.rc
/compose-state switch after > /output/switch-after-right-c3-9 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-9 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-9
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-9 "$($bb cat /output/right-c3-9.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-9
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-9.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-9 2>&1 || :
$bb printf "CS2_SWITCH update_end 80 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-80
$bb cat /proc/meminfo > /output/m10-meminfo-80
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-10 2>&1 &
$bb sh /w.sh plain-10 0 0 74
echo $? > /output/plain-10.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 10 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-10 3 > /output/state-defer-left-c0-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 81 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-10 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-10 0 1 80 > /output/left-c0-10.loader.log 2> /output/left-c0-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-10.rc
/compose-state switch after > /output/switch-after-left-c0-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-10 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-10
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-10 "$($bb cat /output/left-c0-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 81 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-10 3 > /output/state-defer-right-c0-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 82 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-10 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-10 0 1 81 > /output/right-c0-10.loader.log 2> /output/right-c0-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-10.rc
/compose-state switch after > /output/switch-after-right-c0-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-10 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-10
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-10 "$($bb cat /output/right-c0-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 82 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-10 3 > /output/state-defer-left-c1-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 83 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-10 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-10 0 1 82 > /output/left-c1-10.loader.log 2> /output/left-c1-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-10.rc
/compose-state switch after > /output/switch-after-left-c1-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-10 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-10
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-10 "$($bb cat /output/left-c1-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 83 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-10 3 > /output/state-defer-right-c1-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 84 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-10 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-10 0 1 83 > /output/right-c1-10.loader.log 2> /output/right-c1-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-10.rc
/compose-state switch after > /output/switch-after-right-c1-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-10 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-10
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-10 "$($bb cat /output/right-c1-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 84 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-10 3 > /output/state-defer-left-c2-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 85 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-10 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-10 0 1 84 > /output/left-c2-10.loader.log 2> /output/left-c2-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-10.rc
/compose-state switch after > /output/switch-after-left-c2-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-10 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-10
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-10 "$($bb cat /output/left-c2-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 85 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-10 3 > /output/state-defer-right-c2-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 86 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-10 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-10 0 1 85 > /output/right-c2-10.loader.log 2> /output/right-c2-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-10.rc
/compose-state switch after > /output/switch-after-right-c2-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-10 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-10
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-10 "$($bb cat /output/right-c2-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 86 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-10 3 > /output/state-defer-left-c3-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 87 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-10 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-10 0 1 86 > /output/left-c3-10.loader.log 2> /output/left-c3-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-10.rc
/compose-state switch after > /output/switch-after-left-c3-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-10 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-10
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-10 "$($bb cat /output/left-c3-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 87 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-10 3 > /output/state-defer-right-c3-10 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-10 2>&1 &
$bb printf "CS2_SWITCH update_begin 88 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-10 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-10.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-10 0 1 87 > /output/right-c3-10.loader.log 2> /output/right-c3-10.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-10.rc
/compose-state switch after > /output/switch-after-right-c3-10 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-10 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-10
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-10 "$($bb cat /output/right-c3-10.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-10
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-10.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-10 2>&1 || :
$bb printf "CS2_SWITCH update_end 88 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-11 2>&1 &
$bb sh /w.sh plain-11 0 0 75
echo $? > /output/plain-11.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 11 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-11 3 > /output/state-defer-left-c0-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 89 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-11 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-11 0 1 88 > /output/left-c0-11.loader.log 2> /output/left-c0-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-11.rc
/compose-state switch after > /output/switch-after-left-c0-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-11 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-11
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-11 "$($bb cat /output/left-c0-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 89 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-11 3 > /output/state-defer-right-c0-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 90 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-11 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-11 0 1 89 > /output/right-c0-11.loader.log 2> /output/right-c0-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-11.rc
/compose-state switch after > /output/switch-after-right-c0-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-11 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-11
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-11 "$($bb cat /output/right-c0-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 90 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-90
$bb cat /proc/meminfo > /output/m10-meminfo-90
/compose-state defer /output/deferred-left-c1-11 3 > /output/state-defer-left-c1-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 91 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-11 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-11 0 1 90 > /output/left-c1-11.loader.log 2> /output/left-c1-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-11.rc
/compose-state switch after > /output/switch-after-left-c1-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-11 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-11
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-11 "$($bb cat /output/left-c1-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 91 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-11 3 > /output/state-defer-right-c1-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 92 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-11 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-11 0 1 91 > /output/right-c1-11.loader.log 2> /output/right-c1-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-11.rc
/compose-state switch after > /output/switch-after-right-c1-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-11 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-11
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-11 "$($bb cat /output/right-c1-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 92 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c2-11 3 > /output/state-defer-left-c2-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 93 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-11 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-11 0 1 92 > /output/left-c2-11.loader.log 2> /output/left-c2-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-11.rc
/compose-state switch after > /output/switch-after-left-c2-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-11 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-11
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-11 "$($bb cat /output/left-c2-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 93 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-11 3 > /output/state-defer-right-c2-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 94 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-11 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-11 0 1 93 > /output/right-c2-11.loader.log 2> /output/right-c2-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-11.rc
/compose-state switch after > /output/switch-after-right-c2-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-11 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-11
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-11 "$($bb cat /output/right-c2-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 94 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-11 3 > /output/state-defer-left-c3-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 95 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-11 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-11 0 1 94 > /output/left-c3-11.loader.log 2> /output/left-c3-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-11.rc
/compose-state switch after > /output/switch-after-left-c3-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-11 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-11
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-11 "$($bb cat /output/left-c3-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 95 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-11 3 > /output/state-defer-right-c3-11 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-11 2>&1 &
$bb printf "CS2_SWITCH update_begin 96 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-11 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-11.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-11 0 1 95 > /output/right-c3-11.loader.log 2> /output/right-c3-11.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-11.rc
/compose-state switch after > /output/switch-after-right-c3-11 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-11 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-11
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-11 "$($bb cat /output/right-c3-11.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-11
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-11.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-11 2>&1 || :
$bb printf "CS2_SWITCH update_end 96 m10\n" > /dev/console
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-plain-12 2>&1 &
$bb sh /w.sh plain-12 0 0 76
echo $? > /output/plain-12.rc
$bb printf "COMPOSE_PHASE plain-%s\n" 12 > /dev/ttyS0
/compose-state defer /output/deferred-left-c0-12 3 > /output/state-defer-left-c0-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c0-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 97 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c0-12 2>&1 || :
loader_rc=0
/image-link --result /output/left-c0-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/0/image.tsv -- $bb sh /w.sh left-c0-12 0 1 96 > /output/left-c0-12.loader.log 2> /output/left-c0-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c0-12.rc
/compose-state switch after > /output/switch-after-left-c0-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c0-12 > /dev/ttyS0
$bb sh /snap.sh published-left-c0-12
$bb printf "COMPOSE_LOADER %s %s\n" left-c0-12 "$($bb cat /output/left-c0-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c0-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c0-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c0-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 97 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c0-12 3 > /output/state-defer-right-c0-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c0-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 98 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c0-12 2>&1 || :
loader_rc=0
/image-link --result /output/right-c0-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/0/image.tsv -- $bb sh /w.sh right-c0-12 0 1 97 > /output/right-c0-12.loader.log 2> /output/right-c0-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c0-12.rc
/compose-state switch after > /output/switch-after-right-c0-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c0-12 > /dev/ttyS0
$bb sh /snap.sh published-right-c0-12
$bb printf "COMPOSE_LOADER %s %s\n" right-c0-12 "$($bb cat /output/right-c0-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c0-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c0-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c0-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 98 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c1-12 3 > /output/state-defer-left-c1-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c1-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 99 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c1-12 2>&1 || :
loader_rc=0
/image-link --result /output/left-c1-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/1/image.tsv -- $bb sh /w.sh left-c1-12 0 1 98 > /output/left-c1-12.loader.log 2> /output/left-c1-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c1-12.rc
/compose-state switch after > /output/switch-after-left-c1-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c1-12 > /dev/ttyS0
$bb sh /snap.sh published-left-c1-12
$bb printf "COMPOSE_LOADER %s %s\n" left-c1-12 "$($bb cat /output/left-c1-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c1-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c1-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c1-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 99 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c1-12 3 > /output/state-defer-right-c1-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c1-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 100 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c1-12 2>&1 || :
loader_rc=0
/image-link --result /output/right-c1-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/1/image.tsv -- $bb sh /w.sh right-c1-12 0 1 99 > /output/right-c1-12.loader.log 2> /output/right-c1-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c1-12.rc
/compose-state switch after > /output/switch-after-right-c1-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c1-12 > /dev/ttyS0
$bb sh /snap.sh published-right-c1-12
$bb printf "COMPOSE_LOADER %s %s\n" right-c1-12 "$($bb cat /output/right-c1-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c1-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c1-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c1-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 100 m10\n" > /dev/console
$bb cat /proc/meminfo > /output/m10-meminfo-100
$bb cat /proc/meminfo > /output/m10-meminfo-100
/compose-state defer /output/deferred-left-c2-12 3 > /output/state-defer-left-c2-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c2-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 101 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c2-12 2>&1 || :
loader_rc=0
/image-link --result /output/left-c2-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/2/image.tsv -- $bb sh /w.sh left-c2-12 0 1 100 > /output/left-c2-12.loader.log 2> /output/left-c2-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c2-12.rc
/compose-state switch after > /output/switch-after-left-c2-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c2-12 > /dev/ttyS0
$bb sh /snap.sh published-left-c2-12
$bb printf "COMPOSE_LOADER %s %s\n" left-c2-12 "$($bb cat /output/left-c2-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c2-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c2-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c2-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 101 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c2-12 3 > /output/state-defer-right-c2-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c2-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 102 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c2-12 2>&1 || :
loader_rc=0
/image-link --result /output/right-c2-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/2/image.tsv -- $bb sh /w.sh right-c2-12 0 1 101 > /output/right-c2-12.loader.log 2> /output/right-c2-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c2-12.rc
/compose-state switch after > /output/switch-after-right-c2-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c2-12 > /dev/ttyS0
$bb sh /snap.sh published-right-c2-12
$bb printf "COMPOSE_LOADER %s %s\n" right-c2-12 "$($bb cat /output/right-c2-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c2-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c2-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c2-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 102 m10\n" > /dev/console
/compose-state defer /output/deferred-left-c3-12 3 > /output/state-defer-left-c3-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/left/cgroup.procs; /compose-state pause 4" > /output/state-pause-left-c3-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 103 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-left-c3-12 2>&1 || :
loader_rc=0
/image-link --result /output/left-c3-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/left /changed/3/image.tsv -- $bb sh /w.sh left-c3-12 0 1 102 > /output/left-c3-12.loader.log 2> /output/left-c3-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/left-c3-12.rc
/compose-state switch after > /output/switch-after-left-c3-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" left-c3-12 > /dev/ttyS0
$bb sh /snap.sh published-left-c3-12
$bb printf "COMPOSE_LOADER %s %s\n" left-c3-12 "$($bb cat /output/left-c3-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-left-c3-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/left-c3-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-left-c3-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 103 m10\n" > /dev/console
/compose-state defer /output/deferred-right-c3-12 3 > /output/state-defer-right-c3-12 2>&1 &
$bb sh -c "echo \$\$ > /sys/fs/cgroup/right/cgroup.procs; /compose-state pause 4" > /output/state-pause-right-c3-12 2>&1 &
$bb printf "CS2_SWITCH update_begin 104 m10\n" > /dev/console
/compose-state switch before > /output/switch-before-right-c3-12 2>&1 || :
loader_rc=0
/image-link --result /output/right-c3-12.transaction.json --jit-metadata --cgroup /sys/fs/cgroup/right /image/3/image.tsv -- $bb sh /w.sh right-c3-12 0 1 103 > /output/right-c3-12.loader.log 2> /output/right-c3-12.loader.stderr || loader_rc=$?
echo $loader_rc > /output/right-c3-12.rc
/compose-state switch after > /output/switch-after-right-c3-12 2>&1 || :
$bb printf "COMPOSE_PHASE %s\n" right-c3-12 > /dev/ttyS0
$bb sh /snap.sh published-right-c3-12
$bb printf "COMPOSE_LOADER %s %s\n" right-c3-12 "$($bb cat /output/right-c3-12.rc)" > /dev/ttyS0
$bb sh /snap.sh rollback-right-c3-12
ids=$($bb sed -n "s/^jit\t[^\t]*\t\([0-9]*\)\t.*/\1/p" /output/right-c3-12.loader.log | $bb sort -u | $bb tr "\n" " ")
$bb sh -c "/compose-state reclaim 3 $ids" > /output/reclaim-right-c3-12 2>&1 || :
$bb printf "CS2_SWITCH update_end 104 m10\n" > /dev/console
$bb printf 'COMPOSE_WITNESS_CLOSE\n' > /dev/ttyS0
while [ ! -f /output/m10-closed ]; do $bb sleep .01; done
$bb sh /snap.sh both-after
$bb touch /stop-left /stop-right /stop-neither
wait "$left"
echo $? > /output/left.rc
wait "$right"
echo $? > /output/right.rc
$bb umount /data
true
say done

) &
upgrade_pid=$!
echo CS2_NETWORK_READY > /dev/console
while :; do
 read command < /dev/ttyS0
 set -- $command
 case "$1" in
 COMPOSE_WITNESS_GO) $bb touch /output/m10-go-$2-$3 ;;
 COMPOSE_WITNESS_RELEASE) $bb touch /output/m10-release-$2-$3 ;;
 COMPOSE_WITNESS_CLOSED) $bb touch /output/m10-closed ;;
 CS2_WORKLOAD_START) $bb touch /output/host-load-active ;;
 CS2_NETWORK_FINISH) $bb touch /output/host-finished ;;
 CS2_MEASUREMENT_DONE) $bb touch /output/measurement-done ;;
 CS2_WITNESS_GO) $bb touch /output/witness-go-$2-$3 ;;
 CS2_WITNESS_RELEASE) $bb touch /output/witness-release-$2-$3 ;;
 esac
 [ ! -f /output/host-finished ] || [ ! -f /output/upgrade-done ] || break
done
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
