# Retire the completed scheduler bootstrap build

Removed the completed000746Z WK build tree: **7 files/links, 4,554,752 allocated file bytes**. [Exact paths and hashes](wk-bootstrap-retirement-20261016T0213Z.csv). The per-CPU bootstrap's [analysis](wk-sched-compiler-refresh-20261016T000746Z/cpu-instance-handoff.md) and adjacent CSV both match pushed origin/main before removal; its registry/BTF/limit readbacks and failed host reader remain in the cited raw run. The compiled metadata reader, BusyBox filesystem copy and initramfs are rebuildable. The init, bootstrap serial and parent controller log are additionally compressed in this retirement receipt. No second archive of binaries or canonical IR/BTF/image is made.

Fresh process commands, working directories, open descriptors/mappings and build/result symlinks show no reader of this exact retired tree. Full143402Z, BusyBox235314Z and scheduler013806Z builds, comparison payloads, complete778-function source archive and the new durable borrowed image view remain. The image link itself is unlinked; its provider and shared tools are never removed. Zero compiler/KVM calls, new admissions or runtime entries.

Raw executed collector and receipt: `results/wk-20261015T143402Z/bootstrap-retirement-0213Z/`.
