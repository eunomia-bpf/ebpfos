/* SPDX-License-Identifier: GPL-2.0-only */
/* Only the separately executed native source-fixture oracle uses this file.
 * It resolves the fixture's external call/update declarations as C bindings.
 * It contains no trampoline bytes or eBPF execution path. */
struct static_call_key { void *func; unsigned long type; };
extern struct static_call_key __SCK__sample, __SCK__open;
void __static_call_update(struct static_call_key *key, void *entry, void *target)
{
    (void)entry;
    key->func = target;
}
long __SCT__sample(long input)
{
    return ((long (*)(long))__SCK__sample.func)(input);
}
long __SCT__open(long input)
{
    return ((long (*)(long))__SCK__open.func)(input);
}
