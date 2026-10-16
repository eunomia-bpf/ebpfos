# A live library allocation survives publication and restoration

Twelve guests keep one process and libsodium allocation alive through a
million-update stream, controlled publications, refused replacements and
native restoration. Six compiled guests make 72 loaded requests: 66 true
retargets and 6 unchanged warm-start selections. Six initial publications
occur before the loaded loop and are separate. Ordinary true-retarget medians
are 17.411/22.295 ms for locked and 14.977/18.046 ms for explicit
unlock; each median uses11 changes. These durations include cold transport,
publication and grace waits, not just stopped-CPU time.
[Request classification](sodium-summary.csv), [all requests](sodium-requests.csv),
[verification/load duration](sodium-loads.csv).

The stream continues across updates; six held operations per guest span
controlled selections and a seventh spans native-code restoration. Two extra
operations/batches run after rejection before a healthy publication.
[Application overlap](sodium-overlap.csv), [heartbeat gaps](sodium-disruption.csv),
[post-refusal ordering](sodium-work-order.csv). Transaction probes record one
of 64 plus block maxima. Overlap and maxima do not establish a causal latency
bound or absence of every short disruption. Stable batch benefit excludes
these controlled pauses.

Code is restored while the allocation is writable, then the same process
finishes the operation and reads its data through the public API. All
78 entry-byte observations match. The selected page stays
allocated until explicit library free. This is bounded data continuity;
whole-call epoch consistency, physical retirement, arbitrary migration and
state recovery remain open. Published graphs stay retained; earlier late-limit
ENOMEM after restored memory code remains.

Raw: `results/ev-eval-20261016-22/`. Twelve real serial KVM guests (six per
configuration) use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB
and actual TSC readbacks. Image SHA256:
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`.
Kernel/source tools are Clang/LLD 18.1.3; the C client uses GCC 13.3.0.
The selected original/revised memory objects are EV16's complete-source
BPFv3 emissions (220/279 processed instructions, 508/720 JIT bytes). The
controller, manager and those bodies are retained EV19 inputs, with only the
manifest narrowed to one entry. New C client/removable counter use the public
API of unmodified Ubuntu libsodium 1.0.18-1ubuntu0.24.04.1 binary/header packages;
no packages are installed on the host. The prebuilt library's compiler is not
established by its stripped ELF. Actual packages, loaded library, dependencies,
build commands, frozen binaries and guest inputs are retained.

The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
are unchanged. No whole-image batch, new native registration, kernel,
verifier/JIT/budget/authority or runtime-product change. This remains partial
native Linux with the open native boundary, not a complete eBPF subsystem.
[Runner](../sodium_run.py), [reader](../sodium_report.py),
[C client](../usefulness/sodium_live.c). The guarded API's
[primary documentation](https://doc.libsodium.org/memory_management) describes
its page protections, locking and public unlock operation.
