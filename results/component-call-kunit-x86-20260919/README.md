# Typed component-call focused result

Kernel `f0b152782` was built and booted under x86_64 KVM with the existing
executor-root typed-call suite enabled. All seven tests passed. The new
vertical slice runs a component-marked syscall provider through the same
sleepable execution and binding-invocation core used after production import
validation. The provider writes result `42` into the typed call frame from
input `35`, returns provider status `0x2a`, and leaves one completed invocation
with no active invocation. Repeating it with the component identity removed
returns `-EOPNOTSUPP`, does not enter the provider, and leaves output/status and
the invocation count unchanged.

This focused result exercises caller-to-provider execution after validation;
the existing production path still performs sealed import, descriptor,
prototype, authority/effect, discriminator, epoch, and self-call checks before
reaching it. It is not a BusyBox or full workload result.
