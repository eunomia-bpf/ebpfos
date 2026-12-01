exec 2>/output/controller.stderr
set -e
ulimit -Hn 65535 || :
ulimit -Sn 65535 || :
export PATH=/workspace/payload/usr/sbin:/workspace/payload/usr/local/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export LD_LIBRARY_PATH=/workspace/payload/usr/lib/x86_64-linux-gnu
export PYTHONPATH=/usr/lib/ebpfos
chmod 755 /workspace/payload/usr/sbin/apache2 /workspace/payload/usr/local/bin/wrk
/bin/busybox mkdir -p /tmp /etc
/bin/busybox mount -t tmpfs none /tmp
/bin/busybox ip link set lo up
[ -f /etc/passwd ] || echo 'root:x:0:0:root:/root:/bin/sh' > /etc/passwd
[ -f /etc/group ] || echo 'root:x:0:' > /etc/group
echo 'nobody:x:65534:65534:nobody:/nonexistent:/bin/false' >> /etc/passwd
echo 'nogroup:x:65534:' >> /etc/group

mkdir -p /tmp/apache/html /tmp/apache/logs /sys/fs/cgroup/apache
dd if=/dev/zero of=/tmp/apache/html/index.html bs=4096 count=1 2>/dev/null
cat > /tmp/apache.conf <<'CONF'
ServerRoot /tmp/apache
DefaultRuntimeDir /tmp/apache
PidFile /tmp/apache/apache.pid
Listen 127.0.0.1:8080
ServerName 127.0.0.1
LoadModule mpm_event_module /workspace/payload/usr/lib/apache2/modules/mod_mpm_event.so
LoadModule authz_core_module /workspace/payload/usr/lib/apache2/modules/mod_authz_core.so
LoadModule dir_module /workspace/payload/usr/lib/apache2/modules/mod_dir.so
DirectoryIndex index.html
User nobody
Group nogroup
DocumentRoot /tmp/apache/html
ErrorLog /output/apache-error.log
KeepAlive On
MaxKeepAliveRequests 0
KeepAliveTimeout 3600
<Directory /tmp/apache/html>
 Require all granted
</Directory>
CONF
apache2 -v > /output/apache-version
wrk -v > /output/wrk-version 2>&1 || :
sh -c 'echo 0 > /sys/fs/cgroup/apache/cgroup.procs; exec apache2 -f /tmp/apache.conf -k start'
echo CASE_REALTIME_START > /dev/console
set +e
python3 /workspace/run.py
rc=$?
echo CASE_REALTIME_END > /dev/console
dmesg > /output/dmesg
exit $rc
