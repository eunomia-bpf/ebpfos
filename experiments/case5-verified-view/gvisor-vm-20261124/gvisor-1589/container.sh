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
gvisor_start() {
 [ "$*" = "nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf" ] || { echo "$*" > /output/gvisor-unexpected-command; return 97; }
 $bb mkdir -p /gvisor /gvroot /output/runsc
 $bb mount -t ext4 -o ro /dev/vdb /gvisor || return 96
 $bb mount --rbind / /gvroot || return 95
 $bb mount --make-rprivate /gvroot
 $bb chroot /gvroot /gvisor/runsc --version > /output/runsc-version 2>&1
 runsc="$bb chroot /gvroot /gvisor/runsc --root=/tmp/runsc-state --network=host --ignore-cgroups --overlay2=none --debug-log=/output/runsc/"
 $runsc create --bundle /gvisor/bundle case5-nginx > /output/runsc-create.stdout 2> /output/runsc-create.stderr < /dev/null
 rc=$?; echo $rc > /output/runsc-create.rc; [ $rc -eq 0 ] || return $rc
 $runsc start case5-nginx > /output/runsc-start.stdout 2> /output/runsc-start.stderr < /dev/null
 rc=$?; echo $rc > /output/runsc-start.rc; [ $rc -eq 0 ] || return $rc
 i=0
 while [ $i -lt 600 ]; do
  if [ -s /tmp/nginx/nginx.pid ]; then
   if $bb --list | $bb grep -qx wget; then $bb wget -q -O /dev/null http://127.0.0.1:8080/ 2>/dev/null && break
   else break; fi
  fi
  $bb sleep 0.1; i=$((i+1))
 done
 echo $i > /output/gvisor-ready-polls
 $runsc state case5-nginx > /output/runsc-state.json 2>&1
 $runsc ps case5-nginx > /output/runsc-ps.txt 2>&1
 [ $i -lt 600 ]
}
gvisor_start "$@"
server=$?
echo "$server" > /output/container-server.rc
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs > /output/container.procs
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.threads > /output/container.threads
for pid in $($bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs); do
 $bb cat /proc/$pid/stat >> /output/container-descendants
 $bb cat /proc/$pid/task/$pid/children >> /output/container-descendants
done
$bb cat /proc/meminfo > /output/container-meminfo
/usr/bin/python3.12 /case5-view.py --guest-file-operations > /output/container-files.json 2> /output/container-files.stderr
echo $? > /output/container-files.rc
exit "$server"
