// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct concurrent_context;struct files_state;
static int signals_before(struct concurrent_context*),signals_live(struct concurrent_context*),signals_drained(struct concurrent_context*);
static int signals_new_mm(unsigned,unsigned,struct files_state*),signals_child_live(unsigned,unsigned);
#define RT_RANGE_SEPARATED signals_before
#define RT_RANGE_NEW_MM signals_new_mm
#define RT_RANGE_LIVE signals_live
#define RT_RANGE_DRAINED signals_drained
#define RT_CONCURRENT_CHILD_LIVE signals_child_live
#define RT_RANGE_MAIN retained_range_main
#include "../close-range-exec-views-20261021/reader.c"
#undef RT_RANGE_MAIN
static unsigned char signal_stack[65536] __attribute__((aligned(4096)));
static volatile sig_atomic_t signal_calls,signal_errors,signal_depth,signal_max_depth;
static uint64_t signal_word;
static pid_t signal_pid;
#ifndef RT_SIGNAL_MASK_PREPARE
#define RT_SIGNAL_MASK_PREPARE(mask) 0
#endif
#ifndef RT_SIGNAL_BEFORE_AFTER
#define RT_SIGNAL_BEFORE_AFTER(context) 0
#endif
#ifndef RT_SIGNAL_NEW_MM_BEFORE
#define RT_SIGNAL_NEW_MM_BEFORE(sequence,slot) 0
#endif
#ifndef RT_SIGNAL_NEW_MM_AFTER
#define RT_SIGNAL_NEW_MM_AFTER(sequence,slot) 0
#endif
#ifndef RT_SIGNAL_LIVE_AFTER
#define RT_SIGNAL_LIVE_AFTER(context) 0
#endif
#ifndef RT_SIGNAL_CHILD_AFTER
#define RT_SIGNAL_CHILD_AFTER(sequence,slot) 0
#endif
#ifndef RT_SIGNAL_DRAINED_AFTER
#define RT_SIGNAL_DRAINED_AFTER(context) 0
#endif
static uint64_t signals_sentinel(void){uint64_t word;memcpy(&word,signal_stack,sizeof(word));return word;}
#define SIGNAL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"nested signals seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static void nested_signal(int number)
{
 char local;uintptr_t address=(uintptr_t)&local,first=(uintptr_t)signal_stack;unsigned serial=++signal_calls;signal_depth++;if(signal_depth>signal_max_depth)signal_max_depth=signal_depth;
 if(address<first||address>=first+sizeof(signal_stack)||syscall(SYS_getpid)!=signal_pid||syscall(SYS_gettid)!=signal_pid)signal_errors++;
 long raw=syscall(SYS_mmap,0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);volatile uint64_t*p=(volatile uint64_t*)raw;
 if(p==MAP_FAILED)signal_errors++;else {p[0]=signal_word+serial;p[511]=signal_word+serial+100;}
 if(number==SIGUSR1&&syscall(SYS_tgkill,signal_pid,signal_pid,SIGUSR2))signal_errors++;
 if(p!=MAP_FAILED){if(p[0]!=signal_word+serial||p[511]!=signal_word+serial+100)signal_errors++;if(syscall(SYS_munmap,(void*)p,4096))signal_errors++;}
 signal_depth--;
}
static int signals_install(void)
{
 stack_t stack={.ss_sp=signal_stack,.ss_size=sizeof(signal_stack)};struct sigaction action={.sa_handler=nested_signal,.sa_flags=SA_ONSTACK|SA_RESTART};sigemptyset(&action.sa_mask);sigset_t empty;sigemptyset(&empty);
 if(RT_SIGNAL_MASK_PREPARE(&empty))return 1;
 return sigprocmask(SIG_SETMASK,&empty,0)||sigaltstack(&stack,0)||sigaction(SIGUSR1,&action,0)||sigaction(SIGUSR2,&action,0);
}
static int signals_send(unsigned pairs)
{for(unsigned i=0;i<pairs;i++)if(syscall(SYS_tgkill,signal_pid,signal_pid,SIGUSR1))return 1;return 0;}
static int signals_log(const char*phase,unsigned sequence,unsigned slot,unsigned checks,unsigned errors)
{char row[256];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%u,%u,%u,%d,%d,%d\n",phase,sequence,slot,getpid(),getpgrp(),getuid(),checks,errors,signal_calls,signal_max_depth,signal_errors);return lazy_log("/output/nested-signals.csv",row,n,sizeof(row))||errors?1:0;}
static int signals_before(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;stack_t prior;SIGNAL_CHECK("shared-mm clone starts without alternate stack",sigaltstack(0,&prior)==0&&(prior.ss_flags&SS_DISABLE));signal_pid=getpid();signal_word=wanted(sequence,slot)+470000;memcpy(signal_stack,&signal_word,sizeof(signal_word));SIGNAL_CHECK("install child alternate stack and handlers",signals_install()==0);SIGNAL_CHECK("deliver three nested signal pairs",signals_send(3)==0);
 SIGNAL_CHECK("nested handlers complete on alternate stack",signal_calls==6&&signal_max_depth==2&&signal_depth==0&&signal_errors==0);SIGNAL_CHECK("unused lower stack sentinel survives handlers",signals_sentinel()==signal_word);c->private[3]=signal_word;SIGNAL_CHECK("signal phase publishes through shared memory",c->private[3]==signal_word);SIGNAL_CHECK("alternate stack remains installed before exec",sigaltstack(0,&prior)==0&&prior.ss_sp==signal_stack&&prior.ss_size==sizeof(signal_stack)&&prior.ss_flags==0);
 int logged=signals_log("before",sequence,slot,checks,errors);return logged?1:RT_SIGNAL_BEFORE_AFTER(c);
}
static int signals_new_mm(unsigned sequence,unsigned slot,struct files_state*f)
{
 (void)f;unsigned checks=0,errors=0;stack_t prior;struct sigaction first,second;SIGNAL_CHECK("exec disables old alternate stack",sigaltstack(0,&prior)==0&&(prior.ss_flags&SS_DISABLE));SIGNAL_CHECK("exec resets both caught signal dispositions",sigaction(SIGUSR1,0,&first)==0&&sigaction(SIGUSR2,0,&second)==0&&first.sa_handler==SIG_DFL&&second.sa_handler==SIG_DFL);SIGNAL_CHECK("new image has fresh signal state",signal_calls==0&&signal_depth==0&&signal_max_depth==0&&signal_errors==0&&signals_sentinel()==0);
 if(RT_SIGNAL_NEW_MM_BEFORE(sequence,slot))return 1;
 signal_pid=getpid();signal_word=wanted(sequence,slot)+471000;memcpy(signal_stack,&signal_word,sizeof(signal_word));SIGNAL_CHECK("install new image alternate stack",signals_install()==0);SIGNAL_CHECK("deliver two new-image nested pairs",signals_send(2)==0);SIGNAL_CHECK("new image handlers preserve state",signal_calls==4&&signal_max_depth==2&&signal_depth==0&&signal_errors==0&&signals_sentinel()==signal_word);
 int logged=signals_log("new-mm",sequence,slot,checks,errors);return logged?1:RT_SIGNAL_NEW_MM_AFTER(sequence,slot);
}
static int signals_live(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;stack_t stack;SIGNAL_CHECK("parent has no child alternate-stack registration",sigaltstack(0,&stack)==0&&(stack.ss_flags&SS_DISABLE));SIGNAL_CHECK("child exec leaves parent signal data intact",signal_calls==6&&signal_max_depth==2&&signal_errors==0&&signal_word==wanted(sequence,slot)+470000&&signals_sentinel()==signal_word);SIGNAL_CHECK("parent retains shared signal marker",c->private[3]==signal_word);SIGNAL_CHECK("parent removes access to old child stack pages",mprotect(signal_stack,sizeof(signal_stack),PROT_NONE)==0);int logged=signals_log("live",sequence,slot,checks,errors);return logged?1:RT_SIGNAL_LIVE_AFTER(c);
}
static int signals_child_live(unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;SIGNAL_CHECK("new image retains its independent stack sentinel",signals_sentinel()==wanted(sequence,slot)+471000);SIGNAL_CHECK("deliver nested pair while old mm stack is inaccessible",signals_send(1)==0);SIGNAL_CHECK("new image nested handlers survive parent protection change",signal_calls==6&&signal_max_depth==2&&signal_depth==0&&signal_errors==0&&signals_sentinel()==signal_word);stack_t stack;SIGNAL_CHECK("new image stack registration remains active",sigaltstack(0,&stack)==0&&stack.ss_sp==signal_stack&&stack.ss_size==sizeof(signal_stack)&&stack.ss_flags==0);int logged=signals_log("child-live",sequence,slot,checks,errors);return logged?1:RT_SIGNAL_CHILD_AFTER(sequence,slot);
}
static int signals_drained(struct concurrent_context*c)
{
 unsigned sequence=c->sequence,slot=c->slot,checks=0,errors=0;SIGNAL_CHECK("restore parent old-stack pages after child exit",mprotect(signal_stack,sizeof(signal_stack),PROT_READ|PROT_WRITE)==0);SIGNAL_CHECK("new image handlers never changed old stack data",signals_sentinel()==wanted(sequence,slot)+470000&&signal_calls==6&&signal_errors==0);stack_t stack;SIGNAL_CHECK("parent stack registration stays disabled",sigaltstack(0,&stack)==0&&(stack.ss_flags&SS_DISABLE));int logged=signals_log("drained",sequence,slot,checks,errors);return logged?1:RT_SIGNAL_DRAINED_AFTER(c);
}
#undef SIGNAL_CHECK
static int signals_init(void)
{return lazy_init_file("/output/nested-signals.csv",0,"phase,sequence,slot,pid,pgrp,uid,checks,errors,handler_calls,max_depth,handler_errors\n",0620);}
#ifndef RT_SIGNAL_MAIN
#define RT_SIGNAL_MAIN __wrap_main
#endif
int RT_SIGNAL_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_range_main(argc,argv)||signals_init();return retained_range_main(argc,argv);}
