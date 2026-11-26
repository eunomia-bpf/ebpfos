set -eu
bb=/bin/busybox
target=avg_vruntime
$bb stty -F /dev/ttyS0 raw -echo
$bb cat /proc/self/cgroup > /output/witness-controller.cgroup
set -- $($bb awk -F '	' -v target="$target" '$1 == "jit" && $2 == target { print $3, $4, $5; exit }' /output/publication.stdout)
if [ "$#" -ne 3 ]; then
 echo 'JIT metadata unavailable' > /output/witness-error
 exit 125
fi
$bb printf 'USECASE_JIT_BEGIN 0 build %s %s %s %s %s\n' "$1" "$2" "$3" "$target" "$$" > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_GO ] || exit 125
/bin/busybox sh /case4-snapshot.sh published
/bin/busybox sh /case4-snapshot.sh midrun
while [ ! -e /output/build-controller.rc ]; do /bin/busybox sleep 0.05; done
[ "$(/bin/busybox cat /output/build-controller.rc)" = 0 ]
[ "$(/bin/busybox cat /output/build.done)" = 0 ]
for app in nginx redis database; do
 while [ ! -e /output/$app.client-rc ]; do /bin/busybox sleep 0.05; done
done
/bin/busybox sh /case4-snapshot.sh before-withdraw
/bin/busybox printf 'USECASE_JIT_DONE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_RELEASE ] || exit 125
/bin/busybox printf 'USECASE_JIT_CLOSE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_CLOSED ] || exit 125
