# Interval-tree search across bounded steps

**Question:** Can Linux's interval-tree downward search and upward parent walk
be split into bounded steps while preserving every returned interval? Is the
current node alone enough state?

**Setup:** A native module in one KVM guest builds private, immutable trees
using Linux's unchanged `INTERVAL_TREE_DEFINE` macro. The macro's original
search functions and an independent linear overlap scan are the oracles.
A separate source-derived search carries a node, query endpoints and control
phase in 32 bytes; its state is copied to another address and the old copy
erased after every return. Eight tree sizes, three insertion orders, three
interval patterns, twelve queries and four step budgets give 3,456 cases.
Of these, 3,384 have ordered query endpoints and 72 retain reversed-endpoint
diagnostics separately in the analysis and summary.

**Result:** Every returned pointer and its position in the sequence match,
with zero unexpected failures and 35,647 pending returns. Resetting the
upward-walk phase to search-right changes 934 cases: 485 return the wrong
sequence and 449 reach the diagnostic watchdog. A single first/next search
needs up to 32 phase actions; a complete 127-match traversal needs up to 453.
These are native work counts, with no BPF loads or execution.

**What it teaches:** A compiler cut must carry the source control position
as well as the node and query. Checking the parent edge and deciding whether
to keep ascending are one atomic step here, avoiding a separate saved child
pointer. Source subtree augmentation justifies an otherwise unchecked right
descent; BTF field types alone do not establish that invariant. U and the
compiler still own typed pointer transport, reader lifetime and admission.

[Analysis](analysis.md), [cases](cases.csv), [matrix](matrix.csv),
[summary](summary.csv), [guest](guest.csv), [attempts](attempts.csv).
Raw: `results/proto-interval-tree-search-steps-20261011/`, including the failed
host build and corrected KVM run; compressed evidence remains retained.

```sh
python3 experiments/proto/archive/native-abi/interval-tree-search-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/interval-tree-search-steps/extract.py --raw results/<fresh-run>
```

The extractor retains the published two-attempt layout; a fresh successful
run has one attempt row. The experiment uses the existing native
test image and frozen headers in place. It neither compiles actual VMA bodies
to BPF nor changes their source, the verifier or the product path.
