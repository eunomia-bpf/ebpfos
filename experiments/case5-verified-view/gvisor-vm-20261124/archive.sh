#!/bin/sh
# archive.sh ARM JOB RUN: copy the small per-run records next to results.csv (raw stays in the tree).
G=/workspaces/.agent-state/claude-sub/GVISOR; R=/workspaces/store/trees/edit-loop-native/raw/usecase-applications/$3; O=$G/$1-$2; T=/tmp/claude-gvisor-$2
mkdir -p $O $T; tar -xzf $R/run-output.tar.gz -C $T
cd $T; cp -r runsc $O/runsc-logs 2>/dev/null
for f in runsc-create.rc runsc-start.rc runsc-ps.txt runsc-state.json runsc-create.stderr gvisor-ready-polls stock-overlay.rc stock-overlay.insmod uname container-overlay.rc container-root.rc container-server.rc container-files.rc container-files.json container-descendants container.procs container.cgroup nginx.txt peer.txt database.txt nginx.client-rc peer.client-rc database.client-rc launch.rc midrun.integrity-rc after-withdraw.integrity-rc meminfo-before-apps container-meminfo; do [ -e $f ] && cp $f $O/; done
cp $R/case5-isolation-arm.json $R/container.sh $R/launch.sh $R/switch-metrics.json.gz $R/contention.json $R/pinning.json $O/
cp /workspaces/store/queue/job-$2/trials/*/receipt.json $O/queue-receipt.json 2>/dev/null; cp /workspaces/store/queue/job-$2/trials/*/request.json $O/queue-request.json
rm -rf $T
