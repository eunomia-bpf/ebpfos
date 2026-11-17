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

#ifdef KOPS_REGISTER_BPF
#include <bpf/libbpf.h>
#include <sys/wait.h>
static struct bpf_object *model_objects[KOPS_MODEL_OBJECTS];
static int model_programs[sizeof(forms)/sizeof(forms[0])], model_map = -1;

static int load_model(void)
{
	static char log[1<<20];
	FILE *info_out=fopen("/output/model-info.csv","w");
	if (!info_out) return 1;
	fputs("form,flags,bpf_instructions,jit_bytes\n",info_out);
	for (unsigned index=0;index<KOPS_MODEL_OBJECTS;index++) {
		char name[128];snprintf(name,sizeof(name),"/model-%u.o",index);
		struct bpf_object_open_opts options = {.sz=sizeof(options),
			/* libbpf collects diagnostics after a failed normal load.
			 * A successful verbose trace can itself exceed this buffer. */
			.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=0};
		struct bpf_object *object=bpf_object__open_file(name,&options);
		if (libbpf_get_error(object)) return 1;
		model_objects[index]=object;
		struct bpf_map *map=bpf_object__find_map_by_name(object,"observations");
		if (!map || (model_map>=0 && bpf_map__reuse_fd(map,model_map))) return 1;
		log[0]=0;
		int result=bpf_object__load(object);
		snprintf(name,sizeof(name),"/output/model-load-%u.log",index);
		FILE *out=fopen(name,"w");if(!out)return 1;
		fputs(log,out);fclose(out);if(result)return 1;
		if (model_map<0) model_map=bpf_map__fd(map);
		for (unsigned form=index;form<form_count;form+=KOPS_MODEL_OBJECTS) {
			snprintf(name,sizeof(name),"observe_registers_%u",form);
			struct bpf_program *program=bpf_object__find_program_by_name(object,name);
			if (!program) return 1;
			model_programs[form]=bpf_program__fd(program);
			struct bpf_prog_info info={};
			union bpf_attr attr={.info={.bpf_fd=model_programs[form],
				.info_len=sizeof(info),.info=(uintptr_t)&info}};
			if (syscall(__NR_bpf,BPF_OBJ_GET_INFO_BY_FD,&attr,sizeof(attr))) return 1;
			fprintf(info_out,"%u,%u,%u,%u\n",form,bpf_program__flags(program),
				info.xlated_prog_len/8,info.jited_prog_len);
		}
	}
	fclose(info_out);return 0;
}

static int execute_model(unsigned key, unsigned form, const struct state *input,
			 struct state *output)
{
	struct model_observation value={.state=*input,.native_base=native_stack_base,
		.args=model_arguments[form]};
	union bpf_attr map={.map_fd=model_map,.key=(uintptr_t)&key,.value=(uintptr_t)&value,.flags=BPF_ANY};
	if (syscall(__NR_bpf,BPF_MAP_UPDATE_ELEM,&map,sizeof(map))) return -1;
	unsigned char packet[64]={};struct __sk_buff context={.mark=key};
	union bpf_attr run={.test={.prog_fd=model_programs[form],.data_size_in=sizeof(packet),
		.data_in=(uintptr_t)packet,.ctx_size_in=sizeof(context),.ctx_in=(uintptr_t)&context,.repeat=1}};
	if (syscall(__NR_bpf,BPF_PROG_TEST_RUN,&run,sizeof(run))) return -1;
	if (syscall(__NR_bpf,BPF_MAP_LOOKUP_ELEM,&map,sizeof(map))) return -1;
	*output=value.state;return 0;
}
#endif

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
#ifdef KOPS_REGISTER_BPF
	if (argc==3 && !strcmp(argv[1],"--bpf-observer")) {
		unsigned workers=strtoul(argv[2],NULL,10);
		if (!workers || workers>4 || load_model()) return 1;
		pid_t children[4];
		for(unsigned index=0;index<workers;index++) {
			children[index]=fork();
			if(children[index]<0)return 1;
			if(!children[index]) {
				char path[96],first[16],stride[16];
				snprintf(path,sizeof(path),"/output/check-%u.csv",index);
				if(!freopen(path,"w",stdout))_exit(2);
				snprintf(first,sizeof(first),"%u",index);snprintf(stride,sizeof(stride),"%u",workers);
				char *arguments[]={argv[0],first,stride,NULL};
				int result=main(3,arguments);fflush(stdout);_exit(result);
			}
		}
		int result=0;
		for(unsigned index=0;index<workers;index++) {
			int status;
			if(waitpid(children[index],&status,0)!=children[index] ||
			   !WIFEXITED(status) || WEXITSTATUS(status))result=1;
		}
		for (unsigned index=0;index<KOPS_MODEL_OBJECTS;index++)
			bpf_object__close(model_objects[index]);
		return result;
	}
#endif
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
	puts("form,gs_base,cases,mismatches,code_relation_cases"
#ifdef KOPS_REGISTER_BPF
	     ",bpf_mismatches"
#endif
	);
	for (unsigned form = first; form < form_count; form += stride) {
		for (unsigned gs = 0; gs <= 32; gs += 32) {
			unsigned mismatches = 0, relation_cases = 0;
#ifdef KOPS_REGISTER_BPF
			unsigned bpf_mismatches=0;
#endif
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
#ifdef KOPS_REGISTER_BPF
				struct state input=sim, bpf;
#endif
#ifdef KOPS_UD2_OBSERVER
				fault_seen = 0;
#endif
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, (unsigned long)gs))
					return 2;
				forms[form].native(&native);
				forms[form].sim(&sim);
				if (syscall(SYS_arch_prctl, ARCH_SET_GS, old_gs))
					return 2;
#ifdef KOPS_REGISTER_BPF
				if(execute_model(first,form,&input,&bpf)) {
					perror("execute BPF register adapter");return 2;
				}
				unsigned different=memcmp(&native,&bpf,sizeof(native))!=0;
				bpf_mismatches+=different;mismatches+=different;
#endif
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
			printf("%u,%u,16,%u,%u", form, gs, mismatches, relation_cases);
#ifdef KOPS_REGISTER_BPF
			printf(",%u",bpf_mismatches);
#endif
			putchar('\n');
			/* GS=0 is the control; nonzero GS witnesses the lost address input. */
			failures += gs && forms[form].mode == 1 ? mismatches != 16 : mismatches != 0;
		}
	}
#ifdef KOPS_UD2_OBSERVER
	fclose(frames);
#endif
	return failures ? 1 : 0;
}
