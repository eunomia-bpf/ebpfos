# Preserve original entry addresses in AOT packaging

## Question

Can the existing compiler address-import rule preserve an original Linux
function's address when its translated definition is also in the unit, so
rung-1 bodies load and export through the matching KVM guest?

## Setup

TEST's rung-1 source preparation completed, but production AOT export returned
ENOENT after successful loads (`jit_error=0`). The retained baseline is
`results/test-image-function-rerun/aot/compile-01-minimal/verification-kvm/batch-001/run-output.tar.gz`.
Its object rows include `do_restart_poll` and `pcpu_get_vm_areas`; their
address operands were emitted as `BPF_PSEUDO_FUNC` references to the translated
entry. Linux uses these addresses as original function identities. A local
translated subprogram reference loses that binding. The old matching guest
also lacks the later singleton subprogram export fix; this compiler repair
requires no guest substitution or kernel rebuild.

The existing `importNativeFunctionAddresses` implementation now accepts the
original entry already identified by census packaging's `--native-entry`.
It applies the same const-void native-symbol import used for declaration
addresses to non-call operands of that definition and its aliases. Direct
calls retain their typed translated function, compiler-private definitions
retain local BPF references, and alias/ifunc/block-address structural operands
remain functions. Original definition names are literal ELF names, including
triple underscores; marked import declarations keep their established naming
rule. There is no new entry filter, runtime instruction, boundary call or
parallel lowering pipeline.

The existing focused unit item is extended; no test item is added. The real
cases reuse retained lowered UNITS inputs, the existing packager/backend and
production AOT exporter/cache. Both use the original minimal native object,
configuration and Linux 7.1.8 #32, October 31 01:16:31 UTC guest, host CPU and
2048 MiB, with sufficient available memory checked before launch. Tools are
built from shared working sources with existing dependency drafts, not a
clean HEAD cohort. The backend is the prepared modified upstream LLVM 18.1.3.
[config.json](config.json) retains tool/input identities and commands.

## Results

| Check | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Existing unit with recorded old packager | Fails at missing original-entry symbol tag | `native-self-address-before-unit.log` |
| Current address, alias, direct-call, private-helper and literal-name controls | Pass; block-address and ifunc controls validate IR only | `native-self-address-unit-ready.log` |
| Existing source-import test module | Pass, including companion alias/declaration/closure/bookkeeping controls | `native-self-address-imports-unit.log` |
| Actual `do_restart_poll` load/export | Trusted load succeeds; AOT object has `R_X86_64_64 do_restart_poll` | `native-self-address-rung1-kvm/` |
| Final combined-export initial launch | Setup failure before guest start: transient shared QEMU raw-drive serial syntax | `native-self-address-rung1-final-kvm.log` |
| Corrected launch, actual `pcpu_get_vm_areas` load/export | Trusted load succeeds; AOT object has `R_X86_64_64 pcpu_get_vm_areas`; identical earlier poll export reused from cache | `native-self-address-rung1-final-retry-kvm/` |
| Complete executable BPF sections and carried native sequence records | Byte-identical before and after packaging | `native-self-address-final-body-identity.log` |
| Latest literal-name-preserving packager, both real inputs | Complete output ELF identical to inputs with successful KVM export evidence | `native-self-address-ready-identity.log` |

[results.csv](results.csv) records the verdicts. The first actual poll run and
fresh per-CPU run retain ordinary verifier rejection (-13), followed by
successful trusted-tier load/export. The final retry's pending plan contains
only the per-CPU body; its manifest includes the cached actual poll export.
Both resulting objects retain relocations to their original native symbols.
The shared guest-launch syntax was corrected by its owning workstream; COMPILER
changed no guest-launch implementation. Its failed setup remains evidence,
with no guest credit. An initial identity-command invocation used an absent
`python` executable; the completed identity log uses the retained venv.

## Limits

These real bodies were loaded and exported, not invoked. No native workload
differential, full-rung load completion, AOT image boot, coverage measurement
or performance improvement is claimed. Alias/private-helper/direct-call and
literal-name controls are host compiler checks. Block-address and ifunc
controls do not establish backend emission. The cached poll entry refers to
the earlier actual KVM run, not a second fresh load. Later singleton-JIT
changes can independently repair local subprogram export; they do not supply
the original-native-symbol identity required by this address rule.

## Conclusion

Original entry address operands now become ordinary native-symbol relocations
through the shared compiler implementation. Actual affected rung-1 bodies
load and export on their matching retained guest, with executable BPF/native
sequence bytes unchanged. IMAGE can refresh packaging of retained UNITS
inputs with this producer; complete rung-1 load and matching AOT boot remain
pending.

The subsequent all-root packaging continuation exposed a shared-constant
mutation regression in this implementation. The
[constant-user repair](../constant-address-users/analysis.md) records the
actual crashes, corrects the generic operand replacement and retains the
self-address behavior. The earlier producer is superseded; these original
finite load/export results remain valid within their stated inputs.
