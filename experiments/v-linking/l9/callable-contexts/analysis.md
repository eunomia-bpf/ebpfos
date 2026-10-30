# Preserve a callable's load context across native hints

Question: does a table-only program retain its own native load context when
preparation rewrites a target name or supplies a cached prototype ID?

Setup: reuse the existing source-compiled nested table whose native callback
names are permuted. Its source-derived callable tags identify the real native
methods. The original image, a plan with rewritten native names and a plan
with numeric lookup hints all reference the same compiled programs. The matched
module has no callback patch entries and uses no operations-owner API. Exact
inputs, compiler, kernel and BTF encoders are in `config.json`.

The KVM baseline reproduces an incorrect load context. The original image
selects the expected native prototype, but the renamed hint makes the loader
look up the peer source method. A cached ID also bypasses source lookup. The
methods still load as verified eBPF and return the expected values because
these fixture prototypes have the same scalar shape. Return values alone
therefore do not establish the chosen native argument contract. Existing
`image-link --result` receipts expose the actual attach BTF ID; the baseline
assertion fails on that identity. No new report generator is involved.

The existing image loader now recovers source identity from its component
program's `component/<source-function>` section and resolves that method's own
BTF aliases before consulting prepared hints. Names and IDs remain fallbacks
when this source identity cannot resolve. The component-version loader likewise
uses the member's stable source name rather than its mutable load target.
Both continue using the same provider-BTF callable resolver. Text publication
keeps its existing explicit target handling. Compilation, verification, JIT
and cold publication checks remain unchanged; nothing is added to an ordinary
kernel call path.

| Control | Result |
|---|---|
| Baseline returns match while native prototype identity is wrong | Reproduced |
| Original image uses the correct native prototype | Pass, verified eBPF |
| Rewritten native-name hints retain source context | Pass, verified eBPF |
| Numeric lookup hints retain source context | Pass, verified eBPF |
| Host loader preparation with legacy adapter and valid hint | Pass |
| Host text-target preparation retains explicit targets | Pass |
| Original table address, per-view selection and rollback | Pass |
| Missing/conflicting fields publish nothing | Pass |
| Guest module release | Pass |

The raw baseline is `results/autobind-l9/callback-context-baseline-kvm/`;
final execution is `results/autobind-l9/callback-context-final-kvm/`.
Focused host controls execute the actual loader preparation and stop before
kernel loading; only the KVM run establishes execution. Those controls also
retain valid legacy hints and explicit text-target behavior. No full
`make test`, census or coverage measurement ran.

Limits: this is a focused scalar-method fixture using the earlier prepared
mapping/lease kernel. Native FUNC BTF is still required by the existing load
and table checks. Field-prototype-only loading, deferred origin inheritance,
mutable per-object decisions and complete callback reclamation remain open.

Conclusion: table-only load context follows the compiled method's source
identity through native renaming and cached hints. The existing per-view
path still selects and restores verified methods without owner cooperation.
Full L9 acceptance remains unfinished; L5 follows L9.
