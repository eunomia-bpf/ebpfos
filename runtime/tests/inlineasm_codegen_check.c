// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include "../aot/export.h"
struct inlineasm_request {
	char name[64]; uint32_t fd, enabled, native_abi;
	uint64_t input, native, actual, memory_match, registers_match, irq_match;
};
static void *read_file(const char *path, size_t *size)
{
	FILE *file=fopen(path,"rb"); void *data; long length;
	if (!file) return NULL;
	fseek(file,0,SEEK_END); length=ftell(file); rewind(file);
	data=malloc(length); *size=length;
	if (!data || fread(data,1,length,file)!=(size_t)length) {free(data); data=NULL;}
	fclose(file); return data;
}
/* Load only: a full-budget native frame must fit at alignment 8, while
 * realigned 16/32-byte frames still need their saved base and padding.
 */
static int check_frame_budget(void)
{
#ifdef CONFIG_BPF_STACK_SHIFT
	const unsigned int budget = 1U << CONFIG_BPF_STACK_SHIFT;
#else
	const unsigned int budget = 512;
#endif
	struct bpf_insn code[] = {{.code=BPF_ALU64|BPF_MOV|BPF_K}, {.code=BPF_JMP|BPF_EXIT}};
	int failed=0;

	for (unsigned int align=8; align<=32; align*=2) {
		struct btf *types=btf__new_empty();
		struct bpf_func_info fn={}; char tag[80], log[32768]={};
		int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
		btf__add_func_proto(types,integer);
		fn.type_id=btf__add_func(types,"frame_budget",BTF_FUNC_GLOBAL,integer+1);
		snprintf(tag,sizeof(tag),"bpf:stack-args:0:0:%u:%u",budget,align);
		btf__add_decl_tag(types,tag,fn.type_id,-1);
		if (btf__load_into_kernel(types)) return 1;
		LIBBPF_OPTS(bpf_prog_load_opts,opts,.prog_flags=BPF_F_EBPFOS_COMPONENT,
			.prog_btf_fd=btf__fd(types),.func_info=&fn,.func_info_cnt=1,
			.func_info_rec_size=sizeof(fn),.log_level=1,.log_buf=log,.log_size=sizeof(log));
		int fd=bpf_prog_load(BPF_PROG_TYPE_RAW_TRACEPOINT,"frame_budget","GPL",code,2,&opts);
		struct bpf_prog_info info={}; uint32_t length=sizeof(info);
		int verified=fd>=0 && !bpf_prog_get_info_by_fd(fd,&info,&length) &&
			info.tier==BPF_PROG_TIER_VERIFIED && info.jited_prog_len;
		int match=align==8 ? verified : fd<0 && strstr(log,"Too large");
		printf("frame-budget alignment=%u local=%u accepted=%d match=%d log=%s\n",align,budget,fd>=0,match,log);
		failed|=!match;
		if (fd>=0) close(fd);
		btf__free(types);
	}
	return failed;
}
/* Boundary/random state mix follows kprog/fidelity/driver.c's paired CPU
 * observation method. No simulator or generated source is imported here.
 */
static unsigned long fidelity_input(unsigned int index, uint64_t *seed)
{
	if (index < 128) {
		uint64_t edge = (UINT64_C(1) << (index / 2)) - 1;
		return index & 1 ? ~edge : edge;
	}
	*seed ^= *seed << 13; *seed ^= *seed >> 7; *seed ^= *seed << 17;
	return *seed;
}
/* Load a kernel-supplied address word under the existing pointer contract.
 * The module checks the internal probe instruction and exception entry before
 * running; the public dump intentionally sanitizes probe modes back to MEM.
 * The fixed destination tests the JIT independently of allocator choices.
 */
static int check_probe_register(int device)
{
	const unsigned char sizes[] = {BPF_B,BPF_H,BPF_W,BPF_DW,BPF_B,BPF_H,BPF_W};
		struct btf *types = btf__new_empty();
	struct bpf_func_info fn = {};
	int failed = 0;
	int integer = btf__add_int(types,"unsigned long",8,0);
	int pointer = btf__add_ptr(types,0);
	int proto = btf__add_func_proto(types,integer);
	btf__add_func_param(types,"input",pointer);
	fn.type_id = btf__add_func(types,"probe_register",BTF_FUNC_GLOBAL,proto);
	btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",fn.type_id,-1);
	btf__add_decl_tag(types,"arg:untrusted",fn.type_id,0);
	btf__add_decl_tag(types,"arg:nonnull",fn.type_id,0);
	if (btf__load_into_kernel(types)) {btf__free(types); return 1;}
	for (unsigned int mode=0; mode<sizeof(sizes); mode++) {
		char log[32768] = {};
		struct bpf_insn translated[8] = {};
		struct bpf_insn code[] = {
			{.code=BPF_LDX|BPF_DW|BPF_MEM,.dst_reg=2,.src_reg=1},
			{.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=12,.imm=-1},
			{.code=BPF_LDX|sizes[mode]|(mode<4?BPF_MEM:BPF_MEMSX),.dst_reg=12,.src_reg=2},
			{.code=BPF_ALU64|BPF_MOV|BPF_X,.dst_reg=0,.src_reg=12},
			{.code=BPF_JMP|BPF_EXIT},
		};
		LIBBPF_OPTS(bpf_prog_load_opts,opts,
			.prog_flags=BPF_F_EBPFOS_COMPONENT,.expected_attach_type=BPF_TRACE_REPLACE,
			.prog_btf_fd=btf__fd(types),.func_info=&fn,.func_info_cnt=1,
			.func_info_rec_size=sizeof(fn),.log_level=1,.log_buf=log,.log_size=sizeof(log));
		int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"probe_register","GPL",code,5,&opts);
		struct bpf_prog_info info={.xlated_prog_len=sizeof(translated),
			.xlated_prog_insns=(uintptr_t)translated}; uint32_t length=sizeof(info);
		int load_errno=fd<0?errno:0;
		int info_rc=fd<0?-1:bpf_prog_get_info_by_fd(fd,&info,&length);
		printf("probe-register-load mode=%u fd=%d load_errno=%d info_rc=%d tier=%u jit=%u xlated=%u opcode=%u dst=%u\n",
			mode,fd,load_errno,info_rc,info.tier,info.jited_prog_len,info.xlated_prog_len,
			translated[2].code,translated[2].dst_reg);
		if (fd<0 || info_rc ||
		    !info.jited_prog_len || info.tier!=BPF_PROG_TIER_VERIFIED ||
		    translated[2].dst_reg!=12) {
			printf("probe-register mode=%u load-failed error=%d log=%s\n",mode,errno,log);
			failed=1; if(fd>=0)close(fd); continue;
		}
		for (unsigned int fault=0; fault<2; fault++) {
			uint64_t seed=UINT64_C(0x6b70726f67460001);
			unsigned int mismatches=0;
			for (unsigned int i=0; i<1024; i++) {
				struct inlineasm_request request={.fd=fd,.enabled=fault,.native_abi=mode,
					.input=fidelity_input(i,&seed)};
				int status=ioctl(device,1,&request);
				int match=!status && request.native==request.actual && request.memory_match &&
					request.registers_match && request.irq_match;
				if(!match && !mismatches) printf("probe-register-first mode=%u fault=%u input=%llu native=%llu actual=%llu status=%d\n",
					mode,fault,(unsigned long long)request.input,(unsigned long long)request.native,
					(unsigned long long)request.actual,status);
				mismatches+=!match;
			}
			printf("probe-register mode=%u fault=%u cases=1024 mismatches=%u\n",mode,fault,mismatches);
			failed|=mismatches!=0;
		}
		close(fd);
	}
	btf__free(types);return failed;
}
int main(int argc, char **argv)
{
	char path[512], name[64]; unsigned int frame; size_t record_size=0;
	FILE *manifest, *exports=NULL; void *records=NULL; int device, failed=0;
	struct btf *btf=NULL;
	bool aot=false, fidelity=false, claims=false;
	if (argc<2 || argc>5) return 2;
	for (int arg=2;arg<argc;arg++) {
		if (!strcmp(argv[arg],"--aot")) aot=true;
		else if (!strcmp(argv[arg],"--fidelity")) fidelity=true;
		else if (!strcmp(argv[arg],"--claims")) claims=true;
		else return 2;
	}
	if (claims && aot) return 2;
	if (claims) fidelity=true;
	setvbuf(stdout,NULL,_IONBF,0);
	snprintf(path,sizeof(path),"%s/entries",argv[1]); manifest=fopen(path,"r");
	device=open(aot ? "/dev/inlineasm_codegen_aot" : "/dev/inlineasm_codegen",O_RDWR);
	if (!manifest || device<0) return 2;
	if (!aot) {
		if (!claims) failed|=check_frame_budget();
		if (fidelity && !claims) failed|=check_probe_register(device);
		snprintf(path,sizeof(path),"%s/records",argv[1]); records=read_file(path,&record_size);
		if (!claims) exports=fopen("/output/exports.csv","w");
		if (!records || (!claims && !exports)) return 2;
		snprintf(path,sizeof(path),"%s/compiled.bpf.o",argv[1]);
		btf=btf__parse_elf(path,NULL);
		if (libbpf_get_error(btf) || btf__load_into_kernel(btf)) return 2;
	}
	while (fscanf(manifest,"%63s %u",name,&frame)==2) {
		char *log=calloc(1,32768); size_t size; void *code=NULL;
		struct bpf_func_info function={};
		struct bpf_prog_info info={}; uint32_t length=sizeof(info);
		int fd=-1;
		bool verified=false;
		if (!log) return 2;
		LIBBPF_OPTS(bpf_prog_load_opts,opts,.prog_flags=BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL,
			.expected_attach_type=fidelity?BPF_TRACE_REPLACE:0,
			.log_level=claims?2:1,.log_buf=log,.log_size=32768,
			.trusted_stack_sizes=&frame,.trusted_stack_size_cnt=1,
			.native_seqs=records,.native_seqs_size=record_size);
		if (!aot) {
			snprintf(path,sizeof(path),"inlineasm_case_%s",name);
			function.type_id=btf__find_by_name_kind(btf,path,BTF_KIND_FUNC);
			opts.prog_btf_fd=btf__fd(btf); opts.func_info=&function;
			opts.func_info_cnt=1; opts.func_info_rec_size=sizeof(function);
			snprintf(path,sizeof(path),"%s/%s.insns",argv[1],name); code=read_file(path,&size);
			if (!code) return 2;
			opts.prog_flags=BPF_F_EBPFOS_COMPONENT;
			opts.trusted_stack_sizes=NULL; opts.trusted_stack_size_cnt=0;
			fd=bpf_prog_load(fidelity?BPF_PROG_TYPE_TRACING:BPF_PROG_TYPE_RAW_TRACEPOINT,"inlineasm","GPL",code,size/8,&opts);
			while (fd<0 && errno==ENOSPC && opts.log_true_size>opts.log_size) {
				char *expanded=realloc(log,opts.log_true_size);
				if (!expanded) {failed=1; goto next;}
				log=expanded; opts.log_buf=log; opts.log_size=opts.log_true_size;
				memset(log,0,opts.log_size);
				printf("normal-log-grow name=%s bytes=%u\n",name,opts.log_size);
				fd=bpf_prog_load(fidelity?BPF_PROG_TYPE_TRACING:BPF_PROG_TYPE_RAW_TRACEPOINT,"inlineasm","GPL",code,size/8,&opts);
			}
			verified=fd>=0;
			int load_error=verified?0:errno;
			if (claims) {
				snprintf(path,sizeof(path),"/output/claims-%s.log",name);
				FILE *claim=fopen(path,"w");
				if (!claim) return 2;
				int write_failed=fputs(log,claim)==EOF;
				write_failed|=fclose(claim)!=0;
				if (write_failed) return 2;
				if (!verified) {
					printf("claim-skip name=%s reason=verification-rejected error=%d\n",name,-load_error);
					goto next;
				}
			}
			if (!verified) {
				printf("normal-load name=%s accepted=0 error=%d log=%s\n",name,-errno,log);
				memset(log,0,opts.log_size);
				opts.prog_flags|=BPF_F_TRUSTED_KERNEL;
				opts.trusted_stack_sizes=&frame; opts.trusted_stack_size_cnt=1;
				fd=bpf_prog_load(fidelity?BPF_PROG_TYPE_TRACING:BPF_PROG_TYPE_RAW_TRACEPOINT,"inlineasm","GPL",code,size/8,&opts);
			}
			printf("load name=%s fd=%d frame=%u tier=%s log=%s\n",name,fd,frame,verified?"verified":"trusted",claims?"saved":log);
			if (fd<0) {failed=1; goto next;}
			if (bpf_prog_get_info_by_fd(fd,&info,&length) ||
			    info.tier!=(verified?BPF_PROG_TIER_VERIFIED:BPF_PROG_TIER_TRUSTED) || !info.jited_prog_len)
				{failed=1; close(fd); goto next;}
			if (!claims) failed|=aot_export_fd(fd,name,"/output",exports)!=0;
		}
		for (unsigned int enabled=0;enabled<2;enabled++) {
			const unsigned long inputs[]={0,1,19,1024};
			const unsigned int count=fidelity?1024:sizeof(inputs)/sizeof(inputs[0]);
			uint64_t seed=UINT64_C(0x6b70726f67460001);
			unsigned int mismatches=0;
			for (unsigned int i=0;i<count;i++) {
				struct inlineasm_request request={.fd=fd,.enabled=enabled,.native_abi=fidelity,
					.input=fidelity?fidelity_input(i,&seed):inputs[i]};
				strcpy(request.name,name);
				int status=ioctl(device,0,&request);
				int match=!status && request.native==request.actual && request.memory_match && request.registers_match && request.irq_match;
				if (claims || !fidelity || !match) {
					printf("compare name=%s input=%llu enabled=%u native=%llu actual=%llu memory=%llu registers=%llu irq=%llu match=%d",name,
						(unsigned long long)request.input,enabled,(unsigned long long)request.native,(unsigned long long)request.actual,
						(unsigned long long)request.memory_match,(unsigned long long)request.registers_match,(unsigned long long)request.irq_match,match);
					if (claims) printf(" status=%d",status);
					putchar('\n');
				}
				failed|=!match;
				mismatches+=!match;
			}
			if (fidelity) printf("fidelity-summary name=%s enabled=%u tier=%s cases=%u boundary=128 random=896 mismatches=%u\n",
				name,enabled,aot?"aot":verified?"verified":"trusted",count,mismatches);
		}
		if (fd>=0) close(fd);
next:
		free(code);
		free(log);
	}
	close(device); fclose(manifest); if (exports) fclose(exports); free(records); btf__free(btf);
	return failed;
}
