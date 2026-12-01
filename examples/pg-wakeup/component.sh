set -e
pgbench --random-seed=42 -n -M prepared -S -c16 -j4 -T5 -h 127.0.0.1 -U postgres postgres > /output/component/database-warm.txt 2>&1
/bin/busybox cat /proc/interrupts > /output/component/interrupts-before
echo PGPOINT_COMPONENT_START > /dev/console
/bin/busybox cat /proc/uptime > /output/component/timed-start
set +e
pgbench --random-seed=42 -n -M prepared -S -c16 -j4 -T30 -r -l --log-prefix=/tmp/component-pgbench -h 127.0.0.1 -U postgres postgres > /output/component/database.txt 2>/output/component/database.stderr
echo $? > /output/component/database.rc
set -e
/bin/busybox cat /proc/uptime > /output/component/timed-end
/bin/busybox cat /proc/interrupts > /output/component/interrupts-after
echo PGPOINT_COMPONENT_END > /dev/console

for log in /tmp/component-pgbench.*; do
 name=${log##*/}
 cp "$log" "/output/component/${name#component-}"
done
echo done > /output/component/done
exit "$(cat /output/component/database.rc)"
