# The first map was not the arena map

A loader must bind a map by the role the program actually references. Array order does not define that role, and a one-map fixture can conceal a wrong assumption.

## What happened

On 2026-09-20 [commit f828df20](https://github.com/eunomia-bpf/ebpfos/commit/f828df20) found the service naming maps[0], while create_arena_map placed the actual BPF_ARENA last: maps[2] in the canonical three-map request. [commit 96e97d12](https://github.com/eunomia-bpf/ebpfos/commit/96e97d12) records real four-vCPU tests with three entries and the last referenced slot, at 9 and 1,345 functions; both would have been refused by the first-slot assumption. These were placement diagnostics, not Linux workload execution.

On October 2 the [arena ABI record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m2-busybox-set/arena-kfunc-btf.md) found a second convention error: the F guest loader assigned an arena user base only to a map named `arena`. The emitted `ebpfos_component_arena` therefore reached the stock user-address requirement. Selecting arena maps by their actual type and supplying the established base allowed kfunc resolution/map creation; the same saved `ethtool_aggregate_rmon_stats` object then failed indirect callx opcode 0x8d at instruction 86, with no admission. Raw `results/m2-arena-kfunc-btf-20261002/loader-map-base/guest.log`. A renamed fixture would conceal the loader’s role error; inspecting map type repairs it cheaply without changing source state or stock rules. If several maps have that type, type alone still does not identify an instruction’s referenced map: the actual relocation/binding remains necessary. Test both names and declaration order. The arena route is retired under [design](../design.md); this failure retains no current compatibility requirement or performance credit.

## Root cause

The service substituted a positional convention for the request’s explicit map binding (directly documented by the fixes).

## Options and trade-offs

A fixed index simplifies fixtures but misbinds multi-map programs. Following the actual ELF/load relocation and explicit map reference preserves program state and is inexpensive compared with compilation. Rejecting unsupported map kinds is honest but narrows coverage; renaming every map as an arena changes storage semantics. Current compiled components still need correct map binding; no performance gain was measured.

## Decision and rule location

[Design compiled runtime and Compilation](../design.md) requires actual component state and source operations; [AGENTS.md](../../AGENTS.md) forbids private caches. Preserve the binding lesson without reviving the old placement interface.

## Notice it early

Use at least two differently typed maps and reorder declarations. Check the map the emitted instruction references, not merely which FD was created first.
