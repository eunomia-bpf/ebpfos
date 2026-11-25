#!/bin/sh
# commit.sh "subject": private-index commit of this directory's records.
G=/workspaces/.agent-state/claude-sub/GVISOR; cd $G
python3 summarize.py > /dev/null; python3 assemble.py "$(cat remaining.txt)" > /dev/null
grep -o "^[a-z-]* [0-9]* job=[0-9]*" driver.log | while read arm round job; do J=${job#job=}; R=20261125-will-case5-$arm-$round; [ -d $G/$arm-$J ] && continue; [ -e /workspaces/store/trees/edit-loop-native/raw/usecase-applications/$R/switch-metrics.json.gz ] || continue; sh archive.sh $arm $J $R; done
FILES="analysis.md stock-sha256.txt stock-CHECKSUMS.txt results.csv summarize.py assemble.py archive.sh commit.sh driver.sh driver2.sh driver.log remaining.txt gvisor_vm.py gvisor-disk.json $(find gvisor-1* vm-stock-1* native-control-1* -type f | sort | tr '\n' ' ')"
IDX=/tmp/idx.gvisor.$$
cd /workspaces/repository; for t in 1 2 3 4; do git fetch -q origin; BASE=$(git rev-parse origin/main); rm -f $IDX; GIT_INDEX_FILE=$IDX git read-tree $BASE
 for f in $FILES; do printf '100644 %s\t%s\n' "$(git hash-object -w $G/$f)" "experiments/case5-verified-view/gvisor-vm-20261124/$f"; done | GIT_INDEX_FILE=$IDX git update-index --index-info
 C=$(printf '%s\n' "CLAUDE-GVISOR: $1" | git commit-tree $(GIT_INDEX_FILE=$IDX git write-tree) -p $BASE); git push -q origin $C:main 2>/dev/null && { echo "commit=$C $(date -u +%T)" >> $G/commits.log; break; }; done
rm -f $IDX
