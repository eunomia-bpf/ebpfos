# Application check of a booted image: the hello example, then Redis under load for 30 s.
echo "== hello"
python3 run.py
echo "hello rc=$?"
echo "== redis"
ip link set lo up 2>/dev/null || ifconfig lo 127.0.0.1 up
redis-server --port 6379 --save '' --appendonly no > /output/redis-server.log 2>&1 &
sleep 2
redis-cli ping
count() { redis-cli info stats | grep '^total_commands_processed' | tr -d '\r' | cut -d: -f2; }
before=$(count)
start=$(cut -d' ' -f1 /proc/uptime)
timeout 30 redis-benchmark -q -t set,get -c 20 -n 1000000000 > /output/redis-benchmark.txt 2>&1
stop=$(cut -d' ' -f1 /proc/uptime)
after=$(count)
echo "redis commands $((after - before)) between uptime $start and $stop"
redis-cli ping
redis-cli shutdown nosave
echo "== done"
