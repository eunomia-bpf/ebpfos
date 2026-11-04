# Separate BPF implementation loaded and bound by compiled C

Step 2 passes in two separate four-vCPU KVM boots. Compiled runtime C loads
a real BPF extension, checks the symbol, BTF prototype and owned layout
version, then publishes it onto the retained BPF caller's direct call target.
Removing its link restores the original compiled implementation. Each guest
completes 384 enclosing requests / 768 unchanged Linux initializations with
equal returns and complete owned-state histories. A layout mismatch refuses
selection and publication before any source call changes version.
[Counts](bound-results.csv), [all attempts](bound-attempts.csv).

`runtime/link/compiled/load.c` adds `ebpfos_program_attach_extension`, using the
existing BPF_LINK_CREATE API for BPF-to-BPF function replacement. The stock
loader checks the candidate against the actual target program and BTF ID;
compiled `link.c` checks publication compatibility. The C++ driver prepares
ELF relocations, maps and BTF, then supplies immutable instructions and function
records. Actual candidate PROG_LOAD and link creation execute in the admitted
C runtime. Native source and native runtime C run in the separate oracle guest.
No native function replacement, source fallback, JIT rewriting, private code
cache or new verifier/kernel rule is used.

The component object contains the two original Linux bodies as subprograms
and a scalar test export `rt_sha_apply`. The test caller is compiled separately
and combined through the ordinary C++ ELF linker. The published second object
has its own verified/JIT-compiled implementation and shares the owned data map.
Both callers use direct BPF calls; the kernel's existing function-replacement
patch binds their target. Neither ordinary call reads a runtime journal.
This demonstrates one test export for the group, not automatic Linux export
discovery, every cross-component edge, or shared JIT text for multiple entries.

The first executable attempt exposes a real boundary mistake. In
`results/rt-sha-bound-20261020-02/`, both implementations admit, the link attaches
and state changes match, but all 128 requests during replacement retain marker
one instead of marker two. The caller and initial body were compiled together:
LLVM propagated the initial body's constant result across a noinline call.
Matching BTF and patching the machine target cannot restore that erased use.
The repaired build keeps caller and replaceable implementation in separate
compilation units through optimization, checks their source imports, then uses
the existing ELF linker without another interprocedural optimization pass.
The final caller consumes both actual call results. This fixes the constructed
boundary; it does not reconstruct assumptions already erased by canonical LTO.
Such original callers remain part of an update set when specialization affects
them, as required by the frozen switching obligations.

Raw `results/rt-sha-bound-20261020-03/` retains all sources, commands, contracts,
objects, direct-call disassembly, verifier logs and full histories compressed.
The image, LLVM 18.1.3 and four-vCPU configuration are the same as step 1.
Base, extension and compiled manager process 50, 43 and 270 verifier
instructions respectively, each with the unchanged 1,000,000 work limit.
The native oracle also prepares the real BPF target/candidate to exercise the
same kernel link operation, but its source requests execute native C only.
The earlier plugin build failure starts no guest and supplies no verifier result.

Publication in this test occurs between joined requests. It does not yet
authorize publication during an active enclosing call, arbitrary layout changes,
source timer/work registration rebinding or physical code reclamation.
