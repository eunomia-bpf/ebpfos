/* Compare actual records with kprog, retaining its explicit code-pointer relation. */
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "kprog-operations.h"

uint64_t native_stack_base;

int main(void)
{
	unsigned long old_gs;
	unsigned failures = 0;
	if (syscall(SYS_arch_prctl, ARCH_GET_GS, &old_gs))
		return 2;
	puts("form,gs_base,cases,mismatches,code_relation_cases");
	for (unsigned form = 0; form < form_count; form++) {
		for (unsigned gs = 0; gs <= 32; gs += 32) {
			unsigned mismatches = 0, relation_cases = 0;
			for (unsigned sample = 0; sample < 16; sample++) {
				uint64_t memory[32];
				struct state native = {}, sim;
				for (unsigned word = 0; word < 32; word++)
					memory[word] = UINT64_C(0x1234000000000000) + sample * 256 + word;
				for (unsigned reg = 0; reg < 32; reg++)
					native.r[reg] = forms[form].mode != 1 ?
						(UINT64_C(0x9e3779b97f4a7c15) * (sample + reg)) :
						(uintptr_t)(memory + 8);
				native.r[4] = 0; /* Observer's private, unused architectural SP. */
				native.flags = 0x202;
				if (forms[form].mode == 4) {
					native.flags |= (UINT64_C(0x9e3779b97f4a7c15) * sample) & 0xcd5;
					memcpy(native.vec, memory, sizeof(native.vec));
					memcpy(native.stack, memory + 2, sizeof(native.stack));
				}
				sim = native;
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, (unsigned long)gs))
					return 2;
				forms[form].native(&native);
				forms[form].sim(&sim);
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, old_gs))
					return 2;
				if (forms[form].mode == 3) {
					const struct kprog_code_relation *relation = &code_relations[form];
					int related = sim.r[relation->reg] == relation->token &&
						sim.r[16] == X86_SIM_TAG_CODE &&
						native.r[relation->reg] == (uintptr_t)relation->address;
					for (unsigned reg = 0; reg < 16; reg++)
						if (reg != relation->reg && native.r[reg] != sim.r[reg])
							related = 0;
					relation_cases += related;
					mismatches += !related;
				} else if (forms[form].mode == 4) {
					mismatches += memcmp(&native, &sim, sizeof(native)) != 0;
				} else {
					mismatches += memcmp(native.r, sim.r, sizeof(native.r)) != 0;
				}
			}
			printf("%u,%u,16,%u,%u\n", form, gs, mismatches, relation_cases);
			/* GS=0 is the control; nonzero GS witnesses the lost address input. */
			failures += gs && forms[form].mode == 1 ? mismatches != 16 : mismatches != 0;
		}
	}
	return failures ? 1 : 0;
}
