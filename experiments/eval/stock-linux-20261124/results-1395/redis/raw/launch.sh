/bin/busybox mkdir -p /output/system
for system_item in cmdline:/proc/cmdline modules:/proc/modules release:/proc/sys/kernel/osrelease clocksource:/sys/devices/system/clocksource/clocksource0/current_clocksource preempt:/sys/kernel/debug/sched/preempt realtime:/sys/kernel/realtime; do
 system_name=${system_item%%:*}; system_path=${system_item#*:}
 if /bin/busybox cat "$system_path" > "/output/system/$system_name" 2> "/output/system/$system_name.stderr"; then
  echo 0 > "/output/system/$system_name.rc"
 else echo $? > "/output/system/$system_name.rc"; fi
done
for system_path in /sys/devices/system/cpu/vulnerabilities/*; do
 [ -f "$system_path" ] || continue
 system_name=${system_path##*/}
 if /bin/busybox cat "$system_path" > "/output/system/mitigation-$system_name" 2> "/output/system/mitigation-$system_name.stderr"; then
  echo 0 > "/output/system/mitigation-$system_name.rc"
 else echo $? > "/output/system/mitigation-$system_name.rc"; fi
done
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

for app in redis-server redis-cli redis-benchmark; do command -v "$app"; done > /output/redis.paths
redis-server --version > /output/redis.version
/bin/busybox stat -c '%n %s' "$(command -v redis-server)" "$(command -v redis-cli)" "$(command -v redis-benchmark)" >> /output/application-files.txt
mkdir -p /tmp/redis
redis-server --bind 127.0.0.1 --port 6379 --save '' --appendonly no --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/redis --io-threads 4 --io-threads-do-reads yes
for attempt in $(seq 1 100); do
  if redis-cli -h 127.0.0.1 -p 6379 ping > /output/redis.ready 2>/output/redis-ready.stderr; then break; fi
  sleep 0.05
done
grep -qx PONG /output/redis.ready
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n 100000 -c 32 -r 100000 -d 256 --csv > /output/redis-warm.csv 2>/output/redis-warm.stderr
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n 1000000 -c 32 -r 100000 -d 256 --csv > /output/redis.csv 2>/output/redis.stderr
redis-cli -h 127.0.0.1 -p 6379 shutdown nosave

echo done > /output/done
dmesg > /output/dmesg

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
