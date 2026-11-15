/* Compare actual MOV-GS records with the unmodified kprog simulator. */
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
	puts("form,gs_base,cases,mismatches");
	for (unsigned form = 0; form < form_count; form++) {
		for (unsigned gs = 0; gs <= 32; gs += 32) {
			unsigned mismatches = 0;
			for (unsigned sample = 0; sample < 16; sample++) {
				uint64_t memory[32];
				struct state native = {}, sim;
				for (unsigned word = 0; word < 32; word++)
					memory[word] = UINT64_C(0x1234000000000000) + sample * 256 + word;
				for (unsigned reg = 0; reg < 32; reg++)
					native.r[reg] = forms[form].mode == 2 ?
						(UINT64_C(0x9e3779b97f4a7c15) * (sample + reg)) :
						(uintptr_t)(memory + 8);
				native.r[4] = 0; /* Observer's private, unused architectural SP. */
				native.flags = 0x202;
				sim = native;
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, (unsigned long)gs))
					return 2;
				forms[form].native(&native);
				forms[form].sim(&sim);
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, old_gs))
					return 2;
				mismatches += memcmp(native.r, sim.r, sizeof(native.r)) != 0;
			}
			printf("%u,%u,16,%u\n", form, gs, mismatches);
			/* GS=0 is the control; nonzero GS witnesses the lost address input. */
			failures += gs && forms[form].mode == 1 ? mismatches != 16 : mismatches != 0;
		}
	}
	return failures ? 1 : 0;
}
