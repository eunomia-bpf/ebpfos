/* Compare actual records with kprog, retaining its explicit code-pointer relation. */
#define _GNU_SOURCE
#include <asm/prctl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "kprog-operations.h"

uint64_t native_stack_base;

#ifdef KOPS_UD2_OBSERVER
#include <signal.h>
#include <ucontext.h>

static struct state fault_state;
static volatile sig_atomic_t fault_seen;
static uint64_t fault_pc, fault_trap, fault_error, fault_address;
static int fault_code;
static unsigned char signal_stack[65536];

static void capture_ud2(int signal, siginfo_t *info, void *context)
{
	ucontext_t *uc = context;
	const int registers[] = {REG_RAX, REG_RCX, REG_RDX, REG_RBX, REG_RSP,
		REG_RBP, REG_RSI, REG_RDI, REG_R8, REG_R9, REG_R10, REG_R11,
		REG_R12, REG_R13, REG_R14, REG_R15};
	if (signal != SIGILL || (uintptr_t)uc->uc_mcontext.gregs[REG_RIP] !=
		(uintptr_t)forms[0].pc)
		_exit(3);
	for (unsigned reg = 0; reg < 16; reg++)
		fault_state.r[reg] = uc->uc_mcontext.gregs[registers[reg]];
	fault_state.r[4] -= native_stack_base;
	fault_state.flags = uc->uc_mcontext.gregs[REG_EFL];
	memcpy(fault_state.vec, &uc->uc_mcontext.fpregs->_xmm[0], sizeof(fault_state.vec));
	memcpy(fault_state.stack, (void *)(native_stack_base - 64), sizeof(fault_state.stack));
	fault_pc = uc->uc_mcontext.gregs[REG_RIP];
	fault_trap = uc->uc_mcontext.gregs[REG_TRAPNO];
	fault_error = uc->uc_mcontext.gregs[REG_ERR];
	fault_address = (uintptr_t)info->si_addr;
	fault_code = info->si_code;
	fault_seen++;
	/* Fixture recovery follows capture. This is not Linux's kernel WARN path. */
	uc->uc_mcontext.gregs[REG_RIP] = (uintptr_t)forms[0].next_pc;
}
#endif

int main(int argc, char **argv)
{
	unsigned long old_gs;
	unsigned failures = 0;
	unsigned first = 0, stride = 1;
	if (argc == 3) {
		first = strtoul(argv[1], NULL, 10);
		stride = strtoul(argv[2], NULL, 10);
		if (!stride || first >= stride)
			return 2;
	} else if (argc != 1) {
		return 2;
	}
	if (syscall(SYS_arch_prctl, ARCH_GET_GS, &old_gs))
		return 2;
#ifdef KOPS_UD2_OBSERVER
	stack_t alternate = {.ss_sp = signal_stack, .ss_size = sizeof(signal_stack)};
	struct sigaction action = {.sa_sigaction = capture_ud2,
		.sa_flags = SA_SIGINFO | SA_ONSTACK};
	if (sigaltstack(&alternate, NULL) || sigemptyset(&action.sa_mask) ||
		sigaction(SIGILL, &action, NULL))
		return 2;
	FILE *frames = fopen("/output/fault-frames.csv", "w");
	if (!frames)
		return 2;
	fputs("sample,gs_base,pc,signal_address,trap,error,code,saved_flags,input_flags,gpr_equal,flags_equal,vector_equal,stack_equal", frames);
	for (unsigned reg = 0; reg < 16; reg++)
		fprintf(frames, ",r%u", reg);
	fputc('\n', frames);
#endif
	puts("form,gs_base,cases,mismatches,code_relation_cases");
	for (unsigned form = first; form < form_count; form += stride) {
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
				if (forms[form].mode >= 4) {
					native.flags |= (UINT64_C(0x9e3779b97f4a7c15) * sample) & 0xcd5;
					memcpy(native.vec, memory, sizeof(native.vec));
					memcpy(native.stack, memory + 2, sizeof(native.stack));
				}
				sim = native;
#ifdef KOPS_UD2_OBSERVER
				fault_seen = 0;
#endif
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, (unsigned long)gs))
					return 2;
				forms[form].native(&native);
				forms[form].sim(&sim);
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, old_gs))
					return 2;
				if (forms[form].mode == 5) {
#ifdef KOPS_UD2_OBSERVER
					/* #UD delivery adds RF to the saved frame, not to the ISA step. */
					sim.flags |= UINT64_C(1) << 16;
					fprintf(frames, "%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRIu64
						",%" PRIu64 ",%d,%" PRIu64 ",%" PRIu64,
						sample, gs, fault_pc, fault_address, fault_trap, fault_error,
						fault_code, fault_state.flags, sim.flags & ~(UINT64_C(1) << 16));
					fprintf(frames, ",%d,%d,%d,%d",
						!memcmp(fault_state.r, sim.r, 16 * sizeof(uint64_t)),
						fault_state.flags == sim.flags,
						!memcmp(fault_state.vec, sim.vec, sizeof(sim.vec)),
						!memcmp(fault_state.stack, sim.stack, sizeof(sim.stack)));
					for (unsigned reg = 0; reg < 16; reg++)
						fprintf(frames, ",%" PRIu64, fault_state.r[reg]);
					fputc('\n', frames);
					mismatches += fault_seen != 1 || fault_trap != 6 || fault_error != 0 ||
						fault_pc != (uintptr_t)forms[form].pc || fault_address != fault_pc ||
						fault_code != ILL_ILLOPN ||
						memcmp(fault_state.r, sim.r, 16 * sizeof(uint64_t)) ||
						fault_state.flags != sim.flags ||
						memcmp(fault_state.vec, sim.vec, sizeof(sim.vec)) ||
						memcmp(fault_state.stack, sim.stack, sizeof(sim.stack));
#endif
				} else if (forms[form].mode == 3) {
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
#ifdef KOPS_UD2_OBSERVER
	fclose(frames);
#endif
	return failures ? 1 : 0;
}
