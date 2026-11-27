set -eu
bb=/bin/busybox
group=/sys/fs/cgroup/case4-database
in_server_scope() {
 $bb sh -c 'group=$1; shift; echo 0 > "$group/cgroup.procs"; exec "$@"' sh "$group" "$@"
}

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
su -s /bin/sh -c 'initdb -X /service-data/policy-wal/pg_wal -L /usr/local/pgsql/share -D /tmp/pg/data --no-locale -A trust' postgres > /output/database-init.txt 2>&1
in_server_scope su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -l /tmp/pg/server.log -o "-k /tmp/pg/socket -h 127.0.0.1 -c shared_buffers=128MB" -w start' postgres > /output/database-start.txt 2>&1
pgbench -i -s200 -h /tmp/pg/socket -U postgres postgres > /output/database-prepare.txt 2>&1
/bin/busybox cat /proc/meminfo > /output/database-scan-meminfo.txt
echo MBALLOC_SCAN_START > /dev/console
psql -X -v ON_ERROR_STOP=1 -h /tmp/pg/socket -U postgres -d postgres -f /mballoc-sequential-scan.sql > /output/database-scan.txt 2>/output/database-scan.stderr
echo $? > /output/database-scan.rc
echo MBALLOC_SCAN_DONE > /dev/console
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T5 -h /tmp/pg/socket -U postgres postgres > /output/database-warm.txt 2>&1
echo ready > /output/database.warm-ready
while [ ! -e /output/clients-go ]; do $bb sleep 0.05; done
$bb cat /proc/uptime > /output/database.client-start
pgbench --random-seed=42 -n -M prepared -c16 -j4 -T60 -r -l --log-prefix=/tmp/pgbench -h /tmp/pg/socket -U postgres postgres > /output/database.txt 2>/output/database.stderr &
client=$!
echo "$client" > /output/database.client-pid
set +e
wait "$client"
client_status=$?
set -e
echo "$client_status" > /output/database.client-rc
$bb cat /proc/uptime > /output/database.client-end
cat /tmp/pg/data/postmaster.pid > /output/postgres.pid
set +e
pg_amcheck --install-missing --heapallindexed --parent-check --jobs=4 --progress --verbose -h /tmp/pg/socket -U postgres postgres > /output/database-integrity.txt 2>/output/database-integrity.stderr
echo $? > /output/database-integrity.rc
set -e
su -s /bin/sh -c 'pg_ctl -D /tmp/pg/data -m fast -w stop' postgres > /output/database-stop.txt 2>&1
cp /tmp/pg/server.log /output/database-server.log
for log in /tmp/pgbench.*; do cp "$log" /output/; done

exit "$client_status"
