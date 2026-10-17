# Analysis

Measured raw is `results/proto-bound-entry-cost-20261015-01/`. Successful
final binding guests are `24-native` and `25-compiled`. Final attribution is
the completed `35-attribute`; the separate native oracle is `31-oracle`.
`attempts.csv` and the named raw directories preserve all preceding attempts.
The interrupted `30-oracle` produced no complete guest result and receives
no execution credit.

RT's retained native/compiled kernel logs in
`results/rt-busybox-random-link-20261015-02/{native,compiled}/kernel.log.gz`
show different final clocks: native TSC, compiled HPET after TSC skew. Joining
the retained original source/RNG timestamps splits compiled v1's interval
at the observer into median19,115/18,230 ns and v2 into19,260/18,305 ns;
the native halves are185/160 ns. These are overlapping instrumentation
intervals. Activation precedes their first timestamp and is excluded.

The same image's new clock controls and actual unchanged replacement reproduce
the HPET scale and show115 ns with the RNG observer on TSC. Native intervals
are230 ns on TSC and38.240 us on HPET with that observer; their fentry/fexit
brackets include observer transitions absent from the compiled inner clock.
The 256 observed RNG words produce exactly the corresponding native/BPF
pages, without assuming equal random words across guests. These intervals do not price
the original activation layer. Its ordinary tracing enter/exit guards are
measured separately on #63; the complete RT entry/trampoline is not isolated.
Neither the #63 result nor the pure fixture contracts are projected as a new
WK entry or as a whole-kernel performance estimate.

The publisher-only task grace period is valid for the tested task context,
non-sleeping calls and immutable version graphs. The timed adapter has no
per-call reader registration. Held calls and worker counts test that specific
schedule; finite tests alone are not a general retirement proof. No code
object is manually freed and no JIT code is generated or rewritten here.
Linux's normal program reference release and deferred freeing remain in use.

Preparation failures are retained in `attempts/`: the recurring BPF license
symbol/section name collision, an invalid attempt to replace uses of distinct
debug metadata, native/BPF wchar flags, x86 fentry attributes reaching BPF
emission, inaccessible `bpf_prog_get` module symbol (use the exported typed
getter), and shared-helper pointer descriptions. Loading an owned component
map initially refused its simultaneous user mapping; the corrected controller
uses the actual component context for inputs and output, disables user
mapping and allows initial external writers to drain before normal admission.
The first JIT-info read reused nonzero unrelated lengths with null pointers;
the corrected request initializes only the requested JIT fields. One completed
binding guest's immediate unload returned EBUSY due to deferred references;
the corrected guest retains the retries and unloads normally.

The first native direct control was hoisted out of its timing loop; its result
was rejected and a compiler barrier retains every call, without extra machine
instructions. Adding the two-scalar adapter required new matched guests.
The arithmetic-only BPF control was also hoisted; a compiler barrier and
noinline boundaries repair the final measured forms. A four-vCPU attribution
guest exhausted diagnostic sampling capacity; the corrected one-vCPU control
resets sample capacity before each window and records selected clocks.
The first one-vCPU oracle attempted TSC before calibration exposed its final
name; the revised controller retries ordinary selection rather than declaring
TSC reliable. The interrupted retry is not reported as execution evidence;
the later complete oracle does supply the separate native comparison.

The original argument-frame adapter costs about2.7 ns above its native scalar
control. The [typed direct-call follow-up](../../native-abi/link-call-directions/README.md)
removes that adapter by binding independently verified scalar globals, and
measures both call directions. No WK function count or whole-kernel speed
claim follows from either fixture.
