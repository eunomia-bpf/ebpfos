# R17: separate parsing loops from stream loops

R16's first report2002 and separate recv/send reports2012/2013 all end in
actual guest OOM without complete ordinary candidate controls. Removing
competition between the two complex roots did not recover admission.

Retain the fixed-window address representation from r16, and require the
command parser, reply parser and common stream compactor to remain separate
BPF subprograms. Keep the small number parser and literal classifier inlined.
This separates nested parser loops from the outer stream-processing loops;
it tests whether emitted call structure reduces the verifier state space.
No parser statement,branch,index,length,loop bound,map,Native call,return,
application setting or cache policy changes. Unlike the pre-r15 outlined
versions, every variable parser/compactor address retains r16's local window
representation,so the attempt does not depend solely on caller length facts.

Compile/run the existing protocol diagnostic with ASan/UBSan and the existing
single-component producer. Inspect the producer's actual entry definitions
for outlined command/reply/compact functions. If production succeeds, use
this source version's first ordinary/item19 report on both originals and
candidates. Preserve failed or incomplete results. Frozen memory,CPU,load
workers,CPU seconds,log level,host address-space ceiling and benchmark stay
unchanged. There is no image rebuild,checker change,new contract,grant,
trusted fallback,publication or timing implied by this source step.
Close's existing siteopen60 remains an independent unresolved obligation;
smaller ordinary state space cannot discharge it. No speedup is predicted.


Production2019 stopped at C frontend, before component extraction:kernel's
noinline macro expanded inside the attribute spelling into an undeclared
__noinline__ identifier. Host2018 compiled and2020 passed existing ASan/UBSan
protocol diagnostic,which did not include the kernel macro environment.
Use the reserved __noinline__ attribute spelling directly in all three
locations;the intended call structure and every parser statement stay the
same. Preserve2019 frontend/log/receipt before the existing producer updates
the same component directory. This is a named compilation defect,not a new
experiment or repeated timed cohort. No admission was attempted for2019.
