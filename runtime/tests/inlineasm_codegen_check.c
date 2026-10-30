// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
struct inlineasm_request {
	char name[64]; uint32_t fd, enabled;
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
int main(int argc, char **argv)
{
	char path[512], name[64]; unsigned int frame; size_t record_size;
	FILE *manifest; void *records; int device, failed=0;
	if (argc!=2) return 2;
	setvbuf(stdout,NULL,_IONBF,0);
	snprintf(path,sizeof(path),"%s/records",argv[1]); records=read_file(path,&record_size);
	snprintf(path,sizeof(path),"%s/entries",argv[1]); manifest=fopen(path,"r");
	device=open("/dev/inlineasm_codegen",O_RDWR);
	if (!records || !manifest || device<0) return 2;
	while (fscanf(manifest,"%63s %u",name,&frame)==2) {
		char log[32768]={}; size_t size; void *code;
		struct btf *btf=btf__new_empty(); struct bpf_func_info function={};
		struct bpf_prog_info info={}; uint32_t length=sizeof(info);
		int integer=btf__add_int(btf,"unsigned long",8,0), pointer=btf__add_ptr(btf,0);
		int proto=btf__add_func_proto(btf,integer), fd;
		LIBBPF_OPTS(bpf_prog_load_opts,opts,.prog_flags=BPF_F_EBPFOS_COMPONENT|BPF_F_TRUSTED_KERNEL,
			.log_level=1,.log_buf=log,.log_size=sizeof(log),
			.trusted_stack_sizes=&frame,.trusted_stack_size_cnt=1,
			.native_seqs=records,.native_seqs_size=record_size);
		btf__add_func_param(btf,"context",pointer);
		snprintf(path,sizeof(path),"inlineasm_case_%s",name);
		function.type_id=btf__add_func(btf,path,BTF_FUNC_GLOBAL,proto);
		if (btf__load_into_kernel(btf)) return 2;
		opts.prog_btf_fd=btf__fd(btf); opts.func_info=&function;
		opts.func_info_cnt=1; opts.func_info_rec_size=sizeof(function);
		snprintf(path,sizeof(path),"%s/%s.insns",argv[1],name); code=read_file(path,&size);
		if (!code) return 2;
		opts.prog_flags=BPF_F_EBPFOS_COMPONENT;
		opts.trusted_stack_sizes=NULL; opts.trusted_stack_size_cnt=0;
		fd=bpf_prog_load(BPF_PROG_TYPE_RAW_TRACEPOINT,"inlineasm","GPL",code,size/8,&opts);
		int rejected=fd<0 && strstr(log,"native sequence requires the privileged trusted kernel tier");
		printf("normal name=%s rejected=%d log=%s\n",name,rejected,log);
		if (fd>=0) close(fd);
		failed|=!rejected;
		memset(log,0,sizeof(log));
		opts.prog_flags|=BPF_F_TRUSTED_KERNEL;
		opts.trusted_stack_sizes=&frame; opts.trusted_stack_size_cnt=1;
		fd=bpf_prog_load(BPF_PROG_TYPE_RAW_TRACEPOINT,"inlineasm","GPL",code,size/8,&opts);
		printf("load name=%s fd=%d frame=%u log=%s\n",name,fd,frame,log);
		if (fd<0) {failed=1; goto next;}
		if (bpf_prog_get_info_by_fd(fd,&info,&length) || info.tier!=BPF_PROG_TIER_TRUSTED || !info.jited_prog_len)
			{failed=1; close(fd); goto next;}
		for (unsigned int enabled=0;enabled<2;enabled++) {
			const unsigned long inputs[]={0,1,19,1024};
			for (unsigned int i=0;i<sizeof(inputs)/sizeof(inputs[0]);i++) {
				struct inlineasm_request request={.fd=fd,.enabled=enabled,.input=inputs[i]};
				strcpy(request.name,name);
				int status=ioctl(device,0,&request);
				int match=!status && request.native==request.actual && request.memory_match && request.registers_match && request.irq_match;
				printf("compare name=%s input=%llu enabled=%u native=%llu actual=%llu memory=%llu registers=%llu irq=%llu match=%d\n",name,
					(unsigned long long)request.input,enabled,(unsigned long long)request.native,(unsigned long long)request.actual,
					(unsigned long long)request.memory_match,(unsigned long long)request.registers_match,(unsigned long long)request.irq_match,match);
				failed|=!match;
			}
		}
		close(fd);
next:
		free(code); btf__free(btf);
	}
	close(device); fclose(manifest); free(records);
	return failed;
}
