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

/bin/busybox mkdir -p /service-data
/bin/busybox mount -t ext4 /dev/vda /service-data
/bin/busybox mkdir -p /service-data/nginx /service-data/peer /tmp/nginx /tmp/peer
/bin/busybox ln -s /service-data/nginx /tmp/nginx/html
/bin/busybox ln -s /service-data/peer /tmp/peer/html

bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
for app in nginx peer database; do
 $bb mkdir -p /sys/fs/cgroup/case4-$app
 $bb sh /case4-$app.sh > /output/$app.worker.stdout 2> /output/$app.worker.stderr &
 echo $! > /output/$app.worker-pid
done
ready=0
for attempt in $($bb seq 1 6000); do
 ready=1
 for app in nginx peer database; do
  [ -e /output/$app.warm-ready ] || ready=0
 done
 [ "$ready" -eq 0 ] || break
 $bb sleep 0.05
done
[ "$ready" -eq 1 ] || exit 124
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo CASE_REALTIME_START > /dev/console
echo go > /output/clients-go
for app in nginx peer database; do
 for attempt in $($bb seq 1 100); do
  [ ! -e /output/$app.client-pid ] || break
  $bb sleep 0.01
 done
done
$bb sh /case4-snapshot.sh clients-started
$bb sleep 1
$bb sh /case4-snapshot.sh before-publication
set +e
/bin/busybox sh /case4-snapshot.sh midrun
publication_status=$?
set -e
echo "$publication_status" > /output/publication.rc
$bb sh /case4-snapshot.sh after-withdraw
$bb touch /output/servers-stop
status=$publication_status
for app in nginx peer database; do
 worker=$($bb cat /output/$app.worker-pid)
 set +e
 wait "$worker"
 worker_status=$?
 set -e
 echo "$worker_status" > /output/$app.worker-rc
 [ "$worker_status" -eq 0 ] || status=$worker_status
done
$bb sh /case4-snapshot.sh clients-finished
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_REALTIME_END > /dev/console
echo done > /output/done
dmesg > /output/dmesg
exit "$status"

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
