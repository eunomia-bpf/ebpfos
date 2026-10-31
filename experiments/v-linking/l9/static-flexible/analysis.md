# Retain static flexible callback holders in Native BTF

Question: can automatic binding retain a static callback holder whose C record
size describes only its prefix, while its initializer allocates a larger tail?

Setup: extend the existing upstream pahole static-storage patch. Its local
storage lookup previously required the ELF object size to equal the C record
size. That loses real static flexible initializers before the existing storage
normalizer can check them. Global declarations already reach that normalizer
with their nominal prefix. Focused old-encoder controls reproduce the static
omission while their global counterparts retain the declarations.

The same local storage lookup now permits a larger object only when its actual
linker name agrees with the declaration, its base and section agree, its full
extent fits the section, and no other object overlaps it. It still emits only
the nominal C prefix. The existing normalizer separately validates the complete
allocation and supported flexible element stride, retaining its full extent
without changing the C record type. This shares the existing allocation rule
rather than copying it into another metadata pass.

Aliases anywhere in the full object matter. An alias beyond the nominal prefix
may occur before its base symbol in the ELF table; the lookup checks the whole
selected allocation before keeping its name. The new tail-alias control has
that order. Existing exact aliases and smaller extents retain their exclusions.
A static declaration with a stale linker name cannot acquire another name just
because an object remains at the same address. Fixed or partial-stride tails
still fail the existing complete-allocation check.

The encoder is upstream dwarves/pahole v1.31 with the existing native ABI and
linkage patches plus this storage change. It is rebuilt in the same LINK build
directory. A combined patch-application control matches the built source.
The host controls invoke the actual encoder and Kbuild normalizer for global
and static scalar and pointer-bearing flexible allocations. Encoding and
normalization preserve the allocated machine sections.

The real KVM guest uses the retained LINK Linux 7.1.8 Native-flexible image and
the existing module fixture, whose flexible holder has returned to ordinary
static linkage. Its Native variable retains the assembly linker name, the
incomplete nominal array and the complete initialized allocation. The ordinary
Kbuild encoder/normalizer supplies its declaration. Source preparation uses the
same C unit and actual linked module ELF, with the shared reader, compiler,
lowering, storage binder and packager. The retained compatible compiler-entry
convention and loader are unchanged. This is not a clean build of current
kernel HEAD and introduces no new kernel or runtime call-path code.

| Focused control | Result | Raw evidence |
|---|---|---|
| Old encoder, static flexible allocations | Native declarations missing | `results/autobind-l9/static-flexible/before-unit.log` |
| Corrected named static prefixes and existing globals | Pass | `results/autobind-l9/static-flexible/final-identity-unit.log` |
| Exact and tail aliases, including tail alias before base | Declarations omitted as required | Same unit log |
| Stale static linker name before encoding | Declaration omitted | Same unit log |
| Fixed and partial-stride allocation descriptions | Existing normalizer exclusions retained | Same unit log |
| Existing local storage and function/variable linkage controls | Pass | Same unit log |
| Allocated machine sections | Unchanged | Same unit log |
| Combined upstream patches | Match built encoder inputs | `results/autobind-l9/static-flexible/combined-patches.log` |
| Native static callback holder and Source preparation | Native declaration retained; Source emitted | `results/autobind-l9/static-flexible/native-bindings.json`, `preparation.log` |
| Static holder through the default cgroup mapping | Verified eBPF; pass | `results/autobind-l9/static-flexible/image-kvm/image/run/` |
| Native other method, original table address and detach | Native behavior retained or restored; pass | Same guest |
| Invalid field and conflicting loaded targets | No workload; Native behavior retained | Same guest |

The test fixture's visibility change removes the previous global-visibility
workaround for this input; it adds no registration, owner handoff, wrapper or
patchable entry. Static and global cases now use the same normalizer for their
complete flexible allocation. Missing or ambiguous identities remain missing
metadata, not compiler, verifier or Native-function verdicts.

Limits: the declaration must identify the larger local symbol; this does not
guess names for arbitrary compiler-packed or renamed storage. The existing
normalizer decides which complete allocations and element shapes it supports.
There is no new original ext4, socket, scheduler or workqueue Source execution
claim. Mutable holders, preinitialized/reused deferred inheritance and complete
L9 remain open before L5. No coverage, census, performance, general instruction-
parity or full-suite result is reported.

Conclusion: the existing metadata producer now retains named static allocation
prefixes long enough for the existing complete-allocation check. KVM confirms
verified callback binding and rollback through the original per-view mapping,
with no added ordinary call-path instruction, padding, reserved entry or
object-owner cooperation.
