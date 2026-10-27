# Component seeds and inline entry points

RT implements the first component-discovery step of the October 27 component
plan in the shared LLVM reader and `runtime.link.api.Components`. The one RT
command exposes `components discover` and `components list`; the existing
Session API and journal execution behavior are unchanged. This is host
analysis, with zero KVM runs, zero kernel links and zero new eBPF admissions.
The BPF-object loader and component link/bind/update/unlink interface remain
pending; this catalog does not substitute for those operations.

## Result

[Coverage](coverage.csv) records 369 operations-table instances (362 have
members), covering 2,164 distinct functions and requiring 1,226 distinct entry
points. The 57 syscall groups cover 1,388 functions and require 371 entry
points. The other candidate granularities are 972 compile-unit objects and
114 source directories. Each covers all 34,170 source functions represented
by the IR and its debug scopes: 20,965 emitted definitions and 13,205 additional
inline source identities. These granularities overlap and their coverage must
not be added. The canonical input is unchanged. Every catalog component is
explicitly marked non-replaceable: the current replaceable count and functions
covered by replaceable components are both zero.

[Every component](components.csv) has its member, entry, import and uncertainty
counts. [Inline entry counts](inline-entries.csv) show outside inline holders
for 80 operations-table components and 24 syscall groups. For example, the
compiler control retains a method in an operations table and also inlines it
into an outside caller: that caller is an extra entry point. Internal helpers
need no separate patchable entry. A helper reached from two components remains
shared and appears as an import rather than being assigned to either one.

## Analysis

The C++ reader reads actual constant operations structures, recursively
including nested arrays, and retains their structure names, slot paths and
function bindings. Syscall tables contribute entries grouped by defining
compile unit. Objects come from debug compile units; directories come from
source declarations. Objects are not labelled Kconfig features. There is no
hand-written component or method list.

For each candidate granularity, seed ownership stops incoming propagation.
Other nodes take the meet of all incoming path owners. A node changes at most
twice, from unseen to one component and then to shared; propagation is linear
in graph vertices and edges. Overlapping seeds remain shared for propagation,
while each declared table retains its own seed bindings. Inner component seeds
start their own boundary. Address-taken functions and functions without callers
have external incoming paths. Debug inline chains add source call edges and
retain the actual IR holder. A real compiler control and 2,000 independently
walked graphs cover cycles, overlapping seeds, outside paths and sharing.

Indirect calls use an explicitly labelled signature over-approximation of
address-taken IR definitions, with open-site counts retained. This is not a
closed-target proof. Assembly calls and final ELF inline ranges are not
resolved by this step. Debug-only function identities do not claim independent
native symbols. Owned types are explicitly incomplete and empty; the reader
does not grant write authority from grouping. Kconfig attribution, final native
inline/entry coverage, complete type writers and allocators, and profile-based
boundary refinement remain to be joined before replacement coverage can rise.
The saved catalog states each of these limits rather than implying a complete
component partition is ready to publish.

## Verification and reproduction

[Controls](controls.csv) records 65 host tests plus seven subtests passing,
including the new graph oracle, actual optimized C/LLVM inline fixture, library
round trip and `rt components list` command round trip, and existing link-unit,
census, named-cohort and object-admission controls. No tests skip. The initial
system Python lacked pytest; the repository test environment at
`/var/tmp/orgt-venv/bin/python` runs the successful checks.

[Frozen names](frozen-names.csv) runs discovery against all 3,707 old and all
1,997 latest frozen names. The stock LLVM symbol reader and the catalog each
retain every name, with zero losses. This is a source-name preservation check,
not an admission or in-place binding replay. Source bodies, entry planning and
compiler lowering are unchanged. No loss or gain in actual bindings is claimed.

[Config](config.json) gives the exact command, compiler (Clang/LLVM 18.1.3),
canonical input, inferred source root and host duration. The final build and
whole-image analysis take 30.55 seconds together; that is host analysis time,
not link or call performance. [Inputs](inputs.csv) records input/source hashes.
The canonical IR and frozen lists already reside under `/workspaces`; generated
readers and test scratch reside under `/var/tmp`. Starts have 22 and 24 GB
available, above the 6 GB rule.

Raw evidence is `results/rt-component-discovery-20261027-01/` (untracked):
`canonical/catalog.json.gz` and `first-canonical.log` retain the initial complete
pass; `final/catalog.json.gz`, `final/coverage.csv`, `final-measurement.json`,
`stock-symbols.txt.gz`, the frozen loss files, `tests.log`, memory snapshots and
`reader-sources.tar.gz` retain the final result. The saved measurement and
publication scripts are diagnostic orchestration only. An attempted gdb stack
read found gdb unavailable; a later TERM attempt found the initial reader
already exited successfully and changed no process. Neither is a compiler or
verifier rejection. Raw output is retained after publication.

Use `python3 tools/rt.py components discover --help` and
`python3 tools/rt.py components list --help`, or import `Components` from
`runtime.link.api`. List the saved catalog with
`python3 tools/rt.py components list --catalog
results/rt-component-discovery-20261027-01/final/catalog.json.gz --kind operations`.

Next: recover the configured image's Kbuild declarations for feature groups,
join complete type effects and native inline holders, then connect complete
component versions to the libbpf entry-link interface. Per-process caller
chains are dropped; selection remains at component entry points.
