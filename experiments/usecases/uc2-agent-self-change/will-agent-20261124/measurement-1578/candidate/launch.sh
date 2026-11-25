/bin/busybox cat /proc/meminfo > /output/meminfo-before-apps
( echo 1 > /proc/sys/kernel/bpf_stats_enabled ) 2>/output/bpf-stats-enable.stderr
echo $? > /output/bpf-stats-enable.rc
PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 /measure-observations.py --guest-bpf-stats --definitions /definition-programs.json --stop-file /output/program-counts-stop > /output/program-counts.jsonl 2>/output/program-counts.stderr &
stats_pid=$!
/bin/busybox cat /proc/stat > /output/contention-start.stat
echo CASE_APPLICATIONS_START > /dev/console
exec 2>/output/controller.stderr
set -e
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
$bb mkdir -p /sys/fs/cgroup
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mkdir -p /sys/fs/cgroup/case4-controller /sys/fs/cgroup/case4-build
$bb touch /output/publication.stdout /output/publication.stderr
$bb tail -n +1 -F /output/publication.stdout /output/publication.stderr > /dev/console &
publisher_tail=$!
set +e
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --load-verified-tiers --cgroup /sys/fs/cgroup/case4-build /switch/image.tsv -- /bin/busybox sh /scoped-services.sh > /output/publication.stdout 2> /output/publication.stderr
status=$?
kill "$publisher_tail"
echo "$status" > /output/publication.rc
exit "$status"

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
