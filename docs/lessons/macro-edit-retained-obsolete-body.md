# A macro edit retained its obsolete body

The [first negation control](../history/data/px3-negation-complement-carry-20261010-01.md) retained both the revised macro and an obsolete body fragment. GCC 13.3.0 rejected the native probe before KVM; the compressed source and compiler diagnostics preserve that failed attempt. This is a build failure, not an instruction comparison or verifier rejection.

Inspect the complete edited macro and its continuation boundary before interpreting a failed probe. The corrected separate run supplies the native result; do not credit the failed build with that execution. The [negation lesson](negation-expansion-complements-carry-flags.md) owns the measured arithmetic/flag requirement.
