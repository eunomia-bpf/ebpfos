exec 2>/output/controller.stderr
set -e
ulimit -Hn 65535 || :
ulimit -Sn 65535 || :
export PATH=/workspace/payload/usr/sbin:/workspace/payload/usr/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export LD_LIBRARY_PATH=/workspace/payload/usr/lib/x86_64-linux-gnu
export PYTHONPATH=/usr/lib/ebpfos
chmod 755 /workspace/payload/usr/sbin/unbound /workspace/payload/usr/bin/dnsperf
/bin/busybox mkdir -p /tmp /etc
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox ip link set lo up
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group

mkdir -p /sys/fs/cgroup/unbound
cat > /tmp/unbound.conf <<'CONF'
server:
 num-threads: 4
 interface: 127.0.0.1@5353
 do-ip6: no
 do-udp: no
 do-tcp: yes
 username: ""
 chroot: ""
 directory: /tmp
 pidfile: /tmp/unbound.pid
 use-syslog: no
 logfile: /output/unbound.log
 module-config: "iterator"
 local-zone: "benchmark.test." static
 local-data: "benchmark.test. 3600 IN A 192.0.2.7"
CONF
printf 'benchmark.test. A\n' > /tmp/dns-queries.txt
unbound -V > /output/unbound-version 2>&1
dnsperf -h > /output/dnsperf-help 2>&1 || :
sh -c 'echo 0 > /sys/fs/cgroup/unbound/cgroup.procs; exec unbound -c /tmp/unbound.conf'
echo CASE_REALTIME_START > /dev/console
set +e
python3 /workspace/run.py
rc=$?
echo CASE_REALTIME_END > /dev/console
dmesg > /output/dmesg
exit $rc
