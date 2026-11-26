set -eu
bb=/bin/busybox
phase=$1
(
 $bb wget -q -O /output/$phase.http-body http://127.0.0.1:8080/
 $bb cmp /tmp/nginx/html/index.html /output/$phase.http-body
) > /output/$phase.http-integrity.stdout 2> /output/$phase.http-integrity.stderr &
http=$!
(
 $bb wget -q -O /output/$phase.http-peer-body http://127.0.0.1:8080/peer.txt
 $bb cmp /tmp/nginx/html/peer.txt /output/$phase.http-peer-body
) > /output/$phase.http-peer-integrity.stdout 2> /output/$phase.http-peer-integrity.stderr &
peer=$!
(
 if [ "$phase" = before-publication ]; then
  echo case4-retained-value > /output/redis-integrity.expected
  redis-cli --raw -h 127.0.0.1 -p 6379 SET case4:retained case4-retained-value > /output/redis-integrity.set
  $bb grep -qx OK /output/redis-integrity.set
 fi
 redis-cli --raw -h 127.0.0.1 -p 6379 GET case4:retained > /output/$phase.redis-value
 $bb cmp /output/redis-integrity.expected /output/$phase.redis-value
) > /output/$phase.redis-integrity.stdout 2> /output/$phase.redis-integrity.stderr &
redis=$!
status=0
wait "$http" || status=1
wait "$peer" || status=1
wait "$redis" || status=1
echo "$status" > /output/$phase.integrity-rc
exit "$status"
