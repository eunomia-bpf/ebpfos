set +e
bb=/bin/busybox
$bb mount --make-rprivate /
echo case5-lower-original > /service-data/nginx/lower-before
$bb mkdir -p /service-data/container-upper /service-data/container-work /service-data/container-merged
$bb mount -t overlay overlay -o lowerdir=/service-data/nginx,upperdir=/service-data/container-upper,workdir=/service-data/container-work /service-data/container-merged
echo $? > /output/container-overlay.rc
$bb mount --bind /service-data/container-merged /service-data/nginx
echo $? > /output/container-root.rc
$bb cat /proc/self/cgroup > /output/container.cgroup
$bb cat /proc/self/mountinfo > /output/container.mountinfo
"$@"
server=$?
echo "$server" > /output/container-server.rc
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs > /output/container.procs
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.threads > /output/container.threads
for pid in $($bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs); do
 $bb cat /proc/$pid/stat >> /output/container-descendants
 $bb cat /proc/$pid/task/$pid/children >> /output/container-descendants
done
/usr/bin/python3.12 /case5-view.py --guest-file-operations > /output/container-files.json 2> /output/container-files.stderr
echo $? > /output/container-files.rc
echo CASE5_TEST memfd_pos > /dev/console
/bin/busybox timeout 40 /kst/memfd_pos > /output/memfd_pos.out 2>&1
test_rc=$?
echo "$test_rc" > /output/memfd_pos.rc
echo CASE5_TEST_DONE memfd_pos "$test_rc" > /dev/console
exit "$server"
