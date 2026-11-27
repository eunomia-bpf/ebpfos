set -u
bb=/bin/busybox
phase=$1
$bb cat /proc/uptime >> /output/phase-$phase.uptime
for app in nginx redis database; do
 {
  echo "application $app"
  echo "client_finished $([ -e /output/$app.client-rc ] && echo yes || echo no)"
  if [ -r /output/$app.client-pid ]; then
   client=$($bb cat /output/$app.client-pid)
   echo "client $client"
   $bb cat /proc/$client/stat 2>/dev/null || :
  fi
  for pid in $($bb cat /sys/fs/cgroup/case4-$app/cgroup.procs); do
   echo "server $pid"
   $bb cat /proc/$pid/stat 2>/dev/null || :
   for fd in /proc/$pid/fd/*; do
    echo "fd $pid ${fd##*/} $($bb readlink "$fd" 2>/dev/null)"
   done
  done
 } > /output/$app-$phase.snapshot
done
$bb cat /proc/stat > /output/$phase.stat
# A diagnostic: its exit code is recorded in $phase.integrity-rc and read
# later. Snapshot runs under `set -u` inside a hold that runs under `set -eu`,
# so an unguarded nonzero here aborted the whole live window - job 1675's
# before-withdraw HTTP probe was refused (nginx 155k of ~350k requests,
# pgbench wrote no tps, no `done`). The probe must never drive control flow.
case "$phase" in
 before-publication|published|before-withdraw|midrun|after-withdraw)
  $bb sh /case4-integrity.sh "$phase" || : ;;
esac

# Whiteout observation for the namei version: does a lookup of deleted.txt
# from inside a scope return ENOENT while the same name outside it is visible?
# Run from a child that moves itself into the named cgroup and execs busybox,
# exactly as in_server_scope does for the service starts. This is an
# observation, never a control-flow input: the status goes to whiteout.rc and
# nothing downstream reads it.
if [ "$phase" = midrun ]; then
 for entry in case4-build:/sys/fs/cgroup/case4-build case4-database:/sys/fs/cgroup/case4-database case4-build-path:/sys/fs/cgroup/case4-build/case4-build; do
  name=${entry%%:*}; group=${entry#*:}
  [ -d "$group" ] || continue
  {
   $bb sh -c 'echo 0 > "$1/cgroup.procs"; shift; exec "$@"'      sh "$group" $bb stat -c '%s %n' /tmp/nginx/html/deleted.txt
  } > /output/whiteout-$name.stdout 2> /output/whiteout-$name.stderr
  # Record the stat's own status; `|| :` would leave $? at 0 every time.
  echo "$name $?" >> /output/whiteout.rc
 done
fi
