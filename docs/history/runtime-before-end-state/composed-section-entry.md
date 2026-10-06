# Boot-patched alternatives in real-argument entries

The route frontend now accepts `--section-plugin` and `--section-features`,
then runs `--machine-plugin` and optional `--x86-plugin` in that order.
The existing U section pass selects the text variant patched at boot from
the guest's measured CPU features. P lowers the selected instructions.
Previously machine lowering replaced the alternative with a `cpu_feature`
import which this non-sleepable route could not load.

P's generic MC lifter now accepts volatile register-only MOV streams. Its
operand binding still rejects memory clobbers; the parsed instruction must
be an already supported MOV with register destination and register or
immediate source. Other volatile streams retain their existing lowering.
MOV changes neither memory nor flags and cannot fault. No kernel source
function, verifier semantics or limits changed; bytecode is not rewritten
after code generation.

## Measured result

The newest M2 accumulated cut on the pinned 1,031-function f696333e3 cohort
has **892 compiled / 221 actual admitted programs**: 115 source-bearing and
106 probe-only. Its admitted-name set is identical to the preceding 891-object
selection. The DWARF source audit follows synthetic specialization and is not
a proof for native arguments. One former loader success was an empty object.
Current inputs: `/workspaces/canonical/20261004-f696333e3/selected892-audited/`.
This round cited M2's census; it did not reload all 892 objects.

The normal native-cut splitter extracted `fault_in_kernel_space` (2422) and
`copy_from_kernel_nofault_allowed` (2541) from the pinned linked IR. Controls
and retries use the same units, BTF-generated stubs, ABI plugin and P plugin.
Both controls failed stock verification at the denied `cpu_feature` import.
The section-enabled retry admitted `fault_in_kernel_space`; the pointer query
still failed on `scalar_or_null` pointer arithmetic and was excluded.

A real four-vCPU, 3-GiB KVM diagnostic tried all **144** available real-argument
objects from the admitted set: **27 admitted / 117 rejected**. It exercised
25 providers and recorded 1,135 compiled calls with matching BusyBox output
and no fallback/import calls. Its exit was 1 because admission was incomplete.
All admitted names fit BTF except `slab_alloc_node`: **220/221** routable.

The final guest selected all 27 admitted route objects in one composed run:

- **27 composed / 23 exercised / 700 compiled calls**.
- **Zero native fallbacks and zero native-import calls**.
- BusyBox output identical to native: `first_divergence=-1`, guest exit 0.
- No trace drops or overruns; 700/52,472 traced calls ran compiled (1.334%).
- New `fault_in_kernel_space` provider: **228 compiled calls**, real u64
  address argument and boolean result through the BTF-generated stub.

Supporting census movement attributable to this rule is **892 -> 892 compiled,
221 -> 221 admitted**; the composed metric moves **26 -> 27 (+1)**.
The prior 891 -> 892 census gain is M2's separate `kernel_fpu_end` compilation,
which remains rejected. Call counts vary with scheduling. This is a bounded
BusyBox differential, not a proof over every possible native call.

The reused route image keeps the pinned source bodies with generated L1 glue,
but differs from the native census image. Route SHA-256:
`4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
No kernel rebuild or submodule change was made. Pointer copy-in, writeback
and arena rebinding are absent from the new scalar provider. Arena isolation
in other diagnostics is not verification.

## Evidence and handoff

Raw evidence: `results/r-section-entry-20261004/`:

- `features/guest.log` and `feature-bits.tsv`: actual four-vCPU route guest
  CPU features, captured using the existing feature tool.
- `control/console.log`, `all-available/console.log`, `final/console.log`.
- `final/calls.tsv`: each provider's count. The first provider record was
  interrupted by TSC printk on console lines 560-562; its 12 calls are visible
  in the split record, and all 27 rows sum to the guest's 700-call aggregate.
- `objects.sha256`, `selection-comparison.txt`, host differential/test logs.

M2/S can select the new object alongside the existing providers from
`.build/r-f696-route/section-entry/objects-144/`, or use the final admitted
directory `results/r-section-entry-20261004/current-selection/admitted-objects/`.
The two normal units, section/P plugins and control objects are in the reused
`.build/r-f696-route/section-entry/`; generated IR stays out of `results/`.
Host verification: the volatile-MOV native differential matched 1,028 inputs
for each register width and a selected-alternative immediate; negative tests
retain volatile arithmetic and memory clobbers. The 25 entry tests also pass.
