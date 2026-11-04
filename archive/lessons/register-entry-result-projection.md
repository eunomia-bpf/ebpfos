# C-view projection is separate from the native assembly entry

The [October 31 fixture](../../experiments/p-compiler/register-entry-preservation/analysis.md)
exposed two different questions. Projecting unchanged stack outputs and
constant results gives a smaller C-callable view. Emitting the original
assembly register entry would require its original convention and machine
state. The frozen [compilation design](../../docs/design/compilation.md) keeps functions
written in assembly source files native, so that second question is outside
the current implementation target.

`2ceb0948a2` preserved an extra unprojected IR entry before C-view projection.
Its full-signature negative assertion and focused KVM runs were real, but
classifying the expected projection as a remaining original-entry compiler
problem was incorrect. The actual JIT export refused the original register
entry throughout; no unsafe original-entry emission was reproduced. The
unnecessary copies and unused register-location attributes have been removed.

The existing production batch path now supplies the shared KVM fixture.
Its C view projects the RCX count's proved zero result to void; the caller
and view export as trusted and execute correctly after the normal original-
object link. The original RCX-convention assembly entry retains the actual
JIT errno 95 and stays native in place. Focused batch, standalone, packaging
and real KVM controls pass. These results establish the finite fixture's
behavior, not whole-image equivalence or a translated original assembly entry.

An earlier setup used an old detached exporter without `jit_error` in its
CSV and treated the expected refusal as fatal. The canonical prepared SECTION
exporter records it correctly. Changing that consumer did not change the
underlying JIT decision. Raw output, the superseded source-preservation step,
its correction and artifact retirement are retained in the analysis/CSV.

Before extending a backend for a reported class, check that the design makes
that construct a translation target. An IR-shape difference alone is not an
unsafe-emission counterexample when the real JIT correctly retains the native
entry. Keep a C-view test and an original-entry test explicit about which
contract actually executes.
