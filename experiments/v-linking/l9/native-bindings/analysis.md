# Preserve every native entry binding

Question: can source-image publication replace every surviving native definition
of a source entry, including renamed definitions, without loading the callable
again or adding instructions to an ordinary call?

Setup: the existing component reader joins source LLVM IR with a final native
ELF. The source fixture is `generated_operations.bpf.c` with dynamic holder
stores. Its native property input uses ordinary compiler fentry calls and stock
objtool mcount records. An assembly label renames the initializer; a second
object retains the same source declaration with another native symbol. The
reader derives the bindings automatically. The guest module supplies the
corresponding distinct initializer entries, each executing the original pointer
stores into an object's local table. Its callbacks lack independent patchable
entries and it uses no operations-owner API. The controller exercises each
initializer through ordinary opens. Detailed input paths, compiler identities
and the matching kernel are in `config.json`.

The shared compiler path previously kept only the source entry's name when
writing an image transaction. It now carries every discovered `entry_bindings`
target. All rows for the same object/program share their actual program load,
verifier decision, trusted retry and JIT. Table fields remain associated with
the callable once. Each distinct target still undergoes the kernel's existing
ABI and execution-context checks in the same atomic entry transaction. No
kernel code, entry padding or ordinary call-path instructions changed.

| Control | Result |
|---|---|
| Compiler retains renamed and additional native bindings | Pass |
| Callable table fields remain attached once | Pass |
| Contradictory program policies and duplicate targets rejected | Pass |
| Selected callbacks through each derived initializer binding | Pass, trusted eBPF |
| Existing objects retain callbacks after owner exit and detach | Pass |
| New objects after detach use Native callbacks | Pass |
| Missing source-name target leaves Native behavior unchanged | Pass |
| Incompatible additional target prevents the whole publication | Pass |
| Verified per-view table regression, rollback and negative fields | Pass |
| Guest module release | Pass |

Raw execution is under `results/autobind-l9/native-bindings-final-kvm/`.
The normal verifier rejects the dynamic initializer's pointer argument contract;
the loader preserves that rejection and retries the same program in the
trusted tier. The table regression loads as verified eBPF. The incompatible
additional-target control loads the callable but publishes neither target and
never starts its workload. Focused host controls use the same compiler and
loader modules. No full `make test`, census or coverage measurement ran.

Limits: the duplicated native property definition is a controlled fixture,
not evidence about every optimized Linux clone. This run uses the previously
prepared mapping/lease kernel, not all current kernel HEAD changes. Dynamic
holder selection here is global; preinitialized deferred work still lacks an
originating view. Escaped callback graphs remain conservatively retained.

Conclusion: source-image transactions now preserve the compiler's complete
native entry bindings while sharing the loaded callable. L9 remains open for
per-context mutable bindings and deferred-work inheritance; L5 follows L9.
