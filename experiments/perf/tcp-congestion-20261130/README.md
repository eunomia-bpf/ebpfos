# Complete TCP congestion-control versions

This family selects complete upstream congestion-control implementations while nginx and Redis continue running. The CUBIC study observes callback/socket execution, all service windows and end-to-end checks under periodic packet buffering. The BBR records separately document socket-initialization selection and its prerequisites.

Job3035 publishes and restores six trusted CUBIC callbacks and one operations table. One candidate cong_avoid hit is attributed to a continuing nginx socket. All three service windows complete and all 12 metric rows remain in [results-3035.csv](results-3035.csv). The same cohort records 4 WAIT errors and 256 of 512 failed key checks; these are part of its measured outcome. Trusted execution provides isolation and is not a verifier proof. See [analysis.md](analysis.md) for every timing value, prior attempt and source variant.

Reproduce one CUBIC cohort with the retained callback and bootstrap packages:

```sh
python3 -m tools.eval.workloads.network --tree /workspaces/store/trees/edit-loop-native --applications /workspaces/store/apps/static --run tcp-cubic-example --image native --guest-vcpus 4 --memory-mib 4096 --package /workspaces/store/trees/edit-loop-native/raw/tcp-cubic-v6.12-20261130/corrected-composition/package --bootstrap-package /workspaces/store/trees/edit-loop-native/raw/case4-map-create-20261122/native --measured-window --switch-rounds 1 --rules 1 --switch-wait 30 --switch-hold 30 --seconds 30 --congestion-config experiments/perf/tcp-congestion-20261130/config.json --filter-buffer-us 20000 --capture-loader --witness --witness-function cubictcp_cong_avoid
```

Add `--dry-run` for host preparation. The 20,000-microsecond filter is periodic QEMU packet batching, not a constant-delay/rate/loss network model. Job3035 raw data is under `/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/tcp-cubic-v6.12-buffer20-r2-20261130`; the [analysis](analysis.md) records its exact trial, service rows and observed socket scope. BBR's separate [configuration](bbr-port-config.json) carries its complete command; a prepared configuration alone is not a completed service result.
