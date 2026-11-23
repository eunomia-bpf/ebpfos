set -eu
bb=/bin/busybox
echo CASE_REALTIME_START > /dev/console
echo go > /output/clients-go
for app in nginx redis database; do
 for attempt in $($bb seq 1 100); do
  [ ! -e /output/$app.client-pid ] || break
  $bb sleep 0.01
 done
done
$bb sh /case4-snapshot.sh clients-started
/bin/busybox sh /case4-snapshot.sh published
while [ ! -e /output/build.done ]; do /bin/busybox sleep 0.05; done
[ "$(/bin/busybox cat /output/build.done)" = 0 ]
for app in nginx redis database; do
 while [ ! -e /output/$app.client-rc ]; do /bin/busybox sleep 0.05; done
done
/bin/busybox sh /case4-snapshot.sh before-withdraw
