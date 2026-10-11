# Result and measured scope

This question was unmeasured in the existing prototypes. `percpu-migration`
tested retained pointers across task migration, `percpu-context-exclusion`
tested local interference, and `layout-user-publication` tested publication
of every accessor for one record. This control holds accessor publication
complete and varies the population covered by migration during CPU hotplug.

CPU 3 is offline during every publication; possible CPUs remain `0-3` while
online CPUs are `0-2`. A real `BPF_MAP_TYPE_PERCPU_ARRAY` retains four slots
under one original map descriptor. Each trial's original calls finish before
offlining. The online-only policy executes the admitted field swap locally
on CPUs 0, 1 and 2. The all-possible policy executes the same swap on CPU 2
with explicit destination slots 0–3, including offline CPU 3, using stock
`bpf_map_lookup_percpu_elem`. It makes no map update during migration.
Both scalar accessors attach before CPU 3 is brought online. Later calls run
on their designated CPUs, checked through `bpf_get_smp_processor_id` or
native `sched_getcpu`. Every call finishes before a manager operation.

| Policy, per guest | Trials | Slots matching unchanged history | Wrong resumed CPU 3 records | Migrations |
|---|---:|---:|---:|---:|
| No replacement | 16 | 64/64 | 0 | 0 |
| Online slots only | 16 | 48/64 | 16 | 48 |
| All possible slots | 16 | 64/64 | 0 | 64 |

Trial 0's CPU 3 starts at counter 193 / marker 1129. The original increment
of 1 returns 194. In the online-only policy, new code adds 3 at the unchanged
marker's offset and returns 1132; its reader returns 1146 including bias.
The physical record is counter 194 / marker 1132. The unchanged and
all-possible controls return counter 197 / reader 211, retain marker 1129,
and accumulate sum 391 rather than 1326. Both helpers report new generation
in the failing policy: publishing all code does not repair an omitted slot.

`extract.py` independently derives every field in 384 combined CPU rows,
2,688 stage rows and 416 CPU-transition rows, then compares native/JIT
records exactly. It also compares each policy with the actual unchanged
history, confirms shared map IDs and zero attach/close errors, and extracts
65 actual load verdicts and public JIT lengths. Per guest there are 48 CPU
offline/online cycles, 384 source calls, 768 helper calls and 112 migrations;
16 migrations per guest target offline CPU 3. `hotplug.csv.execution_cpu`
is the last program invocation's CPU; on offline/online rows it does not
describe the manager's current CPU. No timings are claimed.

Clang 18.1.3 builds native C and BPF v3, and Clang C++ controls libbpf's C API.
QEMU 8.2.2 uses KVM, host CPU, four vCPUs and 1 GiB. Both guests reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This existing image contains project services, but ordinary TC execution,
per-CPU map helpers and BPF-to-BPF replacement use the stock verifier/JIT.
No image, kernel, verifier or product change is made. The base is 182 BPF
instructions / 846 JIT bytes / three functions, processed 134 instructions
and ten states. Each writer is 49 instructions / 232 JIT bytes, processed 33
instructions / two states; each reader is 41 / 201, processed 25 / two states.
All logs retain the unchanged one-million-instruction work limit.

Compressed raw under `results/proto-percpu-layout-population-20261011-01/`
includes both serial streams and guest archives, controllers and sources,
compiler output, object BTF/IR, actual admitted bytecode/JIT, complete
verifier logs, CPU lists, kernel versions/configuration and commands.
The first build and both boots complete with controller exit 0. Neither
guest loads a module; the compiled path never calls its native C oracle.

The migration is hand-specified fixture C; native records are an explicit
four-element array, not native Linux per-CPU allocations. The compiled
path does exercise actual per-CPU map selection and offline-slot lifetime.
This bounded schedule establishes no general migration generator, type-user
discovery, entry exclusion, concurrent hotplug synchronization, typed-store
authority or KOperation producer. The next distinct question is migration
failure after a CPU's storage has been allocated or retired during the
population walk; concurrent population changes remain unmeasured.
