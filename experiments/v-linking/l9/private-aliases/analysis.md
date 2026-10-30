# Private callback aliases stay in their holder

Question: when a republished holder stores or calls a function alias, does it
use the selected private body rather than silently importing the Native body?

Setup: `config.json` records the unchanged Linux guest, compiler, prepared
inputs and commands. The existing diagnostic Source syscall root initializes a
fresh Native fixture object through an unpatchable constructor. Its original
method, delayed-work and timer stores now name GNU function aliases, including
an alias chain. Native aliases share their original function addresses and add
no entry instructions. The Native module uses its normal optimized Kbuild
recipe and stock entry records. Source compilation retains Clang's frontend IR
before optional LLVM passes, so the aliases remain explicit operands for the
component cut. Discovery, extraction, lowering, packaging, loading and rule
publication use the existing shared modules.

The extractor previously materialized every alias as an external Native
symbol, even when its function was a private component member. The graph could
compile, load and publish successfully while its stored callbacks still used
Native behavior. Extraction now follows non-interposable aliases and alias
chains to the already selected private body. Both direct calls and stored
addresses use that same clone. Aliases outside the component and chains with
interposable aliases retain their original Native binding. Data aliases are
unchanged. No second alias pipeline, wrapper, capture store, entry reservation,
NOP padding or ordinary call-path instruction is added.

| Control | Result |
|---|---|
| Exact pre-change extractor with the same Source input and kernel | Trusted load and publication succeed, but selected callbacks still run Native code |
| Private aliases and alias chains | Use the selected private body |
| Alias direct calls and stored function addresses | Shared Source unit passes |
| Outside-component, weak and weak-chain aliases | Keep Native imports |
| Selected group and independent Native group | Keep distinct behavior |
| Actual delayed work and timer queued before rule removal | Private callbacks execute after rule and loader closure |
| Retained Native object during selection | Remains Native |
| Syscall and new-object rollback | Return to Native behavior |
| Existing Source component and minimal-holder units | Pass |

The exact baseline is `results/autobind-l9/private-alias-exact-before-kvm/`.
The final real KVM run is `results/autobind-l9/private-alias-final-kvm/`.
The ordinary verifier rejection remains in the guest output; the image loader
then loads trusted eBPF and the upstream JIT emits it. This is not verified
constructor or syscall admission. The baseline failure is an execution error,
not a compiler refusal: the selected diagnostic returned the original Native
method values. Earlier baseline evidence using an older durable extractor is
also retained, but the exact pre-change rebuild supplies the causal control.

The first host unit used optimized IR, which folded the aliases before the
extractor and invalidated the unit's expected import name. Its failure logs are
retained. Keeping explicit frontend aliases makes the unit exercise the actual
Source-cut branch. An additional unit initially expected a strong C alias of a weak alias to
follow an overridden weak symbol. Clang diagnoses that expectation and binds
the strong alias to the original body. The corrected control makes the outer
alias weak and checks that the resulting interposable binding stays Native.

Limits: this fixes private function-alias binding during extraction. It does
not establish a general target set for interposable aliases or indirect calls,
change Native data-alias ownership, or select arbitrary mutable object fields.
The Source root is a diagnostic fixture body, not the Linux syscall body.
Preinitialized work submitted under a different operation remains unresolved.
The existing journal still conservatively retains address-taken graphs;
eventual reclamation is not proved. Existing paging restrictions and full L9
Source ext4/socket/scheduler/workqueue acceptance remain open. No full
`make test`, coverage census or performance experiment was run.

Conclusion: private aliases no longer escape a republished holder through an
unintended Native import. The generic Source cut keeps their calls and stored
callback addresses with the selected private implementation. L9 remains in
progress before L5.
