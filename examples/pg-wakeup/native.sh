set -e
pgbench --random-seed=42 -n -M prepared -S -c16 -j4 -T5 -h 127.0.0.1 -U postgres postgres > /output/native/database-warm.txt 2>&1
/bin/busybox cat /proc/interrupts > /output/native/interrupts-before
echo PGPOINT_NATIVE_START > /dev/console
/bin/busybox cat /proc/uptime > /output/native/timed-start
set +e
pgbench --random-seed=42 -n -M prepared -S -c16 -j4 -T30 -r -l --log-prefix=/tmp/native-pgbench -h 127.0.0.1 -U postgres postgres > /output/native/database.txt 2>/output/native/database.stderr
echo $? > /output/native/database.rc
set -e
/bin/busybox cat /proc/uptime > /output/native/timed-end
/bin/busybox cat /proc/interrupts > /output/native/interrupts-after
echo PGPOINT_NATIVE_END > /dev/console

for log in /tmp/native-pgbench.*; do
 name=${log##*/}
 cp "$log" "/output/native/${name#native-}"
done
echo done > /output/native/done
exit "$(cat /output/native/database.rc)"
