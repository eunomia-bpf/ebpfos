# Per-service slab free zeroing (job 3073)

This folder holds the committed records of use case B2 of [the use-case inventory](../../../docs/evaluation/use-cases.md#b2-per-service-slab-free-zeroing-job-3073): The slab free path zeroes freed objects for every service on the machine; a stock kernel cannot give the zeroing to one service only.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Component source `slab_free.c` (committed) packaged with `tools/eval/composition/source.py` against `mm/slub.c`; package path in `config.json`; raw output `raw/driver-upgrade/slab-free-zeroing-20261130`. Docs figure data: `docs/paper-1201/figures/slab_zeroing.csv`.
