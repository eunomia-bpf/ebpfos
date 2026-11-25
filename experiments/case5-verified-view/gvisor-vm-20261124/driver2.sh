#!/bin/sh
# Starts this lane's queued guests one at a time; stops starting at 00:40 UTC.
G=/workspaces/.agent-state/claude-sub/GVISOR
Q="pueue -c /workspaces/store/queue/pueue.yml"
STOP=$(date -u -d '2026-11-25 00:36' +%s)
waitjob() { while $Q status 2>/dev/null | grep -E "^ *$1 " | grep -qE "Running|Queued"; do sleep 5; done; $Q status 2>/dev/null | grep -E "^ *$1 " | cut -c1-40 >> $G/driver.log; }
cd /workspaces/repository
while kill -0 1008027 2>/dev/null; do sleep 5; done
for spec in "gvisor 04" "native-control 04" "vm-stock 04" "gvisor 05" "native-control 05" "vm-stock 05" "gvisor 06" "native-control 06" "vm-stock 06"; do
 set -- $spec
 while [ -e /workspaces/.agent-state/coordinator/quiet.lock ]; do sleep 10; done
 while [ "$(free -g | awk '/^Mem/{print $7}')" -lt 6 ]; do sleep 10; done
 [ "$(date -u +%s)" -lt "$STOP" ] || { echo "stop-start-deadline $(date -u +%T)" >> $G/driver.log; break; }
 J=$(python3 -m tools.jobs submit --kvm --lane CLAUDE-GVISOR --cwd /workspaces/repository --memory-gib 4 -- python3 experiments/case5-verified-view/gvisor-vm-20261124/gvisor_vm.py --arm $1 --run 20261125-will-case5-$1-$2)
 ID=$(echo "$J" | python3 -c "import json,sys;print(json.load(sys.stdin)['job'])")
 echo "$1 $2 job=$ID start=$(date -u +%T)" >> $G/driver.log
 $Q start $ID > /dev/null
 sleep 3
 waitjob $ID
done
echo "driver-end $(date -u +%T)" >> $G/driver.log
