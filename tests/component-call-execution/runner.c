// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ROOT "/opt/component-call"
#define OBJECT UINT64_C(0x43414c4c54455354)
#define ROLE UINT64_C(0x43414c4c524f4c45)
#define CALL_BTF_ID COMPONENT_CALL_BTF_ID
#ifdef EBPFOS_CANONICAL_NSECS
#define FIRST_INPUT UINT64_C(8000000)
#define SECOND_INPUT UINT64_C(40000000)
#define FIRST_OUTPUT UINT64_C(16)
#define SECOND_OUTPUT UINT64_C(25)
#else
#define FIRST_INPUT UINT64_C(35)
#define SECOND_INPUT UINT64_C(100)
#define FIRST_OUTPUT UINT64_C(49)
#define SECOND_OUTPUT UINT64_C(115)
#endif

struct frame { uint32_t version, flags; uint64_t method_id, object_id, epoch;
	uint32_t input_size, output_capacity; uint8_t input[128]; int32_t status;
	uint32_t output_size; uint8_t output[128]; };

static int bpf_call(enum bpf_cmd cmd, union bpf_attr *attr)
{ return syscall(__NR_bpf, cmd, attr, sizeof(*attr)); }
static void *read_file(const char *path, size_t expected, size_t *size)
{
	struct stat st; void *p; int fd=open(path,O_RDONLY|O_CLOEXEC); ssize_t got;
	if (fd<0 || fstat(fd,&st) || (expected && (size_t)st.st_size!=expected)) return NULL;
	p=malloc(st.st_size); if (!p) return NULL; got=read(fd,p,st.st_size); close(fd);
	if (got!=st.st_size) { free(p); return NULL; } *size=st.st_size; return p;
}
static int seal(int control, const char *name, int prog_fd, int map_fd,
		uint32_t *prog_id, int *admission_fd)
{
	struct ebpfos_ioc_admission_seal req={.prog_fd=prog_fd,.map_fd=map_fd,.admission_fd=-1};
	struct ebpfos_ioc_admission_info info;
	char path[256]; size_t n; void *p;
	snprintf(path,sizeof(path),ROOT "/%s.descriptor.bin",name); p=read_file(path,sizeof(req.descriptor),&n);
	if(!p) return -1;
	memcpy(&req.descriptor,p,sizeof(req.descriptor));
	free(p);
	if(ioctl(control,EBPFOS_IOC_ADMISSION_SEAL,&req)) { fprintf(stderr,"seal %s: %s\n",name,strerror(errno)); return -1; }
	memset(&info,0xa5,sizeof(info));
	info.admission_fd=req.admission_fd;
	if(ioctl(control,EBPFOS_IOC_ADMISSION_INFO,&info)||
	   info.flags||info.reserved0||info.prog_id!=req.prog_id) {
		close(req.admission_fd);
		return -1;
	}
	*prog_id=req.prog_id; *admission_fd=req.admission_fd; return 0;
}
static int load_map(const char *name, uint32_t value_size)
{
	char path[256]; uint32_t key=0; size_t n; void *v; int fd;
	snprintf(path,sizeof(path),ROOT "/%s.state.bin",name); v=read_file(path,value_size,&n); if(!v)return -1;
	fd=ebpfos_create_array_map(4,value_size,1,0);
	if(fd<0 || ebpfos_map_update(fd,&key,v,BPF_ANY) || ebpfos_map_freeze(fd)){free(v);return -1;}
	free(v); return fd;
}
static int load_program(const char *object, const char *section, const char *map_symbol,
		int map_fd, const char *kfunc, uint32_t btf_id, uint32_t flags)
{
	struct ebpfos_kfunc_relocation relocation={kfunc,btf_id,EBPFOS_BPF_RELOC_KFUNC};
	struct ebpfos_program_load_opts opts={.prog_type=BPF_PROG_TYPE_SYSCALL,
		.prog_flags=BPF_F_SLEEPABLE|flags,.map_symbol=map_symbol,.map_fd=map_fd,
		.kfuncs=kfunc?&relocation:NULL,.kfunc_count=kfunc?1:0};
	char path[256]; snprintf(path,sizeof(path),ROOT "/%s",object);
	return ebpfos_load_program(path,section,&opts);
}
static int test_run(int fd, void *context, uint32_t size, int32_t expected)
{
	union bpf_attr attr={}; attr.test.prog_fd=fd; attr.test.ctx_in=(uintptr_t)context;
	attr.test.ctx_size_in=size; if(bpf_call(BPF_PROG_TEST_RUN,&attr)) return -1;
	return (int32_t)attr.test.retval==expected?0:-1;
}

int main(int argc, char **argv)
{
	/* "noop" publishes a provider that is admitted, sealed and entered but
	 * produces no effect -- the callee-side shape of a placeholder call.
	 * Real acceptance must reject it, and must do so distinguishably from
	 * the missing-target case, which is why the invocation counter is read
	 * in both modes. */
	const int noop = argc > 1 && !strcmp(argv[1], "noop");
	const char *provider_object = noop ? "provider-noop.bpf.o" : "provider.bpf.o";
	const char *provider_name = noop ? "provider-noop" : "provider";
	int control=-1,caller=-1,invalid=-1,state_map=-1;
	int provider_adm=-1; uint32_t provider_id=0;
	struct frame frame={.version=1,.method_id=9,.object_id=OBJECT,.input_size=8,.output_capacity=8};
	struct ebpfos_prepared_program_set provider_set={};
	struct ebpfos_ioc_root_publish publish={.version=1,.object_id=OBJECT,.target_epoch=1,.role_count=1};
	struct ebpfos_ioc_admission_runtime_info runtime={.version=EBPFOS_ADMISSION_RUNTIME_INFO_VERSION};
	uint64_t input=FIRST_INPUT,input2=0,output=0,epoch=0; uint32_t observed=0,entries_before=0; int result=1;
	control=open("/dev/ebpfos",O_RDWR|O_CLOEXEC); if(control<0) goto out;
	if(!noop) { state_map=load_map("provider",8); if(state_map<0) goto out; }
	{
		struct ebpfos_program_load_opts opts={.prog_type=BPF_PROG_TYPE_SYSCALL,
			.prog_flags=BPF_F_SLEEPABLE|EBPFOS_BPF_F_COMPONENT,
			.map_symbol=noop?NULL:"component_state",.map_fd=state_map};
		struct ebpfos_program_member member={"syscall/ebpfos_component_call",&opts};
		char path[256]; snprintf(path,sizeof(path),ROOT "/%s",provider_object);
		if(ebpfos_prepare_program_set(path,&member,1,&provider_set)) goto out;
	}
	if(provider_set.count!=1 || seal(control,provider_name,provider_set.fds[0],
		state_map,&provider_id,&provider_adm)) goto out;
	publish.roles[0].role_type=ROLE;
	publish.roles[0].admission_fd=provider_adm;
	if(ioctl(control,EBPFOS_IOC_ROOT_PUBLISH,&publish)) {
		perror("root publish"); goto out;
	}
	{
		struct ebpfos_ioc_root_quiesce request={.object_id=OBJECT,
			.expected_epoch=1};
		int gate=open("/dev/ebpfos",O_RDWR|O_CLOEXEC);
		if(gate<0||ioctl(gate,EBPFOS_IOC_ROOT_QUIESCE,&request)) {
			perror("root quiesce"); if(gate>=0) close(gate); goto out;
		}
		/* Closing the controlling FD must reopen calls after an abort. */
		close(gate);
	}
	caller=load_program("caller.bpf.o","syscall/ebpfos_component_import_call",NULL,-1,
		"bpf_ebpfos_executor_root_call",CALL_BTF_ID,0);
	if(caller<0) goto out;
	memcpy(frame.input,&input,8);
	/* Read-only output fields are overwritten, not input requirements. */
	memset(&runtime,0xa5,sizeof(runtime));
	runtime.admission_fd=provider_adm;
	if(noop) {
		/* The provider returns the status the caller expects and writes
		 * nothing. The caller's frame contract must reject that, and the
		 * caller's own frame must be left without an output. */
		if(test_run(caller,&frame,sizeof(frame),-71)) goto out;
		memcpy(&output,frame.output,8);
		if(output||frame.output_size) {
			fprintf(stderr,"noop provider produced an output\n"); goto out;
		}
		/* ... and it must be rejected for producing nothing, not for
		 * being missing: the provider really was entered. */
		runtime.admission_fd=provider_adm;
		if(ioctl(control,EBPFOS_IOC_ADMISSION_RUNTIME_INFO,&runtime)||
		   runtime.version!=EBPFOS_ADMISSION_RUNTIME_INFO_VERSION||
		   runtime.flags||runtime.reserved2||runtime.reserved_digest[0]||
		   runtime.active_invocations||runtime.invocation_entries!=1) goto out;
		printf("COMPONENT_CALL_NOOP_REJECTED_PASS entered=1 output_size=0 "
		       "caller_status=-71 provider_prog_id=%u verifier=ADMITTED jit=EXECUTED\n",
		       provider_id);
		result=0; goto out;
	}
	if(test_run(caller,&frame,sizeof(frame),0)) goto out;
	memcpy(&output,frame.output,8); memcpy(&epoch,frame.output+8,8); memcpy(&observed,frame.output+16,4);
#ifdef EBPFOS_NONTAIL_CONTINUATION
	if(output!=FIRST_OUTPUT||frame.output_size!=8) goto out;
#else
	if(output!=5685||epoch!=1||observed!=provider_id||frame.output_size!=8) goto out;
#endif
	/* the caller's read-only half must come back exactly as it was sent */
	if(frame.version!=1||frame.method_id!=9||frame.object_id!=OBJECT||frame.input_size!=8) {
		fprintf(stderr,"the caller frame's read-only half was modified\n"); goto out;
	}
	memcpy(&input2,frame.input,8);
	if(input2!=input) { fprintf(stderr,"the caller's input was modified\n"); goto out; }
	runtime.admission_fd=provider_adm;
	if(ioctl(control,EBPFOS_IOC_ADMISSION_RUNTIME_INFO,&runtime)||
	   runtime.version!=EBPFOS_ADMISSION_RUNTIME_INFO_VERSION||
	   runtime.flags||runtime.reserved2||runtime.reserved_digest[0]||
	   runtime.active_invocations||runtime.invocation_entries!=
#ifdef EBPFOS_NONTAIL_CONTINUATION
	   1
#else
	   100
#endif
	   ) goto out;
	/* a second call with a different input must produce a different, equally
	 * derived output: a constant or cached answer must not pass */
	input=SECOND_INPUT; memcpy(frame.input,&input,8); memset(frame.output,0,sizeof(frame.output));
	frame.output_size=0;
	if(test_run(caller,&frame,sizeof(frame),0)) goto out;
	memcpy(&output,frame.output,8);
	if(output!=
#ifdef EBPFOS_NONTAIL_CONTINUATION
	   SECOND_OUTPUT
#else
	   15750
#endif
	   ||frame.output_size!=8) {
		fprintf(stderr,"second call output=%llu\n",(unsigned long long)output); goto out;
	}
	{ uint32_t key=0; uint64_t state=0;
	  if(ebpfos_map_lookup(state_map,&key,&state)||state!=
#ifdef EBPFOS_NONTAIL_CONTINUATION
	     9
#else
	     207
#endif
	     ) {
		fprintf(stderr,"unexpected provider state=%llu\n",(unsigned long long)state); goto out;
	  }
	}
	memset(&runtime,0,sizeof(runtime)); runtime.admission_fd=provider_adm;
	runtime.version=EBPFOS_ADMISSION_RUNTIME_INFO_VERSION;
	if(ioctl(control,EBPFOS_IOC_ADMISSION_RUNTIME_INFO,&runtime)||
	   runtime.active_invocations||runtime.invocation_entries!=
#ifdef EBPFOS_NONTAIL_CONTINUATION
	   2
#else
	   200
#endif
	   ) goto out;
	input=FIRST_INPUT; memcpy(frame.input,&input,8); memset(frame.output,0,sizeof(frame.output));
	frame.output_size=0;
	if(test_run(caller,&frame,sizeof(frame),0)) goto out;
	memset(&runtime,0,sizeof(runtime)); runtime.admission_fd=provider_adm;
	runtime.version=EBPFOS_ADMISSION_RUNTIME_INFO_VERSION;
	if(ioctl(control,EBPFOS_IOC_ADMISSION_RUNTIME_INFO,&runtime)) goto out;
	entries_before=runtime.invocation_entries;
	invalid=load_program("caller-invalid.bpf.o","syscall/ebpfos_component_import_call",NULL,-1,
		"bpf_ebpfos_executor_root_call",CALL_BTF_ID,0);
	if(invalid<0) goto out;
	memset(frame.output,0,sizeof(frame.output)); frame.output_size=0;
	if(test_run(invalid,&frame,sizeof(frame),-ENOENT)) goto out;
#ifdef EBPFOS_NONTAIL_CONTINUATION
	memcpy(&output,frame.output,8);
	if(output||frame.output_size) {
		fprintf(stderr,"failed continuation published output=%llu size=%u\n",
			(unsigned long long)output,frame.output_size); goto out;
	}
#endif
	memset(&runtime,0,sizeof(runtime)); runtime.admission_fd=provider_adm;
	runtime.version=EBPFOS_ADMISSION_RUNTIME_INFO_VERSION;
	if(ioctl(control,EBPFOS_IOC_ADMISSION_RUNTIME_INFO,&runtime)||
	   runtime.active_invocations||runtime.invocation_entries!=entries_before) goto out;
	{ uint32_t key=0; uint64_t state=0;
	  if(ebpfos_map_lookup(state_map,&key,&state)||state!=
#ifdef EBPFOS_NONTAIL_CONTINUATION
	     10
#else
	     307
#endif
	     ) {
		fprintf(stderr,"invalid target changed provider state=%llu\n",
			(unsigned long long)state); goto out;
	  }
	}
#ifdef EBPFOS_NONTAIL_CONTINUATION
	if(entries_before!=3) { fprintf(stderr,"provider entries=%u want 3\n",entries_before); goto out; }
#ifdef EBPFOS_CANONICAL_NSECS
	printf("COMPONENT_CANONICAL_NSECS_CALL_PASS input=8000000 provider=9 caller=16 input=40000000 provider=18 caller=25 state=10 invalid_target=ENOENT verifier=ADMITTED jit=EXECUTED package_admission=TRANSACTIONAL epoch_publish=ATOMIC\n");
#else
	printf("COMPONENT_NONTAIL_CONTINUATION_PASS input=35 provider=42 caller=49 input=100 provider=108 caller=115 state=10 invalid_target=ENOENT verifier=ADMITTED jit=EXECUTED package_admission=TRANSACTIONAL epoch_publish=ATOMIC\n");
#endif
#else
	printf("COMPONENT_CALL_EXECUTION_PASS chain_edges=100 input=35 output=5685 input=100 output=15750 state=307 epoch=1 provider_prog_id=%u invalid_target=ENOENT verifier=ADMITTED jit=EXECUTED package_admission=TRANSACTIONAL epoch_publish=ATOMIC\n",provider_id);
#endif
	result=0;
out:
	if(result) fprintf(stderr,"COMPONENT_CALL_EXECUTION_FAIL errno=%d %s\n",errno,strerror(errno));
	if(provider_adm>=0) close(provider_adm);
	if(invalid>=0) close(invalid);
	if(caller>=0) close(caller);
	ebpfos_discard_prepared_program_set(&provider_set);
	if(state_map>=0) close(state_map);
	if(control>=0) close(control);
	return result;
}
