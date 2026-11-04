# vmalloc page lookup needs the mm declaration header

The first build of the [XSAVE64 destination prototype](../../experiments/proto/archive/native-abi/xsave-fault-memory/README.md)
stopped before KVM with an implicit-declaration error for `vmalloc_to_page()`.
The probe included `linux/vmalloc.h`, but frozen Linux `b809cfaaf37b` declares
that function in `include/linux/mm.h`. Adding the direct include repaired
the build; the next attempt actually executed 640 calls in KVM.

`results/px3-xsave-fault-memory-20261010-01/` retains the original source,
compiler output and traceback. The linked README analyzes this host-only
failure and the separate successful run; adjacent
[CSV](../../experiments/proto/archive/native-abi/xsave-fault-memory/measurements.csv) retains the
literal diagnostic and failed build command. It is not a guest failure or
an instruction result. The declaration is present in the retained frozen
source archive, so no live-header race or absent API was observed.

When constructing a native memory probe, include the header declaring the
actual helper rather than assuming allocation and page lookup share one
header. This is a scoped toolchain fact, with no product-path change and no
new admission requirement.
