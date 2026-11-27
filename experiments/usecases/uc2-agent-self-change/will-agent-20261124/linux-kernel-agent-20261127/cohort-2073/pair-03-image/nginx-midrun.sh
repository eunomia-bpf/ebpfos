set -eu
bb=/bin/busybox
group=/sys/fs/cgroup/case4-nginx
in_server_scope() {
 $bb sh -c 'group=$1; shift; echo 0 > "$group/cgroup.procs"; exec "$@"' sh "$group" "$@"
}

command -v nginx > /output/nginx.path
command -v wrk > /output/wrk.path
nginx -V > /output/nginx.version 2>&1
/bin/busybox stat -c '%n %s' "$(command -v nginx)" "$(command -v wrk)" >> /output/application-files.txt
mkdir -p /tmp/nginx/html /tmp/nginx/logs
/bin/busybox dd if=/dev/zero of=/tmp/nginx/html/index.html bs=4096 count=1 2>/dev/null
cat > /tmp/nginx/nginx.conf <<'CONF'
user root;
worker_processes 4;
pid /tmp/nginx/nginx.pid;
error_log /tmp/nginx/logs/error.log warn;
events { worker_connections 1024; }
http { access_log off; sendfile on;
server { listen 127.0.0.1:8080; location / { root /tmp/nginx/html; } } }
CONF
$bb printf '%s\n' 'case4 distinct peer bytes 0123456789' > /tmp/nginx/html/peer.txt
$bb printf '%s\n' 'case4 whiteout candidate' > /tmp/nginx/html/deleted.txt
in_server_scope nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf
wrk --latency -t4 -c32 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>&1
echo ready > /output/nginx.warm-ready
while [ ! -e /output/clients-go ]; do $bb sleep 0.05; done
$bb cat /proc/uptime > /output/nginx.client-start
wrk --latency -t4 -c32 -d30s http://127.0.0.1:8080/ > /output/nginx.txt 2>&1 &
client=$!
echo "$client" > /output/nginx.client-pid
set +e
wait "$client"
client_status=$?
set -e
echo "$client_status" > /output/nginx.client-rc
$bb cat /proc/uptime > /output/nginx.client-end
while [ ! -e /output/servers-stop ]; do $bb sleep 0.05; done
cat /tmp/nginx/nginx.pid > /output/nginx.pid
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit

exit "$client_status"
