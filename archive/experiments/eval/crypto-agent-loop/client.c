// SPDX-License-Identifier: GPL-2.0-only
// Real authenticated encryption with protected persistent key/nonce state.
#define _GNU_SOURCE
#include <sodium.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
enum {WARM=512,UPDATES=4096,MAX_MESSAGE=16384};
struct state {unsigned char key[crypto_secretbox_KEYBYTES],nonce[crypto_secretbox_NONCEBYTES];uint64_t counter;};
_Static_assert(sizeof(struct state)==64,"protected state extent");
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))exit(90);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static int maps(uintptr_t area,size_t size){
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];unsigned long lo,hi;int n=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&lo,&hi)==2&&(!area||(lo<area+size&&hi>area)))++n;
 int bad=ferror(f);if(fclose(f)||bad)return -1;return n;
}
static long locked(void){FILE *f=fopen("/proc/self/status","r");if(!f)return -1;char line[256];long n=-1;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"VmLck: %ld kB",&n)==1)break;
 if(fclose(f))return -1;return n;}
static int operation(struct state *s,unsigned char *cipher,unsigned char *opened,const unsigned char *plain,unsigned size){
 if(sodium_mprotect_readwrite(s))return -1;
 sodium_increment(s->nonce,sizeof(s->nonce));++s->counter;
 int bad=crypto_secretbox_easy(cipher,plain,size,s->nonce,s->key)||
  crypto_secretbox_open_easy(opened,cipher,size+crypto_secretbox_MACBYTES,s->nonce,s->key)||memcmp(plain,opened,size);
 return sodium_mprotect_noaccess(s)||bad?-1:0;
}
static void advance(struct state *want,unsigned count){want->counter+=count;for(unsigned i=0;i<8;++i)want->nonce[i]=(unsigned char)(want->counter>>(i*8));}
static int cow(struct state *s,const struct state *want){
 if(sodium_mprotect_readwrite(s)||memcmp(s,want,sizeof(*s)))return -1;
 pid_t child=fork();if(child<0)return -1;
 if(!child){if(prctl(PR_SET_NAME,"ev-crypto-copy",0,0,0)||memcmp(s,want,sizeof(*s)))_exit(1);
  volatile struct state *v=s;v->counter=want->counter+1;if(v->counter!=want->counter+1||sodium_mprotect_noaccess(s))_exit(2);_exit(0);}
 int status=0;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status)||memcmp(s,want,sizeof(*s)))return -1;
 return sodium_mprotect_noaccess(s);
}
static int access_probe(struct state *s,unsigned c,unsigned probe,FILE *out){
 pid_t child=fork();if(child<0)return -1;
 if(!child){if(prctl(PR_SET_NAME,"ev-crypto-test",0,0,0))_exit(1);volatile unsigned char *p=(void*)s;
  if(probe==1)p[0]^=1;else{volatile unsigned char value=p[probe==2?sizeof(*s):0];(void)value;}_exit(2);}
 int status=0;if(waitpid(child,&status,0)!=child)return -1;int signal=WIFSIGNALED(status)?WTERMSIG(status):0,passed=signal==SIGSEGV||signal==SIGBUS;
 fprintf(out,"%u,%u,%d,%d\n",c,probe,signal,passed);return passed?0:-1;
}
int main(int argc,char **argv){
 if(argc!=3)return 2;unsigned selected_mode=strcmp(argv[2],"unlocked")==0?1:0;if(!selected_mode&&strcmp(argv[2],"locked"))return 2;struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core)||sodium_init()<0)return 3;
 char path[512],name[16];
 if(snprintf(path,sizeof(path),"%s-crypto.csv",argv[1])>=(int)sizeof(path))return 4;FILE *out=fopen(path,"w");
 if(snprintf(path,sizeof(path),"%s-access.csv",argv[1])>=(int)sizeof(path))return 4;FILE *access=fopen(path,"w");
 if(snprintf(path,sizeof(path),"%s-cleanup.csv",argv[1])>=(int)sizeof(path))return 4;FILE *cleanup=fopen(path,"w");
 if(!out||!access||!cleanup)return 5;
 fputs("case,probe,signal,passed\n",access);
 fputs("mode,pid,allocations_freed,remaining_user_page_vmas,final_locked_kb,base_vmas,final_vmas,counter,data_ok,unlock_zeroed\n",cleanup);
 fputs("case,mode,message_bytes,pid,warm_updates,updates,begin_ns,end_ns,duration_ns,ns_per_pair,base_vmas,warm_vmas,timed_vmas,locked_kb,counter,cow_checks,authentication_refusals,data_ok,state_address\n",out);
 unsigned char *plain=malloc(MAX_MESSAGE),*opened=malloc(MAX_MESSAGE),*cipher=malloc(MAX_MESSAGE+crypto_secretbox_MACBYTES);
 if(!plain||!opened||!cipher)return 6;for(unsigned i=0;i<MAX_MESSAGE;++i)plain[i]=(unsigned char)(i*13+7);
 const unsigned sizes[]={64,1024,16384};size_t page=(size_t)sysconf(_SC_PAGESIZE);if(page!=4096)return 7;
 for(unsigned mode=selected_mode;mode<=selected_mode;++mode){
  if(prctl(PR_SET_NAME,"ev-crypto-log",0,0,0))return 8;int base=maps(0,0);
  struct state want={0},*s=sodium_malloc(sizeof(*s));if(!s)return 9;
  int unlock_zeroed=-1;
  if(mode){memset(s,0xa5,sizeof(*s));if(sodium_munlock(s,sizeof(*s)))return 10;
   for(unsigned i=0;i<sizeof(*s);++i)if(((unsigned char*)s)[i])return 10;unlock_zeroed=1;}
  for(unsigned i=0;i<sizeof(want.key);++i)want.key[i]=(unsigned char)(i+19);memcpy(s,&want,sizeof(want));
  if(sodium_mprotect_noaccess(s))return 10;
  uintptr_t address=(uintptr_t)s,user_page=address-address%page;
  for(unsigned k=0;k<1;++k){unsigned c=mode*3+k,size=sizes[k];
   if(cow(s,&want))return 11;
   for(unsigned i=0;i<WARM;++i)if(operation(s,cipher,opened,plain,size))return 12;advance(&want,WARM);
   if(sodium_mprotect_readonly(s)||memcmp(s,&want,sizeof(*s))||sodium_mprotect_noaccess(s))return 13;
   int warm=maps(0,0);long lock=locked();if(lock!=(mode?0:4))return 14;
   snprintf(name,sizeof(name),"ev-crypto-%u",c);if(prctl(PR_SET_NAME,name,0,0,0))return 15;
   uint64_t begin=ns();for(unsigned i=0;i<UPDATES;++i)if(operation(s,cipher,opened,plain,size))return 16;
   uint64_t end=ns();if(prctl(PR_SET_NAME,"ev-crypto-log",0,0,0))return 15;advance(&want,UPDATES);
   int timed=maps(0,0);if(cow(s,&want)||sodium_mprotect_readonly(s)||memcmp(s,&want,sizeof(*s)))return 17;
   cipher[0]^=1;int rejected=crypto_secretbox_open_easy(opened,cipher,size+crypto_secretbox_MACBYTES,s->nonce,s->key)==-1;cipher[0]^=1;
   if(!rejected||sodium_mprotect_noaccess(s)||access_probe(s,c,0,access)||sodium_mprotect_readonly(s)||access_probe(s,c,1,access)||sodium_mprotect_readwrite(s)||access_probe(s,c,2,access)||memcmp(s,&want,sizeof(*s))||sodium_mprotect_noaccess(s))return 18;
   fprintf(out,"%u,%s,%u,%ld,%u,%u,%llu,%llu,%llu,%.3f,%d,%d,%d,%ld,%llu,2,1,1,%llu\n",c,mode?"explicit-unlock":"default-locked",size,(long)getpid(),WARM,UPDATES,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),(double)(end-begin)/UPDATES,base,warm,timed,lock,(unsigned long long)want.counter,(unsigned long long)address);fflush(out);
  }
  sodium_free(s);int remaining=maps(user_page,page);long lock=locked();if(remaining||lock)return 19;
  fprintf(cleanup,"%s,%ld,1,%d,%ld,%d,%d,%llu,1,%d\n",mode?"explicit-unlock":"default-locked",(long)getpid(),remaining,lock,base,maps(0,0),(unsigned long long)want.counter,unlock_zeroed);fflush(cleanup);
 }
 free(cipher);free(opened);free(plain);if(fclose(out)||fclose(access)||fclose(cleanup))return 20;
 puts("WK_CRYPTO_OK cases=1 warm_pairs=512 measured_pairs=4096 cow_checks=2 access_faults=3 authentication_refusals=1 allocations_freed=1 data_ok=1");return 0;
}
