# Loading the min/max object's real exports

The min/max component now has one BPF object with two test entries. Each
entry calls one unchanged Linux export directly; both exports use the same
private `minmax_subwin_update` body in the ELF object and the same live state
map. There is no min/max selector in either compiled entry. Stock loading
creates a separate JIT closure for each entry, so ELF helper sharing is not
one shared machine-code allocation across the two programs.

The C++ bootstrap observer `loaded_exports.cpp` resolves a global callable
subprogram from the loaded program's actual function records and resident
BTF. Its description records program ID, BTF ID, function BTF ID, function
index and instruction offset. It refuses a context root, a private helper,
or an export absent from that program's closure. The owning libbpf object
holds the program descriptors through every call. Descriptions are scoped
metadata, not a kernel callable capability or an independent lifetime proof.

The existing compiled C resolver scans the two actual export descriptions
once before the call stream. Its requirements come from canonical Linux BTF;
candidate contracts come from the emitted component's BTF, with logical ELF
symbols paired explicitly to WK's measurement BTF names. Both resolve to the
correct resident implementation. Source typedefs are retained in the fixture
as well as offsets: plain `unsigned int` and source `u32/__u32` otherwise
created two different versions of a same-named `minmax` in this object.
The matcher refused that ambiguity; its rule was not weakened.

Raw runs are `results/rt-loaded-exports-20261012-01/` through `-04/`,
untracked. Build/pass logs, emitted objects/IR, type contracts and reports,
KVM serial/commands, admission/function records, role refusals and full
per-call state outputs are compressed. [The extract](loaded.csv) retains
every attempt outcome and the final key records; it is below 1 MB.

Run `-01` proves the old object's ambiguous `minmax` contract refusal and
emits the corrected object, but the observer build fails: `btf_func_linkage`
is an enum, not a function. Reading the FUNC's `btf_vlen` fixes that spelling.
No guest runs in that attempt. Run `-02` stops before tool restoration because
WK's completed run directory was archived. All three RT runners now read the
retained compiler from either its directory or the compressed archive, using
one streaming pass for the selected tools. They unpack no canonical input
and no whole-image output. Runs `-03` and `-04` use the same archived WK
`235356Z` plugins and recipe; the actual generated component objects are
identical. The final run's native oracle calls Linux's original exports
directly, independently of the BPF wrappers.

Final measurement: LLVM 18.1.3, four-vCPU KVM, L1 image
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
read in place for separate native/compiled guests. The component loads both
programs; the resolver loads one. Each component entry has 183 BPF
instructions, 842 JIT bytes and five JIT functions, with 213 verifier-processed
instructions. The resolver processes 288 instructions. Budgets remain at
1,000,000; the image has the approved generic verifier checks. The min and max
exports are function index 2 at instruction offset 58 in their respective
loaded closures. Four root/private-helper selection requests refuse `-EINVAL`;
two requests for the other entry's absent export refuse `-ENOENT`.

Each guest executes 512 histories of 32 updates, alternating the two entries
in eight-call blocks. The call count and all six fields persist across those
entry changes. Zero failures: all 16,384 returns, call counts and complete
post-states match the separately run original Linux IR. Windows include zero,
one, quarter/half boundaries and unsigned extremes; times and measurements
cross 32-bit wraparound. This mixed-entry sequence tests state sharing and
caller-to-export association, not a Linux networking workload or a change
between component versions.

This extends step 2 to actual bootstrap object loading and selection of its
resident typed exports. The ordinary compiled call path contains direct BPF
calls to members; the registry scan does not run on those calls. Bootstrap
inspection, file loading and invocation observation still use the C++ KVM
controller. An OS loader after handoff, references for independently loaded
cross-component calls, direct-call patching, quiescence, switch timing,
effect rebinding and live layout migration remain open. No native route,
freplace attachment or per-call runtime counter is introduced. This is finite
execution evidence, not proof of complete kernel composition or switching.
