/* Proof-input compatibility probe, never included by compiled kernel units.
 * RET_INTEGER makes each helper result unknown in the normal verifier. Cast
 * two fresh results to u32 and join them; no finite seed or cached choice.
 * This is an abstract-verifier choice encoding, not a claim that concrete
 * PRNG executions realize every value or a native entry/capability witness.
 * CODE/RETURN/NUMERIC/exclusive input macros deliberately keep their original
 * upstream meaning. Socket raw context retains its real BPF context type and
 * permits arbitrary scalar return bits without forcing a synthetic XDP value.
 */
static __always_inline __u64 kprog_scalar_choice64(void)
{
	__u64 low = (__u32)bpf_get_prandom_u32();
	__u64 high = (__u32)bpf_get_prandom_u32();
	return low | (high << 32);
}

#undef X86_SIM_L_UNSPECIFIED
#define X86_SIM_L_UNSPECIFIED() kprog_scalar_choice64()
#undef X86_SIM_L_ENTRY_STACK_BASE
#define X86_SIM_L_ENTRY_STACK_BASE() kprog_scalar_choice64()

/* The stronger scalar-entry probe does not manufacture a native RDI/context
 * capability. Every native GPR except offset-coordinate SP remains a fresh
 * arbitrary scalar; the separate native SP base also remains arbitrary.
 * Concrete native objects, pointer authority and caller ABI still need their
 * own relation. A later memory access through an unbound scalar is refused.
 */
#ifdef KPROG_SCALAR_ENTRY_ALL_GPRS
#undef X86_SIM_ENTRY_RAW
#define X86_SIM_ENTRY_RAW(CTX) \
	struct x86_sim_skb_abi __x86_sim_abi = {}; \
	struct __sk_buff *__x86_sim_skb_ctx = (struct __sk_buff *)0; \
	__u8 __x86_sim_abi_kind = X86_SIM_ABI_KIND_RAW; \
	X86_SIM_L_DECLARE_STATE(); \
	X86_SIM_L_DECLARE_STACK(); \
	__x86_native_stack_base = X86_SIM_L_ENTRY_STACK_BASE()
#endif
