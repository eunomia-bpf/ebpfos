// SPDX-License-Identifier: GPL-2.0-only
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/utsname.h>
#include <unistd.h>
static int mode_read(const char *path)
{int value=99;FILE *f=fopen(path,"r");if(!f||fscanf(f,"%d",&value)!=1||fclose(f))return 99;return value;}
static int mode_write(int mode)
{char text[16];int size=snprintf(text,sizeof(text),"%d\n",mode);int fd=open("/proc/sys/kernel/sysctl_writes_strict",O_WRONLY);if(fd<0)return 1;int fail=write(fd,text,size)!=size;return close(fd)||fail;}
int main(void)
{
 unsigned generation=strtoul(getenv("RT_NATIVE_GENERATION"),NULL,10);struct utsname initial,stored;
 int original=mode_read("/proc/sys/kernel/sysctl_writes_strict");if(uname(&initial)||original< -1||original>1)return 2;
 static const int modes[]={1,0,-1,1},positions[]={0,2,8};
 for(unsigned i=0;i<12;++i){
  int mode=modes[i/3],position=positions[i%3];char visible[32],expected[32];
  if(mode_write(mode)||mode_read("/proc/sys/kernel/sysctl_writes_strict")!=mode||mode_read("/proc/rt_native_state")!=mode||sethostname("Alpha",5))return 3;
  int fd=open("/proc/sys/kernel/hostname",O_WRONLY);if(fd<0||lseek(fd,position,SEEK_SET)!=position)return 4;
  ssize_t count=write(fd,"Z\n",2);if(count!=2||close(fd)||uname(&stored))return 5;
  const char *value=(mode!=1||position==0)?"Z":position==2?"AlZ":"Alpha";
  if(strcmp(stored.nodename,value))return 6;
  fd=open("/proc/sys/kernel/hostname",O_RDONLY);if(fd<0)return 7;
  ssize_t length=read(fd,visible,sizeof(visible)-1);if(length<=0||close(fd))return 8;
  visible[length]=0;snprintf(expected,sizeof(expected),"%s\n",value);expected[0]+=generation;
  if(strcmp(visible,expected))return 9;visible[length-1]=0;
  printf("sysctlstring,%u,%d,%d,%zd,%s,%s\n",i,mode,position,count,stored.nodename,visible);
 }
 if(mode_write(original)||sethostname(initial.nodename,strlen(initial.nodename)))return 10;
 FILE *f=fopen("/proc/rt_native_unit","r");if(!f)return 11;char line[256];unsigned cases=0,batches=0;
 while(fgets(line,sizeof(line),f)){
  if(!strncmp(line,"string,",7)){
   unsigned index,input,out,first;long long position,after;
   if(sscanf(line,"string,%u,%lld,%u,%u,%lld,%u",&index,&position,&input,&out,&after,&first)!=6||index!=cases)return 12;
   unsigned expected=position>5?0:5-position;if(expected>input)expected=input;if(position<=5&&expected<input)++expected;
   unsigned byte=expected?((position==5?'\n':"Alpha"[position])+generation):0;
   if(out!=expected||after!=position+expected||first!=byte)return 13;++cases;
  }else{
   unsigned sample,calls;unsigned long ns,total;
   if(sscanf(line,"cost,proc_dostring,%u,%u,%lu,%lu",&sample,&calls,&ns,&total)!=4||sample!=batches||calls!=65536||!ns||total!=(77UL+generation)*calls)return 14;++batches;
  }
  fputs(line,stdout);
 }
 return ferror(f)||fclose(f)||cases!=20||batches!=16?15:0;
}
