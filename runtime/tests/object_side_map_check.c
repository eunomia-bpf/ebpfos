// SPDX-License-Identifier: GPL-2.0-only
#include "../link/object_side.h"
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static FILE *checks;
static struct bpf_object *loading;
static struct {char name[256];unsigned size;} compiler_frames[128];
static unsigned frame_count,load_frames[128];
static void need(const char *name,int okay)
{
 fprintf(checks,"%s,%d\n",name,!!okay);fflush(checks);
 if(!okay){fprintf(stderr,"%s failed\n",name);exit(1);}
}
static void ordinary(const char *path)
{
 struct bpf_object *object=bpf_object__open_file(path,NULL);need("ordinary_open",!libbpf_get_error(object));
 need("ordinary_prepare",!rt_side_maps_prepare(object));
 struct bpf_program *program;char *buffers[8]={};unsigned index=0;
 bpf_object__for_each_program(program,object) {
  buffers[index]=calloc(1,262144);need("ordinary_log_memory",!!buffers[index]);
  bpf_program__set_log_buf(program,buffers[index++],262144);bpf_program__set_log_level(program,4);
 }
 int error=bpf_object__load(object);fprintf(stdout,"ordinary_load,%d\n",error);
 index=0;
 bpf_object__for_each_program(program,object) {
  char name[256];snprintf(name,sizeof(name),"/output/ordinary-%s.log",bpf_program__name(program));
  FILE *file=fopen(name,"w");if(file){fputs(buffers[index],file);fclose(file);}free(buffers[index++]);
 }
 bpf_object__close(object);
}
static int prepare(struct bpf_program *program,struct bpf_prog_load_opts *options,long cookie)
{
 if(!(options->prog_flags&BPF_F_TRUSTED_KERNEL))return 0;
 need("frame_count",options->func_info_cnt<=128);
 for(unsigned i=0;i<options->func_info_cnt;++i) {
  const struct bpf_func_info *info=(const void *)((const char *)options->func_info+i*options->func_info_rec_size);
  const struct btf_type *type=btf__type_by_id(bpf_object__btf(loading),info->type_id);
  const char *name=btf__name_by_offset(bpf_object__btf(loading),type->name_off);unsigned j;
  for(j=0;j<frame_count;++j)if(!strcmp(name,compiler_frames[j].name))break;
  need("compiler_frame",j<frame_count);load_frames[i]=compiler_frames[j].size;
 }
 options->trusted_stack_sizes=load_frames;options->trusted_stack_size_cnt=options->func_info_cnt;
 return 0;
}
static struct bpf_object *load(const char *path,const char *frames,struct bpf_object *previous,int originals_fd)
{
 FILE *input=fopen(frames,"r");need("frames_file",!!input);frame_count=0;
 while(frame_count<128&&fscanf(input,"%255s%u",compiler_frames[frame_count].name,&compiler_frames[frame_count].size)==2)++frame_count;
 fclose(input);
 struct bpf_object *object=bpf_object__open_file(path,NULL);
 loading=object;
 need("open",!libbpf_get_error(object));
 if(previous)need("share_side",!rt_side_object_maps_reuse(object,previous));
 if(originals_fd>=0)need("share_original",!bpf_map__reuse_fd(bpf_object__find_map_by_name(object,"originals"),originals_fd));
 need("prepare",!rt_side_maps_prepare(object));
 struct bpf_program *program;
 bpf_object__for_each_program(program,object)
  bpf_program__set_flags(program,bpf_program__flags(program)|BPF_F_TRUSTED_KERNEL);
 int error=bpf_object__load(object);fprintf(stdout,"load,%s,%d\n",path,error);
 need("load",!error);
 bpf_object__for_each_program(program,object) {
  struct bpf_prog_info info={};unsigned bytes=sizeof(info);
  need("program_info",!bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&bytes));
  fprintf(stdout,"tier,%s,%u\n",bpf_program__name(program),info.tier);
 }
 return object;
}
static unsigned run(struct bpf_object *object,const char *name)
{
 unsigned char packet[64]={};
 struct bpf_program *program=bpf_object__find_program_by_name(object,name);need("program",!!program);
 LIBBPF_OPTS(bpf_test_run_opts,options,.data_in=packet,.data_size_in=sizeof(packet),.repeat=1);
 int error=bpf_prog_test_run_opts(bpf_program__fd(program),&options);
 fprintf(stdout,"run,%s,%d,%u\n",name,error,options.retval);need("run",!error);
 return options.retval;
}
static unsigned map_id(struct bpf_object *object)
{
 struct bpf_map *map=bpf_object__find_map_by_name(object,"__side_objects_state");need("side_map",!!map);
 struct bpf_map_info info={};unsigned bytes=sizeof(info);
 need("map_info",!bpf_map_get_info_by_fd(bpf_map__fd(map),&info,&bytes));
 struct btf *types=btf__load_from_kernel_by_id(info.btf_id);need("map_btf",!libbpf_get_error(types));
 need("long_map_name",rt_side_map_matches("__side_objects_state",types,info.btf_value_type_id));
 btf__free(types);return info.id;
}
struct original {unsigned long padding,value;};
static void side_state(struct bpf_object *object,const char *phase)
{
 struct bpf_map *map=bpf_object__find_map_by_name(object,"__side_objects_state");
 unsigned long key,next;unsigned count=0;
 int error=bpf_map_get_next_key(bpf_map__fd(map),NULL,&key);
 while(!error) {
  struct {unsigned long original,added;} data={};
  need("read_side",!bpf_map_lookup_elem(bpf_map__fd(map),&key,&data));
  fprintf(stdout,"side,%s,%u,%lu\n",phase,count++,data.added);
  error=bpf_map_get_next_key(bpf_map__fd(map),&key,&next);key=next;
 }
 fprintf(stdout,"side_count,%s,%u\n",phase,count);
}
static void value(int fd,unsigned key,unsigned long padding,unsigned long amount)
{
 struct original data={};need("read_original",!bpf_map_lookup_elem(fd,&key,&data));
 need("original_fields",data.padding==padding&&data.value==amount);
}
int main(int argc,char **argv)
{
 if(argc!=5)return 2;
 checks=fopen("/output/checks.csv","w");if(!checks)return 2;fputs("check,passed\n",checks);
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 need("handler",libbpf_register_prog_handler("socket",BPF_PROG_TYPE_SOCKET_FILTER,0,&handler)>=0);
 ordinary(argv[1]);
 struct bpf_object *first=load(argv[1],argv[3],NULL,-1);
 int originals=bpf_map__fd(bpf_object__find_map_by_name(first,"originals"));
 struct original a={99,7},b={199,17};unsigned zero=0,one=1;
 need("write_first_original",!bpf_map_update_elem(originals,&zero,&a,BPF_ANY));
 need("write_other_original",!bpf_map_update_elem(originals,&one,&b,BPF_ANY));
 unsigned identity=map_id(first);need("first_use_defaults",run(first,"probe")==20);value(originals,zero,99,9);
 struct bpf_object *next=load(argv[2],argv[4],first,originals);
 need("map_shared",map_id(next)==identity);need("next_version_state",run(next,"probe")==32);
 originals=bpf_map__fd(bpf_object__find_map_by_name(next,"originals"));
 bpf_object__close(first);need("closed_old_owner",run(next,"probe")==44);value(originals,zero,99,15);
 side_state(next,"before_forget");
 need("forget",run(next,"forget")==0);value(originals,zero,99,15);
 side_state(next,"after_forget");
 need("new_original_lifetime",!bpf_map_update_elem(originals,&zero,&a,BPF_ANY));
 value(originals,zero,99,7);
 need("recreated_defaults",run(next,"probe")==24);need("distinct_object",run(next,"probe_second")==34);
 int held=dup(originals);need("hold_original",held>=0);bpf_object__close(next);
 struct bpf_object *reopened=load(argv[2],argv[4],NULL,held);close(held);
 need("pinned_map_shared",map_id(reopened)==identity);need("pinned_state",run(reopened,"probe")==36);
 originals=bpf_map__fd(bpf_object__find_map_by_name(reopened,"originals"));
 value(originals,zero,99,13);value(originals,one,199,20);
 bpf_object__close(reopened);fclose(checks);return 0;
}
