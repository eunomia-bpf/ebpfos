# BIND DNS over TCP

This folder holds the committed records of use case C8 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c8-bind-dns-over-tcp): Same as C7 for BIND 9.18.39 (4 worker threads).

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

`python3 tools/eval/workloads/nginx.py --tree <T> --package <T>/raw/dns-tcp-20261130/component/package --out <T>/raw/bind-tcp-20261201/preflight --server bind --preflight` (T is `/workspaces/store/trees/edit-loop-native`); `--cohort` for the five pairs.
