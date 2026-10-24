// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
struct input {const char *text;size_t length;long value;int error;};
#define INPUT(s,v,e) {s,sizeof(s)-1,v,e}
static const struct input signed_inputs[]={
 INPUT("0\n",0,0),INPUT("+17",17,0),INPUT("042",34,0),INPUT("0x20",32,0),
 INPUT("-1",-1,0),INPUT("-010",-8,0),INPUT("-0x20",-32,0),INPUT("1000",1000,0),
 INPUT("-1000",-1000,0),INPUT("+0X2A\n",42,0),INPUT(" \t7 \n",7,0),INPUT("-0",0,0),
 INPUT("1001",0,EINVAL),INPUT("-1001",0,EINVAL),INPUT("2147483648",0,ERANGE),
 INPUT("-2147483649",0,ERANGE),INPUT("9223372036854775808",0,ERANGE),
 INPUT("-9223372036854775809",0,ERANGE),INPUT("18446744073709551615",0,ERANGE),
 INPUT("18446744073709551616",0,ERANGE),INPUT("abc",0,EINVAL),INPUT("1z",0,EINVAL),
 INPUT("+",0,EINVAL),INPUT("-",0,EINVAL),INPUT("0x",0,EINVAL),INPUT("08",0,EINVAL),
 INPUT("0xg",0,EINVAL),INPUT("1\n2",0,EINVAL),INPUT("++1",0,EINVAL),INPUT(" \t\n",0,EINVAL),
 INPUT("",0,EINVAL),INPUT("7\0garbage",7,0),
};
static const struct input unsigned_inputs[]={
 INPUT("32768",32768,0),INPUT("0x10000",65536,0),INPUT("0100000",32768,0),
 INPUT("1048576",1048576,0),INPUT("0",0,EINVAL),INPUT("-1",0,EINVAL),
 INPUT("+65536",0,EINVAL),INPUT("65536z",0,EINVAL),
 INPUT("9223372036854775808",0,EINVAL),INPUT("18446744073709551615",0,EINVAL),
 INPUT("18446744073709551616",0,EINVAL),
};
static int read_value(int fd,long *value)
{
 char text[64],*end;ssize_t n=pread(fd,text,sizeof(text)-1,0);if(n<=0)return -1;
 text[n]=0;errno=0;*value=strtol(text,&end,10);return errno||*end!='\n'||end[1]? -1:0;
}
#define CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"integer case %u %s errno %d\n",test,label,errno);}}while(0)
int main(void)
{
 puts("case,checks,errors,signed_inputs,unsigned_inputs,accepted,invalid,overflow,signed_restored,unsigned_restored");
 for(unsigned test=0;test<64;test++){
  unsigned checks=0,errors=0,accepted=0,invalid=0,overflow=0;
  int fds[2]={open("/proc/self/oom_score_adj",O_RDWR|O_CLOEXEC),open("/proc/sys/kernel/pid_max",O_RDWR|O_CLOEXEC)};
  CHECK("open signed process state",fds[0]>=0);CHECK("open unsigned system state",fds[1]>=0);if(errors)return 1;
  long original[2]={0,0};CHECK("read initial signed state",read_value(fds[0],original)==0);CHECK("read initial unsigned state",read_value(fds[1],original+1)==0);if(errors)return 2;
  for(unsigned which=0;which<2;which++){
   const struct input *inputs=which?unsigned_inputs:signed_inputs;
   size_t count=which?sizeof(unsigned_inputs)/sizeof(*inputs):sizeof(signed_inputs)/sizeof(*inputs);
   long expected=original[which];
   for(size_t i=0;i<count;i++){
    const struct input *in=inputs+i;CHECK("seek write position",lseek(fds[which],0,SEEK_SET)==0);
    errno=0;ssize_t n=write(fds[which],in->text,in->length);int error=errno;
    CHECK("conversion result and errno",in->error?(n==-1&&error==in->error):(n==(ssize_t)in->length));
    if(!in->error){accepted++;if(in->length)expected=in->value;}else if(in->error==ERANGE)overflow++;else invalid++;
    long actual=0;CHECK("failed conversion preserves state",read_value(fds[which],&actual)==0&&actual==expected);
   }
   char text[64];int length=snprintf(text,sizeof(text),"%ld",original[which]);
   CHECK("seek restoration position",lseek(fds[which],0,SEEK_SET)==0);
   CHECK("restore original state",write(fds[which],text,(size_t)length)==length);
   long actual=0;CHECK("read restored state",read_value(fds[which],&actual)==0&&actual==original[which]);
   CHECK("close process control",close(fds[which])==0);
  }
  printf("%u,%u,%u,32,11,%u,%u,%u,1,1\n",test,checks,errors,accepted,invalid,overflow);if(errors)return 3;
 }
 return 0;
}
