set -eu
bb=/bin/busybox
group=/sys/fs/cgroup/case4-redis
in_server_scope() {
 $bb sh -c 'group=$1; shift; echo 0 > "$group/cgroup.procs"; exec "$@"' sh "$group" "$@"
}

for app in redis-server redis-cli redis-benchmark; do command -v "$app"; done > /output/redis.paths
redis-server --version > /output/redis.version
/bin/busybox stat -c '%n %s' "$(command -v redis-server)" "$(command -v redis-cli)" "$(command -v redis-benchmark)" >> /output/application-files.txt
mkdir -p /tmp/redis
in_server_scope redis-server --bind 127.0.0.1 --port 6379 --save '' --appendonly no --daemonize yes --pidfile /tmp/redis/server.pid --dir /tmp/redis --io-threads 4 --io-threads-do-reads yes
for attempt in $(seq 1 100); do
  if redis-cli -h 127.0.0.1 -p 6379 ping > /output/redis.ready 2>/output/redis-ready.stderr; then break; fi
  sleep 0.05
done
grep -qx PONG /output/redis.ready
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n 100000 -c 32 -r 100000 -d 256 --csv > /output/redis-warm.csv 2>/output/redis-warm.stderr
echo ready > /output/redis.warm-ready
while [ ! -e /output/clients-go ]; do $bb sleep 0.05; done
$bb cat /proc/uptime > /output/redis.client-start
redis-benchmark -h 127.0.0.1 -p 6379 --threads 4 --seed 42 -t set,get -n 1000000 -c 32 -r 100000 -d 256 --csv > /output/redis.csv 2>/output/redis.stderr &
client=$!
echo "$client" > /output/redis.client-pid
(
 previous=
 while [ ! -e /output/redis.client-rc ]; do
  completed=$(redis-cli -h 127.0.0.1 -p 6379 INFO commandstats 2>>/output/redis-progress.stderr |
   $bb awk -F '[:,=]' '/^cmdstat_(set|get):/ { count += $3; seen=1 } END { if (seen) printf "%.0f", count }')
  if [ -n "$completed" ] && [ "$completed" != "$previous" ]; then
   $bb printf 'COMPONENT_CLIENT_PROGRESS redis set_get_calls %s\n' "$completed" > /dev/console
   $bb printf '%s %s\n' "$($bb cut -d ' ' -f 1 /proc/uptime)" "$completed" >> /output/redis-progress.tsv
   previous=$completed
  fi
  $bb sleep 5
 done
) &
redis_progress=$!
set +e
wait "$client"
client_status=$?
set -e
echo "$client_status" > /output/redis.client-rc
$bb cat /proc/uptime > /output/redis.client-end
kill "$redis_progress" 2>/dev/null || :
wait "$redis_progress" 2>/dev/null || :
while [ ! -e /output/servers-stop ]; do $bb sleep 0.05; done
redis-cli -h 127.0.0.1 -p 6379 shutdown nosave

exit "$client_status"
