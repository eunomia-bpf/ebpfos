// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include "../link/entry_bpf.h"
static FILE *checks;
static void check(const char *name,long got,long expected)
{
	fprintf(checks,"%s,%ld,%ld,%u\n",name,expected,got,got==expected);fflush(checks);
	if(got!=expected){fprintf(stderr,"%s: %ld != %ld errno=%d\n",name,got,expected,errno);exit(1);}
}
static int command(const char *name,unsigned int slot,unsigned long amount)
{
	char text[96];int n=snprintf(text,sizeof(text),"%s %u %lu",name,slot,amount);
	int fd=open("/proc/object_fields_control",O_WRONLY);check("control_open",fd>=0,1);
	int result=write(fd,text,n),error=errno;close(fd);return result<0?-error:0;
}
static unsigned long parameter(const char *name)
{
	char path[256];snprintf(path,sizeof(path),"/sys/module/object_fields_fixture/parameters/%s",name);
	FILE *file=fopen(path,"r");unsigned long value=0;
	check("parameter_read",file&&fscanf(file,"%lu",&value)==1,1);fclose(file);return value;
}
#ifndef RT_DF_PLAIN
static void failure(unsigned int enabled)
{
	int fd=open("/sys/module/object_fields_fixture/parameters/fail_ctor",O_WRONLY);check("failure_open",fd>=0,1);
	check("failure_write",write(fd,enabled?"1":"0",1),1);close(fd);
}
#endif
static void snapshot(const char *name)
{
	unsigned char bytes[16*80+1];int fd=open("/proc/object_fields_values",O_RDONLY);check("values_open",fd>=0,1);
	ssize_t n=read(fd,bytes,sizeof(bytes));close(fd);check("values_size",n>=0&&n<=16*80&&n%80==0,1);
	char path[256];snprintf(path,sizeof(path),"/output/%s.bin",name);FILE *file=fopen(path,"wb");check("output_open",file!=NULL,1);
	check("output_write",fwrite(bytes,1,n,file),n);fclose(file);
#ifdef RT_DF_MIXED
#ifdef RT_DF_OFFSETS
	unsigned long shared[4];
#else
	unsigned long shared[2];
#endif
	fd=open("/proc/object_fields_shared",O_RDONLY);check("shared_open",fd>=0,1);
	check("shared_read",read(fd,shared,sizeof(shared)),sizeof(shared));close(fd);
	snprintf(path,sizeof(path),"/output/shared-%s.bin",name);file=fopen(path,"wb");check("shared_output",file!=NULL,1);
	check("shared_write",fwrite(shared,1,sizeof(shared),file),sizeof(shared));fclose(file);
#endif
}
static int module_fd(void)
{
	uint32_t id=0;
	while(!bpf_btf_get_next_id(id,&id)) {
		int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
		char name[128]={};struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};uint32_t size=sizeof(info);
		if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"object_fields_fixture"))return fd;
		close(fd);
	}
	return -1;
}
int main(int argc,char **argv)
{
	int oracle=argc==2&&!strcmp(argv[1],"--oracle"),link=-1,programs[2]={-1,-1},btf=-1;
	struct btf *base=NULL,*types=NULL;
	checks=fopen("/output/checks.csv","w");if(!checks)return 2;
	fprintf(checks,"check,expected,actual,passed\n");
	for(unsigned int i=0;i<16;++i) {
		check("create",command("create",i,10+i),0);
#ifdef RT_DF_MIXED
		check("baseline",command(oracle?"original_method":"run",i,1),0);
#else
		check("baseline",command(oracle?"original":"run",i,1),0);
#endif
	}
	snapshot("initial");
	if(!oracle) {
		base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
		types=btf__parse_split("/sys/kernel/btf/object_fields_fixture",base);check("module_btf",libbpf_get_error(types),0);
		btf=module_fd();check("module_fd",btf>=0,1);
		const char *names[]={"rt_df_step_native","rt_df_step_next"};
		for(unsigned int i=0;i<2;++i) {
			int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("native_function",id>0,1);
			programs[i]=rt_native_program_load(btf,id,names[i]);check("native_load",programs[i]>=0,1);
			struct bpf_prog_info info={};uint32_t size=sizeof(info);check("program_info",bpf_prog_get_info_by_fd(programs[i],&info,&size),0);
			check("native_type",info.type,BPF_PROG_TYPE_NATIVE);check("native_tier",info.tier,BPF_PROG_TIER_NATIVE);
		}
		uint32_t target=btf__find_by_name_kind(types,"rt_df_step",BTF_KIND_FUNC);check("target",target>0,1);
		link=rt_entry_link_create(btf,&target,&programs[0],1);check("entry_link",link>=0,1);
#ifndef RT_DF_PLAIN
		failure(1);check("constructor_refused",command("first",0,0),-ECANCELED);snapshot("refused");
		check("no_constructor_published",parameter("constructed"),0);failure(0);
#else
		snapshot("refused");
#endif
	}
	for(unsigned int i=0;i<16;++i) {
		check("first_use",command("first",i,0),0);check("first_method",command("run",i,3),0);
	}
	snapshot("first");
#ifdef RT_DF_PLAIN
	const unsigned int side_count=0;
#else
	const unsigned int side_count=16;
#endif
	if(!oracle)check("constructed_population",parameter("constructed"),side_count);
	for(unsigned int i=0;i<16;++i)check("native_alias_current",command("original",i,5),0);
	if(!oracle)check("entry_update",rt_entry_link_update(link,&programs[1],&programs[0],1),0);
	for(unsigned int i=0;i<16;++i) {
		check("repeat_first_use",command("first",i,0),0);
		check("next_method",command(oracle?"run_next":"run",i,2),0);
	}
	snapshot("next");
	if(!oracle) {
		check("no_reinitialization",parameter("constructed"),side_count);
		check("entry_detach",bpf_link_detach(link),0);close(link);link=-1;
	}
	for(unsigned int i=0;i<16;++i) {
		check("return_original_pointer",command("return",i,0),0);
#ifdef RT_DF_MIXED
		check("restored_method",command(oracle?"original_method":"run",i,1),0);
#else
		check("restored_method",command(oracle?"original":"run",i,1),0);
#endif
	}
	snapshot("returned");
	for(unsigned int i=0;i<16;++i)check("free_original",command("free",i,0),0);
	snapshot("empty");
	if(!oracle) {
		check("destroyed_population",parameter("destroyed"),side_count);
		for(unsigned int i=0;i<2;++i)close(programs[i]);close(btf);btf__free(types);btf__free(base);
	}
	fclose(checks);return 0;
}
