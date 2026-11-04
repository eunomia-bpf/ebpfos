# Native asm-goto flag outputs need a working oracle

The October 9 valued-goto comparison initially reported differences on
indirect successors. The saved `initial-native-flag-output-mismatch.json`
attributes them to native Clang failing to materialize flag outputs; the
revised representative writes an explicit SETC register result before each
branch. The [compiler record](../history/data/p-valued-goto-20261009.tar.gz.md)
and its CSV preserve that failed attempt and attribution. This review did
not reproduce the compiler failure.

The separate [saved KVM record](../history/data/p-valued-goto-kvm-setcc-20261009.tar.gz.md)
reports matching final native/eBPF observations with explicit SETC. Its
commands distinguish canonical native/admission boots from the U execution
image. That result covers the revised representative; it does not repair
the initial oracle or demonstrate exception recovery in Linux bodies.

Inspect whether the native compiler actually materializes every observed
result on every successor. Preserve a failed oracle separately when revising
the representative. A matching revised fixture cannot supply admission
credit for unchanged image functions. The source rule remains in the
[assembly compiler](../../tools/componentizer/plan/x86_ir_pass.cpp), and the
[implementation plan](../../docs/implementation.md) owns the admission headline.
