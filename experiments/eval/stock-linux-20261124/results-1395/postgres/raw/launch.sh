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
pgbench -i -s1 -h /tmp/pg/socket -U postgres postgres > /output/database-prepare.txt 2>&1
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T5 -h /tmp/pg/socket -U postgres postgres > /output/database-warm.txt 2>&1
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T30 -r -l --log-prefix=/tmp/pgbench -h /tmp/pg/socket -U postgres postgres > /output/database.txt 2>/output/database.stderr
cat /tmp/pg/data/postmaster.pid > /output/postgres.pid
su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop' postgres > /output/database-stop.txt 2>&1
cp /tmp/pg/server.log /output/database-server.log
for log in /tmp/pgbench.*; do cp "$log" /output/; done

echo done > /output/done
dmesg > /output/dmesg

set +e
/bin/busybox touch /output/program-counts-stop
wait "$stats_pid"
echo $? > /output/program-counts.rc
/bin/busybox cat /proc/meminfo > /output/meminfo-after-apps
/bin/busybox cat /proc/stat > /output/contention-end.stat
echo CASE_APPLICATIONS_END > /dev/console
