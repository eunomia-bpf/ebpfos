# Component program contexts

Question: can component loading and AOT export retain the program type,
argument contract and sleepability used by individual loads, without changing
verifier rules?

The loader previously registered every section as tracing/replacement. The AOT
exporter instead forced every object to syscall type and supplied its sleepable
flag. Both routes could overwrite the context described by an ELF entry. The
fix keeps libbpf's section preparation and runs component metadata preparation
after it through a generic per-program callback. Each callback carries its own
entry record instead of searching the global program list. Only the compiler's
`component/` section installs the native replacement handler. Native entries
keep their original target BTF, and normal verification precedes trusted retry.
Receipts retain the effective load context for diagnosing this observed bug.
No verifier rule, source instruction or call-path check changes.
U's earlier [full-width context-slot repair](../../../experiments/u-verifier/x4-context-slots/analysis.md)
is already present in the compiler; this experiment does not attribute that
repair to PCTX or remeasure its coverage.

Setup: [config.json](config.json) records the actual retained VERIFY3 Linux
7.1.8 image, its configuration and guest version. This is not a kernel built
from the moving shared checkout. The guest verifier is unchanged. Clang 18
builds the purpose-built BPF inputs; host cc and current source-built libbpf
build the loaders. KVM uses four vCPUs and 2048 MiB. Prepared inputs are in
`/workspaces/VERIFIER-inputs/build`; raw guest output is retained under
`results/pctx-program-context/kvm-entry-final/`. [Results](results.csv) records
focused verdicts, without a coverage measurement.

| Check | Result |
| --- | --- |
| Builtin and component section types survive callback installation | Pass |
| Individual and bundled syscall, raw-tracepoint, typed tracing and replacement contexts match | Pass |
| Syscall sleepability and native target BTF remain unchanged | Pass |
| Clone callbacks, including clearing a hook after initial load, preserve section preparation | Pass |
| Syscall entry and its clone execute with the expected result | Pass |
| Narrow native-pointer-slot access rejects normal verification | Pass |
| The rejecting entry alone takes the trusted retry; sibling contexts stay unchanged | Pass |
| Production AOT exporter preserves the same per-entry verdicts | Pass |
| Complete `make test` | Pass |

The test fixtures preserve their real section declarations. The native
replacement control retains a matching `nr_running` source prototype and
call, but its body is purpose-built: this does not prove the Linux scheduler
body. The tracing control reads a native pointer slot and preserves the
verifier's full-width rule; it does not establish the pointee's lifetime or
execute the Linux function. Raw tracepoint cases are load controls because
this guest does not support their test-run request. Syscall controls execute.
The complete host and compiler suite passed before the final removal of a
userspace setter restriction; the final unit and KVM checks cover that
configuration extension and final entry-record binding. The shared full-suite repairs retain cached pipeline
errors across context migration and use genuine BPF input in the AOT fixture.
The setup attempts and their raw failures remain in the config and results
folder; none is reported as a passing check.

Conclusion: the loader mechanism now preserves the tested original contexts
across individual, component and AOT paths, with no verifier relaxation.
The program_context problem remains open: only MEASURE may compare all
accepted individual functions with their resident component copies on matched
current inputs.
The incompatible historical populations are not a completion oracle. No
whole-image parity or coverage gain is claimed. The standing VERIFIER workstream
continues this problem. [Handoff](handoff.md) records that comparison.
