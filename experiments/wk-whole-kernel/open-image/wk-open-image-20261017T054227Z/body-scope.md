# Preserve the measured original body before selecting native callees

The initial054227 setup is superseded with **zero root compilations or KVM loads**.
A real host control on the actual captured units tool shows that ordinary whole-source
preparation inlines outside's aggregate-result body into root before per-root imports.
Checking the final unit for another original definition cannot detect a body already inlined.
This is a measurement-scope bug, not a verifier failure or an admission.

The generic `--preserve-source-bodies` preparation mode keeps whole-source contract
inference while deferring interprocedural ABI legalization/specialization. During whole-image
binding discovery, `EBPFOS_PRESERVE_SOURCE_CALLS=1` keeps existing source-call specialization
from consuming source bodies and skips whole-source finite-loop helper inlining. Ordinary
static/checked-indirect discovery remains. Each root then selects actual checked native
imports before its normal compilation. Other modes retain their existing default recipe.
No native call, prototype check, permission or verifier budget is bypassed.

Actual before/after prepared IR shows outside's call removed/preserved respectively.
Extraction of the latter yields exactly one real definition and an external outside declaration.
Both native programs agree with x+3 for201 inputs each (402 host comparisons);4 unit tests,
3 source-boundary flag controls and47 existing boundary/preparation controls pass.
The first new test assertion assumed a declaration without dso_local; the observed correct
external declaration includes dso_local, and the corrected assertion accepts either spelling.
No KVM or admission credit follows from these controls.

Raw `results/wk-open-image-20261017T054227Z/body-scope-control/` retains actual fixture,
before/after IR and bitcode, build argv/logs and host controls, compressed after publication.
The corrected whole-image successor supplies the real verifier census; all20,965 verdicts remain pending.
