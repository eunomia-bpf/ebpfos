set -eu
/bin/busybox sh /case4-snapshot.sh published
/bin/busybox sh /case4-snapshot.sh midrun
echo COMPONENT_PHASE wait-build > /dev/console
while [ ! -e /output/build-controller.rc ]; do /bin/busybox sleep 0.05; done
[ "$(/bin/busybox cat /output/build-controller.rc)" = 0 ]
[ "$(/bin/busybox cat /output/build.done)" = 0 ]
/bin/busybox printf 'USECASE_JIT_DONE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_RELEASE ] || exit 125
/bin/busybox printf 'USECASE_JIT_CLOSE\n' > /dev/ttyS0
read -r reply < /dev/ttyS0
[ "$reply" = USECASE_JIT_CLOSED ] || exit 125
echo COMPONENT_PHASE build-complete > /dev/console
for app in nginx redis database; do
 echo COMPONENT_PHASE wait-client "$app" > /dev/console
 while [ ! -e /output/$app.client-rc ]; do /bin/busybox sleep 0.05; done
done
echo COMPONENT_PHASE clients-complete > /dev/console
/bin/busybox sh /case4-snapshot.sh before-withdraw
