/* SPDX-License-Identifier: GPL-2.0-only */
/* Real calls through the tracing trampoline, including a sleeping old body. */
struct trampoline_program {
 struct bpf_object *object;
 struct bpf_program *program;
 struct bpf_link *link;
 unsigned id;
};
struct trampoline_sample { unsigned long value,low,high,native,body_bytes,pair_bytes;int parsed; };
static FILE *trampoline_results;
static void trampoline_assert(const char *name,unsigned long actual,unsigned long expected)
{
 fprintf(trampoline_results,"%s,%lu,%lu,%d%c",name,actual,expected,actual==expected,10);
 fflush(trampoline_results);
 if(actual!=expected){fprintf(stderr,"%s: got %lu expected %lu errno %d%c",name,actual,expected,errno,10);exit(1);}
}
static struct trampoline_sample trampoline_read(void)
{
 struct trampoline_sample sample={};
 FILE *file=fopen("/proc/scalar_context_trampoline","r");
 if(file){sample.parsed=fscanf(file,"%lu %lu %lu %lu %lx %lx",&sample.value,&sample.low,&sample.high,&sample.native,&sample.body_bytes,&sample.pair_bytes);fclose(file);}
 return sample;
}
static void trampoline_sample_check(struct trampoline_sample sample,unsigned long value,unsigned long native)
{
 trampoline_assert("sample_fields",sample.parsed,6);
 trampoline_assert("body_value",sample.value,value);
 trampoline_assert("pair_low",sample.low,14);
 trampoline_assert("pair_high",sample.high,11+0x123456789abcdefUL);
 trampoline_assert("native_body_calls",sample.native,native);
}
static struct trampoline_program trampoline_load(const char *name,int replacement)
{
 struct trampoline_program result={};
 result.object=bpf_object__open_file("/trampoline.o",NULL);
 trampoline_assert("object_open",libbpf_get_error(result.object),0);
 struct bpf_program *program;
 bpf_object__for_each_program(program,result.object) {
  int selected=!strcmp(bpf_program__name(program),name);
  trampoline_assert("autoload",bpf_program__set_autoload(program,selected),0);
  if(selected)result.program=program;
 }
 trampoline_assert("program_found",result.program!=NULL,1);
 if(replacement){
  trampoline_assert("replace_type",bpf_program__set_expected_attach_type(result.program,BPF_TRACE_REPLACE),0);
  trampoline_assert("replace_component",bpf_program__set_flags(result.program,BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE),0);
 }
 char *log=calloc(1,1<<20);trampoline_assert("log_allocation",log!=NULL,1);
 bpf_program__set_log_buf(result.program,log,1<<20);bpf_program__set_log_level(result.program,2);
 int error=bpf_object__load(result.object);
 char path[160];snprintf(path,sizeof(path),"/output/%s.verifier",name);
 FILE *file=fopen(path,"w");if(file){fputs(log,file);fclose(file);}
 if(error)fprintf(stderr,"%s verifier:%c%s",name,10,log);
 free(log);
 bpf_program__set_log_buf(result.program,NULL,0);
 trampoline_assert("program_load",error,0);
 struct bpf_prog_info info={};unsigned size=sizeof(info);
 trampoline_assert("loaded_info",bpf_prog_get_info_by_fd(bpf_program__fd(result.program),&info,&size),0);
 result.id=info.id;return result;
}
static void trampoline_attach(struct trampoline_program *program)
{
 program->link=bpf_program__attach(program->program);
 trampoline_assert("program_attach",program->link && !libbpf_get_error(program->link),1);
}
static void trampoline_detach(struct trampoline_program *program)
{ bpf_link__destroy(program->link);program->link=NULL; }
static unsigned long trampoline_data(struct trampoline_program *program,int word)
{
 unsigned key=0;unsigned long values[4]={};
 struct bpf_map *map=bpf_object__find_map_by_name(program->object,".bss");
 trampoline_assert("data_map",map!=NULL,1);
 trampoline_assert("data_lookup",bpf_map_lookup_elem(bpf_map__fd(map),&key,values),0);
 return values[word];
}
static void trampoline_hold(int held)
{
 int fd=open("/sys/module/scalar_context_fixture/parameters/hold",O_WRONLY);
 trampoline_assert("hold_open",fd>=0,1);
 trampoline_assert("hold_write",write(fd,held?"1":"0",1),1);close(fd);
}
static int trampoline_ready(void)
{
 int ready=-1;FILE *file=fopen("/sys/module/scalar_context_fixture/parameters/ready","r");
 if(file){if(fscanf(file,"%d",&ready)!=1)ready=-1;fclose(file);}return ready;
}
static int trampoline_alive(unsigned id)
{ int fd=bpf_prog_get_fd_by_id(id);if(fd<0)return 0;close(fd);return 1; }
static void *trampoline_worker(void *opaque)
{ *(struct trampoline_sample *)opaque=trampoline_read();return NULL; }
static int trampoline_check(void)
{
 trampoline_results=fopen("/output/trampoline.csv","w");if(!trampoline_results)return 2;
 fputs("check,actual,expected,passed",trampoline_results);fputc(10,trampoline_results);
 struct trampoline_sample original=trampoline_read();
 trampoline_sample_check(original,8,1);
 struct trampoline_program old=trampoline_load("replace_old",1),next=trampoline_load("replace_new",1);
 struct trampoline_program entry=trampoline_load("observer_entry",0),exit_hook=trampoline_load("observer_exit",0);
 struct trampoline_program pair=trampoline_load("observer_pair",0);
 trampoline_attach(&old);trampoline_sample_check(trampoline_read(),108,1);
 trampoline_attach(&entry);trampoline_sample_check(trampoline_read(),108,1);
 trampoline_assert("entry_observed",trampoline_data(&entry,0),1);
 trampoline_attach(&exit_hook);trampoline_sample_check(trampoline_read(),108,1);
 trampoline_assert("exit_observed",trampoline_data(&exit_hook,1),1);
 trampoline_assert("exit_body_result",trampoline_data(&exit_hook,2),108);
 trampoline_attach(&pair);trampoline_sample_check(trampoline_read(),108,1);
 trampoline_assert("exit_second_word",trampoline_data(&pair,3),11+0x123456789abcdefUL);
 trampoline_attach(&next);trampoline_sample_check(trampoline_read(),1008,1);
 trampoline_assert("exit_new_result",trampoline_data(&exit_hook,2),1008);
 trampoline_detach(&next);trampoline_sample_check(trampoline_read(),108,1);
 bpf_object__close(next.object);
 struct bpf_prog_info info={};unsigned size=sizeof(info);
 trampoline_assert("old_info",bpf_prog_get_info_by_fd(bpf_program__fd(old.program),&info,&size),0);
 trampoline_hold(1);pthread_t worker;struct trampoline_sample sleeping={};
 trampoline_assert("worker_start",pthread_create(&worker,NULL,trampoline_worker,&sleeping),0);
 for(int i=0;i<500&&trampoline_ready()!=1;++i)usleep(10000);
 trampoline_assert("sleeping_body_entered",trampoline_ready(),1);
 trampoline_detach(&old);bpf_object__close(old.object);
 usleep(300000);
 trampoline_assert("sleeping_body_leased",trampoline_alive(info.id),1);
 trampoline_sample_check(trampoline_read(),8,2);
 trampoline_hold(0);trampoline_assert("worker_join",pthread_join(worker,NULL),0);
 trampoline_sample_check(sleeping,108,2);
 for(int i=0;i<3000&&trampoline_alive(info.id);++i)usleep(10000);
 trampoline_assert("body_reclaimed_after_return",trampoline_alive(info.id),0);
 trampoline_detach(&entry);trampoline_detach(&exit_hook);trampoline_detach(&pair);
 bpf_object__close(entry.object);bpf_object__close(exit_hook.object);bpf_object__close(pair.object);
 struct trampoline_sample restored=trampoline_read();
 trampoline_sample_check(restored,8,3);
 trampoline_assert("original_body_bytes_restored",restored.body_bytes,original.body_bytes);
 trampoline_assert("original_pair_bytes_restored",restored.pair_bytes,original.pair_bytes);
 /* Closing a link schedules image/program release. Observe every final
  * reference draining before asking Linux to unload their kfunc owner. */
 unsigned ids[]={old.id,next.id,entry.id,exit_hook.id,pair.id};
 for(unsigned i=0;i<sizeof(ids)/sizeof(ids[0]);++i){
  for(int n=0;n<3000&&trampoline_alive(ids[i]);++n)usleep(10000);
  trampoline_assert("all_closed_programs_reclaimed",trampoline_alive(ids[i]),0);
 }
 fclose(trampoline_results);return 0;
}
