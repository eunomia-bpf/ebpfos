// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/context_admission.h"
#include "../../../runtime/link/component_version.h"
#include "../../../runtime/tests/context_contract_fixture.h"
#include "derived_contexts.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

enum { OWNER, BORROW, LOCK, MUTEX, RCU, FLAGS, RESOURCE_END };
static const struct rt_context_resource resources[]={
 {"owner","owner_file",RT_CTX_REF},{"borrow","owner_file",RT_CTX_REF},
 {"guard","guard",RT_CTX_SPIN_IRQ},{"control_mutex","control_mutex",RT_CTX_MUTEX},
 {"read_scope","rcu",RT_CTX_RCU},{"flags","owner_flags",RT_CTX_IRQ_SAVE}};
struct fixture_contract {
 unsigned char held[3][6][RESOURCE_END];
 struct rt_context_state states[3][6];
 size_t saved[3];
 struct rt_context_step owner_ops[3][11],version_ops[3][3];
 struct rt_context_block blocks[3][2];
 struct rt_context_function functions[16];
 struct rt_context_entry entries[3];
 struct rt_context_program program;
};
static struct fixture_contract contracts[4];
static const char *roots[]={"owner/task","owner/softirq","owner/hardirq"};
static const char *methods[]={"f8_task","f8_softirq","f8_hardirq"};
static void check(const char *,long,long);
static enum rt_context_kind source_context(const char *name,enum rt_context_kind fixture_kind)
{
 unsigned mask=0;
 for(size_t i=0;i<sizeof(rt_derived_entry_contexts)/sizeof(rt_derived_entry_contexts[0]);i++)
  if(!strcmp(rt_derived_entry_contexts[i].name,name))mask|=rt_derived_entry_contexts[i].contexts;
 check("derived_entry_context_found",mask!=0,1);
 /* The fixture records its controlled context. Native probes below check
  * that scope in the actual guest; the source mask may be conservative. */
 check("derived_entry_context_contains_fixture",!!(mask&(1U<<fixture_kind)),1);
 return fixture_kind;
}
static void prepare_contract(struct fixture_contract *c,unsigned int mode)
{
 memset(c,0,sizeof(*c));
 for(unsigned int ctx=0;ctx<3;ctx++) {
  size_t owner=ctx*5,version=owner+1,probe=owner+2,drop=owner+3,enter=owner+4;
  static const char *callbacks[]={"control","soft_fn","hard_fn"};
  static const enum rt_context_kind fixture_kinds[]={RT_CTX_TASK,RT_CTX_SOFTIRQ,RT_CTX_HARDIRQ};
  enum rt_context_kind entry_context=source_context(callbacks[ctx],fixture_kinds[ctx]);
  c->saved[ctx]=FLAGS;
  c->held[ctx][0][OWNER]=1;c->held[ctx][0][MUTEX]=ctx==0;
  for(unsigned int s=1;s<6;s++) {
   memcpy(c->held[ctx][s],c->held[ctx][s-1],RESOURCE_END);
   if(s==1)c->held[ctx][s][BORROW]=1;
   if(s==2)c->held[ctx][s][FLAGS]=ctx==2?2:1;
   if(s==3)c->held[ctx][s][LOCK]=1;
   if(s==4)c->held[ctx][s][RCU]=1;
   if(s==5)c->held[ctx][s][(mode==2 || mode==3)?RCU:BORROW]=0;
  }
  for(unsigned int s=0;s<6;s++)c->states[ctx][s]=(struct rt_context_state){
   .kind=entry_context,
   .sleepable=ctx==0,.irq_disabled=s>=2 || ctx==2,.held=c->held[ctx][s],
   .irq_stack=&c->saved[ctx],.irq_depth=s>=2};
  size_t count=0;
  if(ctx==0)c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_CALL,.callee=15};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_GET_REF,.resource=BORROW,.other=OWNER};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_SAVE_IRQ,.resource=FLAGS};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_ACQUIRE,.resource=LOCK};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_ACQUIRE,.resource=RCU};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_CALL,.callee=version};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_RELEASE,.resource=RCU};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_RELEASE,.resource=LOCK};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_RESTORE_IRQ,.resource=FLAGS};
  c->owner_ops[ctx][count++]=(struct rt_context_step){.operation=RT_CTX_RELEASE,.resource=BORROW};
  c->blocks[ctx][0]=(struct rt_context_block){.before=c->states[ctx][0],.steps=c->owner_ops[ctx],.step_count=count};
  c->functions[owner]=(struct rt_context_function){.name=roots[ctx],.before=c->states[ctx][0],
   .after=c->states[ctx][0],.blocks=&c->blocks[ctx][0],.block_count=1};
  size_t actions=0;
  if(mode)c->version_ops[ctx][actions++]=(struct rt_context_step){.operation=RT_CTX_CALL,.callee=drop};
  if(mode==3)c->version_ops[ctx][actions++]=(struct rt_context_step){.operation=RT_CTX_CALL,.callee=enter};
  c->version_ops[ctx][actions++]=(struct rt_context_step){.operation=RT_CTX_CALL,.callee=probe};
  c->blocks[ctx][1]=(struct rt_context_block){.before=c->states[ctx][4],.steps=c->version_ops[ctx],.step_count=actions};
  c->functions[version]=(struct rt_context_function){.name=methods[ctx],.before=c->states[ctx][4],
   .after=c->states[ctx][(mode==1 || mode==2)?5:4],.blocks=&c->blocks[ctx][1],.block_count=1};
  c->functions[probe]=(struct rt_context_function){.name="f8_native_probe",.before=c->states[ctx][(mode==1 || mode==2)?5:4],
   .after=c->states[ctx][(mode==1 || mode==2)?5:4],.external=1};
  c->functions[drop]=(struct rt_context_function){.name=(mode==2 || mode==3)?"f8_native_rcu_exit":"f8_native_drop",
   .before=c->states[ctx][4],.after=c->states[ctx][5],.external=1};
  c->functions[enter]=mode==3?(struct rt_context_function){.name="f8_native_rcu_enter",
   .before=c->states[ctx][5],.after=c->states[ctx][4],.external=1}:c->functions[probe];
  c->entries[ctx]=(struct rt_context_entry){.function=owner,.before=c->states[ctx][0],.after=c->states[ctx][0]};
 }
 c->functions[15]=(struct rt_context_function){.name="msleep",.before=c->states[0][0],
  .after=c->states[0][0],.external=1,.may_sleep=1};
 c->program=(struct rt_context_program){resources,RESOURCE_END,c->functions,16,c->entries,3};
}
static FILE *checks;
static void check(const char *name,long actual,long expected)
{
 fprintf(checks,"%s,%ld,%ld,%u\n",name,actual,expected,actual==expected);fflush(checks);
 if(actual!=expected){fprintf(stderr,"%s: %ld != %ld errno=%d %s\n",name,actual,expected,errno,strerror(errno));exit(1);}
}
static int module_fd(void)
{
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)) {
  char name[128];struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};uint32_t bytes=sizeof(info);
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  if(!bpf_btf_get_info_by_fd(fd,&info,&bytes) && !strcmp(name,"f8_fixture"))return fd;
  close(fd);
 }
 return -1;
}
static struct bpf_link_info inspect(int link,uint32_t *programs)
{
 uint32_t targets[3],bytes=sizeof(struct bpf_link_info);
 struct bpf_link_info info={};info.entry.count=3;info.entry.target_btf_ids=(uintptr_t)targets;info.entry.prog_ids=(uintptr_t)programs;
 check("link_info",bpf_link_get_info_by_fd(link,&info,&bytes),0);return info;
}
static void run_paths(int device,int selected)
{
 struct f8_run result;check("run_paths",ioctl(device,F8_RUN,&result),0);
 check("native_leaf_executed",result.native_after>result.native_before,1);
 for(unsigned int ctx=0;ctx<3;ctx++) {
  struct f8_sample *s=&result.samples[ctx];
  check(ctx==0?"real_task":ctx==1?"real_softirq":"real_hardirq",s->value&7,1U<<ctx);
  check(selected?"verified_body_executed":"rollback_original_body",!!(s->value&F8_SELECTED),selected);
  check("native_call_argument_and_result",s->value,F8_NONCE+(selected?F8_SELECTED:0)+(1U<<ctx)+
   F8_IRQ_OFF+F8_LOCKED+F8_RCU+F8_LIVE_REF);
  check("original_resources_at_native_call",s->value&(F8_IRQ_OFF|F8_LOCKED|F8_RCU|F8_LIVE_REF),
   F8_IRQ_OFF|F8_LOCKED|F8_RCU|F8_LIVE_REF);
  check("reference_balance",s->references_after,s->references_before);
  check("original_context_restored",s->irq_before,ctx==2);
  check("irq_balance",s->irq_after,s->irq_before);
 }
}
int main(void)
{
 checks=fopen("/output/checks.csv","w");fputs("check,actual,expected,passed\n",checks);
 int device=open("/dev/f8-context",O_RDWR);check("owner_open",device>=0,1);
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/f8_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_fd();check("module_fd",btf>=0,1);
 uint32_t targets[3];for(unsigned int i=0;i<3;i++){int id=btf__find_by_name_kind(types,methods[i],BTF_KIND_FUNC);
  check("original_entry",id>0,1);targets[i]=id;}
 struct rt_component_version *versions[4]={};int programs[4][3];
 const char *variants[]={"good","badref","badrcu","badcycle"};
 FILE *tiers=fopen("/output/programs.csv","w");fputs("variant,entry,tier,scope_options,native_effects\n",tiers);
 for(unsigned int v=0;v<4;v++) {
  char path[128],logs[128];snprintf(path,sizeof(path),"/%s.o",variants[v]);
  check("open_compiled_version",rt_component_version_open(path,methods,3,methods,3,&versions[v]),0);
  snprintf(logs,sizeof(logs),"/output/%s-logs",variants[v]);
  check("normal_verifier_decision",rt_component_version_load(versions[v],logs,"f8_fixture"),0);
  for(unsigned int i=0;i<3;i++) {
   size_t member=0;
   while(member<rt_component_version_count(versions[v]) &&
         strcmp(rt_component_version_member(versions[v],member),methods[i]))member++;
   check("source_member_found",member<rt_component_version_count(versions[v]),1);
   programs[v][i]=rt_component_version_program(versions[v],member);check("loaded_before_context_admission",programs[v][i]>=0,1);
   struct bpf_prog_info info={};uint32_t bytes=sizeof(info);
   check("program_info",bpf_prog_get_info_by_fd(programs[v][i],&info,&bytes),0);
   check("compiled_program_type",info.type,BPF_PROG_TYPE_TRACING);
   fprintf(tiers,"%s,%s,%u,D,source contracts\n",variants[v],methods[i],info.tier);
   check("normal_verified_body",info.tier,BPF_PROG_TIER_VERIFIED);
  }
  prepare_contract(&contracts[v],v);
 }
 fclose(tiers);run_paths(device,0);
 struct rt_context_error error;
 int link=rt_entry_link_context(btf,targets,programs[0],3,&contracts[0].program,&error);
 if(link<0) {
  if(error.reason)fprintf(stderr,"context certificate: %s %s block=%zu step=%zu\n",error.function,error.reason,error.block,error.step);
  else fprintf(stderr,"context certificate accepted; kernel entry publication errno=%d\n",errno);
 }
 check("context_link_admitted",link>=0,1);run_paths(device,1);
 uint32_t before_programs[3],after_programs[3];struct bpf_link_info before=inspect(link,before_programs);
 for(unsigned int v=1;v<4;v++) {
  check(v==1?"reference_consumption_refused":v==2?"rcu_consumption_refused":"rcu_recreation_refused",
   rt_entry_link_context(btf,targets,programs[v],3,&contracts[v].program,&error),-1);
  check("context_errno",errno,EPROTO);check("resource_failure_reason",!strcmp(error.reason,v==3?"return obligations differ: inherited token released":"release without ownership"),1);
  struct bpf_link_info after=inspect(link,after_programs);
  check("failed_admission_keeps_revision",after.entry.revision,before.entry.revision);
  check("failed_admission_keeps_programs",memcmp(before_programs,after_programs,sizeof(before_programs)),0);
  run_paths(device,1);
 }
 check("detach",bpf_link_detach(link),0);close(link);run_paths(device,0);
 for(unsigned int v=0;v<4;v++)rt_component_version_close(versions[v]);
 close(device);close(btf);btf__free(types);btf__free(base);fclose(checks);return 0;
}
