# verifier/

A separate verifier, not connected to anything.

Operator, 2026-11-04: "验证器可以单独做一个, 但是先不接入. 额外的 check 是不是有一个单独的顶层 verifier 文件夹? 有多少顶层文件夹? verifier 文件夹里面可以用 POC, 测试, 可以加上我们 design 需要的 check, 但是不能接入我们现在的链路. 以及任何 check 都必须放在这个新的文件夹里面"

- Every check lives here: verifier, runtime and compiler checks, including the ones the design describes (docs/design.md, "Current state").
- Proofs of concept and tests are allowed here.
- Nothing outside this folder may import, call, build or run it: not kernel/, tools/, runtime/, tests/, scripts/, Makefile or the rung and measurement pipeline.
- Nothing here changes what the kernel accepts or how an image is built.
- Its tests run by their own command, are not collected by the root pytest and do not count toward the host test limit.
