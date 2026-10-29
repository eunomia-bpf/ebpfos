# A2: ahead-of-time kernel image

The AOT image boots in KVM and matches separate native Linux boots on
BusyBox, syscalls, anonymous/COW page faults, context switches, direct `lcm`
calls and parallel SHA-256. The completed image records **148 verified,
2,460 trusted and 20,601 native** named ELF function definitions. Its image
table and CSV agree with the final ELF, excluding objtool's `__pfx_*` padding
labels. Counts include aliases and boot functions: the 148 verified names
share 101 independently exported bodies. The trusted tier has 2,460 bodies.
These are image counts, separate from WK's source catalog and census.

Every retained W2 compiled entry was offered to the exporter: 2,639 entry
points plus one exported internal member. The final link installs all 2,561
usable bodies. The remaining 79 source members retain their entire original
native bodies. Other source functions already declared native by W2 also
remain native. This completes the A2 link and boot experiment for the
available prepared source image; it does not establish an all-eBPF kernel
or a safety proof for trusted/native bodies.

## Linking and tiers

The build uses Clang `-ffunction-sections`. The shared compiler pass also
splits explicitly placed `.init.text` and `.ref.text` bodies. Kbuild captures
the native relocatable object before objtool, removes each replaced native
body, inserts A1's upstream-JIT ELF bytes under the same native symbol, and
runs the normal final objtool, kallsyms, BTF and boot-image link. Native
bindings, aliases and reserved entry padding remain intact. Native patch
records for removed instructions are removed; JIT patch records replace
them. Final objtool rebuilds unwind and instruction-patching tables over
both JIT and native code. No new dispatcher or call-path check is added.

Init sections retain the kernel's normal init range and freeing. The final
image's 1,748 init function definitions remain native because the retained
W2 prepared entry plan is explicitly after-initmem. The linker supports
supplied init-body replacements; the host replacement fixture exercises
that placement. The earlier identity image also boots with split init
sections. These facts do not claim JIT init-body execution in this run.

The production image loader tries the verifier first in KVM. Accepted bodies
supply the verified tier; successful trusted rewrite/fixup and JIT emission
supply the trusted tier. A rejection alone never upgrades a native body.
A1's exporter preserves symbolic native imports and BTF-ID operands. The
final linker resolves scalar IDs against native/final image BTF rather than
copying guest addresses or guest type IDs. Tier records are read-only image
data and CSV parts below 1 MB at
`/workspaces/aotlink-inputs/census-pilot/tiers*.csv`.

## Whole prepared-image gain and remaining native bodies

The [ranked failure table](failures.csv) retains the before/after classes.
The first full export used pahole 1.25 instead of W2's 1.31. Missing ordinary
variable BTF blocked 428 source entries. Restoring the encoder and its
existing global-variable feature removes all missing-variable-BTF failures.
Splitting the whole `.ref.text` family also recovers all three grouped
candidates. Together these generic changes grow the linked set from 2,144
to 2,561 bodies, a gain of 417 in the complete prepared-image run. Other
refusals explain why the gain is smaller than the original missing-variable
class; no per-function repair or per-site native call was added.

| Final native exception class | Source members |
|---|---:|
| Other loader or native-import preparation refusal | 44 |
| Upstream JIT export refuses an operand/instance-owned storage | 30 |
| Noreturn import not represented for objtool | 3 |
| Native function import preparation refusal | 1 |
| Exception table lacks a fixup relocation for objtool | 1 |

Raw loader output and `census-pilot/objects/functions.csv` retain the original
errors. These are declared native exceptions, not successful eBPF execution
or verifier acceptances. A1's [matched pilot](../a1/analysis.md) supplies the
preceding hundreds-of-functions milestone; this run consumes every prepared
source entry rather than selecting a new favorable subset.

## KVM comparisons and cost

The final measurements use three alternating native/AOT boot pairs for each
workload group, four vCPUs and 12 GiB per guest. All **69 comparisons match**
across the twelve boots. The call module invokes the statically replaced
`lcm` symbol using the same native caller in both images. The final call
module is rebuilt against this image; `vmlinux.symvers` supplies the native
exports despite Kbuild's missing full `Module.symvers` warning.

| Measurement | Native median | AOT median | Samples per arm |
|---|---:|---:|---:|
| getpid loop, ns/call | 62.49 | 68.79 | 21 |
| lcm loop, ns/call | 28.94 | 30.40 | 21 |
| Parallel 512 MiB hash job, ms | 207.49 | 261.38 | 9 |

Getpid includes its userspace loop. Lcm includes the shared kernel loop,
XOR and native `gcd` import; its first two samples per boot are excluded.
Hashing uses eight workers, four 16 MiB hashes per worker. The shared host
also runs other builds and guests. These windows show observed costs;
they do not isolate a JIT effect or establish statistical significance.
The [small CSV](runs.csv) keeps original units and unrounded medians.
Raw configs, serial output, workload results and timings are retained in
`results/aotlink-a2/final-boot/` and `final-extra-boot/`.

## Inputs, failures and earlier milestones

The final source is the retained A1 f8028eed89ee source with symbolic-origin
changes from kernel 01e888d2e074, AOTLINK's init tooling from bee26eb6c2df,
and the ref-section linker/modpost changes. This frozen image does not claim
execution of unrelated later kernel commits. Builds use Ubuntu Clang/LLD
18.1.3 and pahole 1.31. The source BPF inputs retain W2's 11a101e08056 source IR and actual compiler
recipe at `/workspaces/wk-inputs/w2-context/recipe.json`; they are not
attributed to a fresh compile of the later native/JIT source. The differential
claim is limited to the executed workloads. The matching native
image, raw native object, AOT image, manifest and tier CSVs remain under
`/workspaces/aotlink-inputs/census-pilot/`. [Config](config.json) records replay
commands and the original source/configuration inputs.

The first identity milestone used b0fb7a37c plus the two bee26eb6c host-tool
fixes and a larger configuration: 0 verified, 0 trusted and 53,060 native
names in 50,109 moved executable sections. Its twelve KVM boots match all
outputs. Native/identity medians were 157.65/213.27 ns getpid,
32.01/56.15 ns lcm and 416.02/523.84 ms hash. Those bodies remained native.
The subsequent first full JIT image also passes all 69 comparisons, with
146 verified, 2,045 trusted and 21,018 native names. Its costs remain in the
CSV under `jit-pahole125`. Configuration and host load differ between these
stages; their timing deltas are not a causal compiler comparison.

The failed defconfig pilot is retained in `jit-pilot-boot/`: census code used
`task_struct.rcu` offset 0x7f0 while that image used 0xb38, leading to a task
release panic. The matching configuration fixes that class without changing
individual functions. Failed links also retain stale native annotations,
incorrect BUG-record width, relocation-compaction errors and the attempted
cross-filesystem rename. The final linker uses native BTF record widths and
the upstream x86 decoder for retained PC-relative references. The native
baseline and AOT link both retain the three existing native KOperation
objtool warnings; this is not a warning-free-kernel claim.

## Validation and publication

`make test` passes: **1,661 host tests pass**, 11 skip and 100 guest tests
are deselected; **350 compiler tests pass**, with 199 unsupported.
The complete successful run is `results/aotlink-a2/make-test-completion.log`.
The ten focused A2 link/objtool controls and all final KVM comparisons pass.
Host fixtures are diagnostics rather than KVM execution evidence.

Earlier full runs retain component-inventory helper-renaming failures, then
three compiler repeat-pass failures in `test_btf_readonly_memory`,
`test_btf_renamed_functions` and `test_btf_unobserved_arguments`.
The generic repair marks generated byte-memory non-NULL requirements with
the existing inferred-contract attribute. This prevents a later read-only
pass from treating that generated requirement as an original source fact.
The three controls now converge without new executable instructions or LLVM
nonnull assumptions (`contract-origin-retry.log`). The repair is published
as parent `96fc100a01de`; it supplies no new whole-image admission claim.
An additional previously unregistered instruction-reader fixture still fails
its existing non-NULL expectation (`contract-origin-controls.log`); no passing
result is claimed for that diagnostic and its attempted registration was
removed. The successful full suite includes the registered controls.

The initial identity milestone was pushed as parent `8936bdc96b7e` with
kernel init tooling `bee26eb6c2df`. The ref-section linker/modpost fix is
published in kernel `a94c779a7a75`, before the parent gitlink. Frozen image
inputs retain the source scope stated above; that image does not gain
execution credit for unrelated inherited changes in the current kernel pin.
Earlier failed builds, tests and boots remain raw under
`results/aotlink-a2/`; no raw output was removed for publication.
