#!/bin/sh
# Component version of task_rule_resolve (rule_tasks.c) for the running AOT image: a task whose
# decision supplies no system-call table of its own dispatches through sys_call_table itself.
set -e
cd "$(dirname "$0")/../.."
python3 tools/eval/composition/source.py --tree /workspaces/store/trees/edit-loop-native --image aot \
  --out /workspaces/store/trees/edit-loop-native/raw/aot-cost-20261201/version \
  --definitions experiments/aot-cost-20261201 --function task_rule_resolve \
  --source kernel/ebpfos/rule_tasks.c --recipe kernel/ebpfos/.rule_tasks.o.cmd
