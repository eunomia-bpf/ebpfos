# Unbound DNS over TCP

This folder holds the committed records of use case C7 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c7-unbound-dns-over-tcp): A stock kernel delivers every DNS-over-TCP query of a local authoritative record to the user-space resolver for parsing and answering.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

**Reproduce.**

```sh
python3 tools/eval/workloads/nginx.py --tree /workspaces/store/trees/edit-loop-native --package /workspaces/store/trees/edit-loop-native/raw/dns-tcp-20261130/component/package --out <out> --server unbound --preflight
```

The producer prepares the two roots with `--protocol dns-tcp`; `--cohort` runs the five pairs and `--prepare-only` checks the launch on the host.
