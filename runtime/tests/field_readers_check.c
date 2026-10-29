// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stddef.h>
#include "../../formal/Instances/Examples/field_readers.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <stdatomic.h>

static void need(int condition,const char *message)
{if(!condition){perror(message);exit(1);}}
struct updater {int program;atomic_int stop;atomic_ulong writes;pthread_barrier_t start;};
static void *private_updates(void *argument)
{
 struct updater *u=argument;unsigned char packet[64]={0};
 pthread_barrier_wait(&u->start);
 while(!atomic_load_explicit(&u->stop,memory_order_relaxed)){
  struct bpf_test_run_opts options={.sz=sizeof(options),.data_in=packet,.data_size_in=sizeof(packet),.repeat=1};
  need(!bpf_prog_test_run_opts(u->program,&options),"private BPF store");
  need(options.retval==11,"writer retained key");
  atomic_fetch_add_explicit(&u->writes,1,memory_order_relaxed);
 }
 return NULL;
}
int main(void)
{
 setvbuf(stdout,NULL,_IOLBF,0);
 struct bpf_object *object=bpf_object__open_file("/field-readers.o",NULL);
 need(!libbpf_get_error(object),"open object");
 const char *names[]={"load_field_key32","load_field_private32","load_field_key64","write_field_key32","write_field_private32"};
 struct bpf_program *programs[5];static char logs[5][262144];
 for(unsigned i=0;i<5;++i){
  programs[i]=bpf_object__find_program_by_name(object,names[i]);need(programs[i]!=NULL,"program");
  bpf_program__set_flags(programs[i],0);
  bpf_program__set_log_buf(programs[i],logs[i],sizeof(logs[i]));bpf_program__set_log_level(programs[i],2);
 }
 int loaded=bpf_object__load(object);
 for(unsigned i=0;i<5;++i){
  char path[128];snprintf(path,sizeof(path),"/output/%s-verifier.log",names[i]);
  FILE *f=fopen(path,"w");if(f){fputs(logs[i],f);fclose(f);}
 }
 need(!loaded,"verified load");
 int map=bpf_object__find_map_fd_by_name(object,"records");need(map>=0,"map");
 for(unsigned i=0;i<5;++i){
  struct bpf_prog_info info={};uint32_t size=sizeof(info);
  need(!bpf_prog_get_info_by_fd(bpf_program__fd(programs[i]),&info,&size),"program info");
  printf("program=%s id=%u standard_verified_load=1 jited_bytes=%u verified_insns=%u",names[i],info.id,info.jited_prog_len,info.verified_insns);
  if(size>=offsetof(struct bpf_prog_info,tier)+sizeof(info.tier)){
   printf(" tier=%u\n",info.tier);need(info.tier==BPF_PROG_TIER_VERIFIED,"verified tier");
  }else puts(" tier_extension=absent");
  need(info.jited_prog_len&&info.verified_insns,"verified JIT execution");
 }
 const uint32_t values[]={0,1,255,256,0x12345678,0x80000000,0xffffffff};
 unsigned char packet[64]={0};
 for(unsigned n=0;n<sizeof(values)/sizeof(values[0]);++n){
  struct field_record record={values[n],values[n]^0xa5a5a5a5};uint32_t key=0;
  need(!bpf_map_update_elem(map,&key,&record,BPF_ANY),"record input");
  for(unsigned i=0;i<5;++i){
   struct bpf_test_run_opts options={.sz=sizeof(options),.data_in=packet,.data_size_in=sizeof(packet),.repeat=1};
   need(!bpf_prog_test_run_opts(bpf_program__fd(programs[i]),&options),"test run");
   if(i==3)field_set_key32(&record,record.private_word);
   if(i==4)field_set_private32(&record,record.private_word+1);
   struct field_record actual;need(!bpf_map_lookup_elem(map,&key,&actual),"stored bytes");
   need(actual.key==record.key&&actual.private_word==record.private_word,"native/BPF store bytes");
   unsigned long long expected=i==1?field_private32(&record):(i==2?field_key64(&record):field_key32(&record));
   printf("%s key=%08x private=%08x native=%08llx bpf=%08x\n",names[i],record.key,record.private_word,expected,options.retval);
   need(options.retval==expected,"field result");
  }
 }
 uint32_t key=0;struct field_record retained={11,0};
 need(!bpf_map_update_elem(map,&key,&retained,BPF_ANY),"retained input");
 struct updater updater={.program=bpf_program__fd(programs[4])};atomic_init(&updater.stop,0);atomic_init(&updater.writes,0);
 need(!pthread_barrier_init(&updater.start,NULL,2),"barrier");pthread_t writer;
 need(!pthread_create(&writer,NULL,private_updates,&updater),"writer");
 pthread_barrier_wait(&updater.start);
 unsigned long before=atomic_load_explicit(&updater.writes,memory_order_relaxed);
 for(unsigned n=0;n<1000;++n)for(unsigned i=0;i<3;i+=2){
  struct bpf_test_run_opts options={.sz=sizeof(options),.data_in=packet,.data_size_in=sizeof(packet),.repeat=1};
  need(!bpf_prog_test_run_opts(bpf_program__fd(programs[i]),&options),"interleaved test run");
  need(options.retval==field_key32(&retained),"private-field noninterference");
 }
 unsigned long after=atomic_load_explicit(&updater.writes,memory_order_relaxed);
 atomic_store_explicit(&updater.stop,1,memory_order_relaxed);need(!pthread_join(writer,NULL),"writer join");
 need(after>before,"interleaved private writes");pthread_barrier_destroy(&updater.start);
 struct field_record final_record;need(!bpf_map_lookup_elem(map,&key,&final_record),"final bytes");
 unsigned long total=atomic_load_explicit(&updater.writes,memory_order_relaxed);
 need(final_record.key==11&&final_record.private_word==(uint32_t)total,"exact private BPF stores");
 printf("private-field BPF stores interleaved with retained-field reads: writes=%lu all_keys=11\n",after-before);
 bpf_object__close(object);
 puts("field-readers: actual verified JIT loads/stores match original native functions; private stores frame the retained key");return 0;
}
