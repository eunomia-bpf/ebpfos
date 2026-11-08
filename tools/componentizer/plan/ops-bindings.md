# Bind typed operations when an object is constructed

`ops_bindings.cpp` compiles an explicit component binding request from the
configured image's BTF. It uses LLVM support libraries and libbpf's C API.
It contains no Linux function or member names.

```sh
clang++-18 -O2 ops_bindings.cpp -I ../../../kernel/tools/lib \
  $(llvm-config-18 --cxxflags --ldflags --libs support) -std=c++17 \
  -l:libbpf.so.1 -lelf -lz -o ops-bindings
./ops-bindings --btf /path/to/vmlinux --record operations_type \
  --bind first=original_function --bind second=other_original \
  --out operations_bindings.h --report operations_bindings.json
```

Include the emitted header after the record definition, normal kernel memory
and error definitions, and `function_views.h`. At construction, retain a view
file reference and call `ebpfos_bind_operations(output, original, view)` with
an unpublished destination. On success publish that destination through the
object's existing operations pointer. Its normal lifetime protocol must retain
both the table and view while any caller can reach the table. The generated
code does not discover ownership or establish that protocol.

For a declared owner, add `--owner-type owner_record --owner-table operations`
and `--owner-view view`. Include its complete definition before the generated
header. The C compiler checks that the operations member has the requested
record type, the view member is a `struct file *`, and their storage does not
overlap. These names describe a caller-supplied owner contract.

`ebpfos_prepare_owned_operations(owner, original, descriptor)` acquires the
immutable view's file reference, resolves every requested slot into a temporary
table. Success fills the table and view member before the caller may publish
the owner. Failure leaves the
entire owner unchanged and drops any acquired reference. The destination must
be unpublished and carry no previous live lease. The original table may be
the owner's unpublished operations member. Other owner fields remain untouched.

Once its ordinary object references exclude all operations callers, invoke
`ebpfos_release_owned_operations(owner)` before freeing it. This clears the
view member and drops that reference; another release of the same still-valid
owner does nothing. It does not synchronize callers, make concurrent release
safe, infer ownership or permit calls after release. Code lifetime still rests
on the object's existing reference protocol. Neither helper runs on an ordinary
operations call.

The compiler accepts named, direct function-pointer members of a unique struct.
Each requested original function must have a unique BTF function identity and
the same return and parameter type IDs as the slot in that same image.
Parameter names may differ. Distinct type IDs remain a conservative refusal,
even when some more general ABI comparison could establish compatibility.
Argument declaration tags and parameter names containing `__` require caller
contract evidence that this tool does not yet carry, so they are refused.
Variadic, overlapping, bitfield, scalar and data-pointer slots are refused.
The emitted assertions compare record size, field offsets, pointer size and
the complete C function-pointer type against the headers actually compiled.
The image build must retain the native IDs in the plan; this tool does not
make IDs portable to another image.

Each binding resolves the immutable view by native function identity. All
requested members are required. An absent or ambiguous export returns an error
without changing the destination. Successful construction preserves every
other byte of the supplied original table, including padding. The caller may
use the same unpublished table as source and destination. The emitted
`ebpfos_operations_preserved` comparison is diagnostic and remains outside
ordinary calls. Once published, calls use the object's existing table slot;
there is no generated call wrapper, lookup or epoch test.

This compiles the attachment stores. It does not choose component boundaries,
rewrite every Linux constructor, grant write authority, admit contextful
graphs, migrate layouts or make arbitrary object updates atomic. The runtime
publisher still checks graph admission, native/compiled types and argument
contracts before a view can be selected. Requests must identify a policy slot
whose caller contract holds; matching C types cannot infer policy correctness.

Focused diagnostics:

```sh
python3 test_ops_bindings.py --tool ./ops-bindings --work /tmp/ops-test \
  --out /path/to/raw-results
```

The synthetic BTF and emitted C checks cover two slots, nominal pointee
differences of equal size, argument contracts, ambiguous functions, invalid
members, overlapping stores, unchanged bytes and failed binding after an
earlier slot resolved. These are host diagnostics. The PP
[KVM analysis](../../../archive/experiments/pp-process-versions/table-analysis.md)
records execution through an original Linux caller and normal file/VMA
lifetime handling, while retaining the native diagnostic constructor's scope.
`test_ops_owned.py` additionally executes ten host reference/table transitions,
including failure after a first slot resolves, selector closure/reuse and
unpublished source aliasing. Wrong view/table types and overlapping owner
storage fail C compilation. The [generated-lease KVM analysis](../../../archive/experiments/pp-process-versions/lease-analysis.md)
uses these helpers in the native diagnostic factory and release path.
The [two-export KVM analysis](../../../archive/experiments/pp-process-versions/component-analysis.md)
binds two different callback prototypes from each verified policy graph:
`may_split` and `mremap`. A view exporting only the first refuses construction
without retaining its graph. Both slots use ordinary Linux callers; the
factory and reference handling remain native diagnostics.
The [retained-component KVM analysis](../../../archive/experiments/pp-process-versions/retained-analysis.md)
executes both methods after selector/file closure and after parent VMA release;
the child relies on inherited VMA references to retain each complete graph.
The [component-update KVM analysis](../../../archive/experiments/pp-process-versions/rollback-analysis.md)
checks that refusal at the second export restores the process selector and
leaves both methods unchanged on existing files and new files created afterward.
