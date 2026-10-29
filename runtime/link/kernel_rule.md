# Late-binding rule objects

`kernel_rule.c` loads a verified rule program, creates its `bpf_link`, and
updates the program with optional compare-and-replace. Detach or last close
removes the rule. Pinning and inspection use the existing BPF interfaces.
The kernel implementation is `kernel/kernel/ebpfos/kernel_rule.c`.

A rule reads a read-only context of scalar identities and returns a prepared
set ID: zero or an unlisted ID is the empty set, and ID `i` selects entry
`i-1`. A set contains the versions in its generated operations maps. Versions
have no cgroup or object attachment. Alternative sets within one rule may
replace the same table. Separate rules own disjoint tables; an overlapping
rule refuses with `EBUSY` before publication. This preserves the existing L4
whole-table ownership limit; selected fields can be combined in one map.
There are at most 32 prepared sets per rule. Updating the program keeps these
sets and advances the epoch; creating or removing a rule advances it too.
Rule programs have no helpers or map inputs. External BTF data refuses at
link time, and the verifier refuses kfunc calls, so choices come from the
supplied context. Rules cannot use the trusted load path.

The kernel's decision record retains the exact rule generations and their
tables. A caller resolves once at its outer operation boundary, passes that
decision to inner bindings, and gives queued work a retained reference.
Queued callbacks can finish after update or detach. Work without a source
operation can resolve in its own context using `GFP_ATOMIC`.

`ebpfos_rule_cache` writes an owner's existing table pointer. Its initial
value is a table of typed resolver methods supplied by that owner. The first
method resolves and stores the selected table; subsequent calls use the
ordinary indirect call. The caller must hold its existing publication lock.
At a boundary with no operation in flight, `cache_quiescent` restores the
resolver table if the epoch changed. It does no work on ordinary calls.
The owner supplies the operation context at resolution; its object identity
and sampling hash stay stable across re-resolution.

This is the rule and cache mechanism, not general Linux lifecycle coverage.
The focused fixture supplies an operation mutex and an explicit safe
boundary, and passes its decision to an actual NET_RX NAPI callback. Task
syscall boundaries, arbitrary file/inode/socket/scheduler objects, shared
generated-table slots, and general work/timer/bio registration still need
their production integration. The existing L3 path remains until the rule
path covers it. The default context's process field identifies the parent
process; arbitrary process-subtree matching also remains to be implemented.
These limits keep L6 open in `docs/implementation.md`.
