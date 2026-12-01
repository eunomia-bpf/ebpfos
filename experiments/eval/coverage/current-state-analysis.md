# One real memory entry, with current full-source bodies

The focused comparison installs only `is_mergeable_anon_vma` from ordinary
`mm/vma.c`. Both original and revised bodies are the complete-source compiler
outputs already checked in EV16; the other 271 entries from EV17 remain native.
The controller, loader and manager are the exact earlier executed binaries,
recovered from EV17's archived guest inputs. No runtime is rebuilt against
another workstream's changing sources and no whole-image compiler batch runs.

The four observed guests select this one entry in the named memory worker
and its fork child during fixed-work phases. They record 12,928,000 entries,
12,927,460 paired spans and 540 context-switch-epoch exclusions. Identity
losses, unpaired exits, migrations and observer recursion misses are zero.
There are 32,768 retained state samples, at most 2,048 per state bucket
per CPU and body. Reservoir replacement counts are sampling, not missed calls.
[Counts](current-state-calls.csv), [observer misses](current-state-observer-misses.csv).

The four ordinary guests have no removable call observer. They establish
installed entries and fixed-job outcomes, not instrumented call counts.
Native observed controls select only the predicate. This experiment does not
increase subsystem coverage; the prior 272-installed/57-record-job-observed
result retains its own workload window and denominator.

Raw: `results/ev-eval-20261016-18/`. Eight serial KVM guests use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0 builds the C workload. The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged. This is partial native Linux with one compiled memory entry, not a whole eBPF kernel. No verifier semantics, budget, JIT or write authority changes.
