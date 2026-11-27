# R9 diagnostic tail, without changing proof resources

The r9 ordinary controls reject receive/send, but their level15 fixed
verbose logs fill the existing16MiB buffer before the terminal instruction.
The frozen kernel's kernel/bpf/log.c supports circular logs when bit8
BPF_LOG_FIXED is absent. Level7 keeps the same verbosity/stats and16MiB
allocation while retaining the end. The truncated beginning must remain
explicitly incomplete; a tail is not complete site evidence.

The standalone report already has a log_level config field but replay
hardcoded15. Commit7707f6a55f makes replay honor that field, default15.
Use r9-tail-site-config.json with7 to diagnose the named missing-terminal
collection problem on the same1964 objects. Retain the ordinary exporter's
own separate level4 logs and all prior results. No new compiled version,
application run, publication, CPU/memory proof budget or admission rule.
