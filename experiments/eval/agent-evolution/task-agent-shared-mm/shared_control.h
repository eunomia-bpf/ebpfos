// SPDX-License-Identifier: GPL-2.0-only
// Userspace stimulus only: CLONE_VM child has its own stack and fd table.
// No libc, TLS, allocation, errno or C++ stream operations run in the child.
#ifndef WK_SHARED_CONTROL_H
#define WK_SHARED_CONTROL_H
static long shared_call(long n,long a=0,long b=0,long c=0,long d=0,long e=0,long f=0){
 register long r10 __asm__("r10")=d,r8 __asm__("r8")=e,r9 __asm__("r9")=f;long r;
 __asm__ volatile("syscall":"=a"(r):"a"(n),"D"(a),"S"(b),"d"(c),"r"(r10),"r"(r8),"r"(r9):"rcx","r11","memory");return r;
}
static uint64_t shared_stamp(){timespec t{};if(shared_call(SYS_clock_gettime,CLOCK_MONOTONIC,(long)&t))return 0;return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int shared_maps(){
 long fd=shared_call(SYS_openat,AT_FDCWD,(long)"/proc/self/maps",O_RDONLY);if(fd<0)return -1;
 char buffer[4096];int count=0;long n;while((n=shared_call(SYS_read,fd,(long)buffer,sizeof(buffer)))>0)for(long i=0;i<n;++i)count+=buffer[i]=='\n';
 shared_call(SYS_close,fd);return n<0?-1:count;
}
struct SharedControl{int backing,input,output;unsigned marker;long group_rc;};
static Work shared_work(int backing,char mode,unsigned units){
 Work s{};s.pid=shared_call(SYS_getpid);s.units=units;s.before=shared_maps();
 const unsigned long raw=0x4000012345UL,length=28672,expected=(raw+32767UL)&~32767UL;auto begin=shared_stamp();
 for(unsigned i=0;i<units;++i){
  unsigned long argument=mode=='N'?expected:raw;++s.mmap_calls;auto result=shared_call(SYS_mmap,argument,length,3,MAP_SHARED,backing,0);
  if(result<0){++s.errors;break;}
  if((unsigned long)result%32768){++s.retries;++s.munmap_calls;if(shared_call(SYS_munmap,result,length)){++s.errors;break;}++s.mmap_calls;result=shared_call(SYS_mmap,expected,length,3,MAP_SHARED,backing,0);if(result<0){++s.errors;break;}}
  auto*p=(unsigned char*)result;if((unsigned long)result!=expected||p[0]!=17||p[length-4096]!=17)++s.errors;p[0]=29;if(p[0]!=29)++s.errors;p[0]=17;
  ++s.munmap_calls;if(shared_call(SYS_munmap,result,length)){++s.errors;break;}++s.completed;
 }s.ns=shared_stamp()-begin;s.after=shared_maps();return s;
}
static int shared_control(void*argument){
 auto*w=(SharedControl*)argument;w->group_rc=shared_call(SYS_setpgid);
 int keep[3]={w->backing,w->input,w->output};for(int i=0;i<3;++i)for(int j=i+1;j<3;++j)if(keep[j]<keep[i]){int n=keep[i];keep[i]=keep[j];keep[j]=n;}
 unsigned first=0;for(int fd:keep){if((unsigned)fd>first&&shared_call(SYS_close_range,first,fd-1,0))return 41;first=fd+1;}
 if(shared_call(SYS_close_range,first,~0U,0))return 42;
 __atomic_store_n(&w->marker,(unsigned)shared_call(SYS_getpid),__ATOMIC_RELEASE);
 Command c{};while(shared_call(SYS_read,w->input,(long)&c,sizeof(c))==sizeof(c)&&c.mode!='X'){
  auto s=shared_work(w->backing,c.mode,c.units);if(shared_call(SYS_write,w->output,(long)&s,sizeof(s))!=sizeof(s))return 40;
 }return 0;
}
#endif
