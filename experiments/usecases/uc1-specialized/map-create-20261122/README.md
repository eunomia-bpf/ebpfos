# Replacing `map_create` and `bpf_ebpfos_x86_wbnoinvd` in a live system

This folder holds the committed records of use case A2 of [the use-case inventory](../../../docs/evaluation/use-cases.md#a2-replacing-map_create-and-bpf_ebpfos_x86_wbnoinvd-in-a-live-system): The retained live run (job 1832) returned -524 when replacing functions; a stock kernel offers no function-level replacement to compare against.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Configuration `config.json` and `operations-update-20261123/config.json`; `current-live.json`, `current-entry-operations.json` and `operations-refresh.json` in the folder hold the plans the jobs ran.
