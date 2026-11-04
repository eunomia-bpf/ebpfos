# Per-function and combined call-chain stack limits

Question: is keeping every function frame below 512 bytes enough to load a
chain, or does the stock verifier also limit the sum?

Setup: Clang 18 BPF v3 with ordinary compiler limits and stack-size metadata;
canonical stock `2d3e88d9f` in real KVM. Six small raw syscall-tracepoint
programs, each with real callee bodies. A noinline volatile read prevents the
declared local array from disappearing. Loads only: none of these programs
was attached or executed.

| Reachable nonzero frames | Tail-call branch present | Stock load |
|---|---|---|
| one × 320 bytes | no | admitted |
| two × 224 bytes | no | admitted |
| two × 256 bytes | no | admitted |
| two × 320 bytes | no | admitted |
| two × 256 bytes | yes | admitted |
| two × 320 bytes | yes | rejected: `combined stack size of 3 calls is 640. Too large` |

The entry and volatile-read helper use zero stack bytes. The unused ELF
`parent` in the first fixture is not reachable and is not included in its load.
All admitted globals have named success messages. The last rejection comes
after instruction checks, during the stack check (34 processed instructions,
four total/peak states).

What it teaches: stock adaptive private stacks permit these large raw-tracepoint
frames to use separate storage, retaining 512 bytes per frame. A visible possible
tail call disables that mode; the same 320+320 chain then exceeds the combined
limit. The control's program-array map is empty, but verification still accounts
for the possible call. Nothing changes verifier budgets or hides bytecode.
Limits depend on program type and call shape. Stock source functions
`bpf_enable_priv_stack` and `check_max_stack_depth_subprog` explain the result.

Raw: `results/proto-call-chain-stack-tail-control-20261010/`, compressed frame
metadata, rows and KVM logs/serial. Initial controls and a failed metadata-option
spelling are in `results/proto-call-chain-stack-20261010/`. Clang's frontend
option is `-fstack-size-section`; llc uses `-stack-size-section`.

```sh
python3 archive/experiments/proto/archive/performance/call-chain-stack/run.py \
  --loader .build/wk-whole-kernel/20261010T001808Z/loader \
  --out results/proto-call-chain-stack-repeat
```
