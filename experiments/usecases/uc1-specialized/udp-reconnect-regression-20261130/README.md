# Upstream fixes published to one workload

This folder holds the committed records of use case A5 of [the use-case inventory](../../../docs/evaluation/use-cases.md#a5-upstream-fixes-published-to-one-workload): An upstream fix dated after the frozen kernel's tag reaches a machine only through a new kernel; the fixed workload's neighbours would be changed too.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed: `ext4_block_write_begin.c`, `udp_lib_hash4.c`, `__release_sock.c`, each folder's `config.json`; producer `tools/eval/composition/source.py --source <file>.c --recipe <.o.cmd> --function <root>` (lines in each analysis), driver `tools/eval/workloads/network.py`.
