// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_vector(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_PRESSURE_AFTER pipe_vector
#define RT_PIPE_PRESSURE_MAIN retained_pipe_pressure_main
#include "../pipe-pressure-views-20261021/reader.c"
#undef RT_PIPE_PRESSURE_MAIN
#include <sys/uio.h>
static const unsigned vector_offsets[5]={8,16,24,40,64},vector_lengths[5]={3,0,5,9,15};
static void vector_setup(struct iovec*v,unsigned char*storage)
{for(unsigned i=0;i<5;i++)v[i]=(struct iovec){.iov_base=vector_lengths[i]?storage+vector_offsets[i]:0,.iov_len=vector_lengths[i]};}
static int vector_matches(const unsigned char*storage,const unsigned char*expected,unsigned length,unsigned char guard)
{unsigned char touched[96]={0};unsigned consumed=0;for(unsigned i=0;i<5;i++){unsigned n=vector_lengths[i];if(n>length-consumed)n=length-consumed;if(memcmp(storage+vector_offsets[i],expected+consumed,n))return 0;memset(touched+vector_offsets[i],1,n);consumed+=n;}if(consumed!=length)return 0;for(unsigned i=0;i<96;i++)if(!touched[i]&&storage[i]!=guard)return 0;return 1;}
#define VECTOR_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe vectors seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_VECTOR_AFTER
#define RT_PIPE_VECTOR_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_vector(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,words[4],guards[2]={0},zero[4]={0};unsigned char expected[32],first[96],last[96],gather[96];struct iovec v[5];int source=-1,destination=-1;
 for(unsigned i=0;i<4;i++)words[i]=value+i;memcpy(expected,words,sizeof(expected));
 VECTOR_CHECK("original payload and empty copy pipe",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==0);
 VECTOR_CHECK("duplicate original payload for scatter read",tee(fds[0],copies[1],32,SPLICE_F_NONBLOCK)==32);
 memset(gather,0x5a,sizeof(gather));vector_setup(v,gather);VECTOR_CHECK("scatter complete payload across unaligned vectors",readv(copies[0],v,5)==32);VECTOR_CHECK("scatter bytes and untouched guards match",vector_matches(gather,expected,32,0x5a));
 VECTOR_CHECK("scatter read preserves original queue",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==0);
 VECTOR_CHECK("gather write preserves vector ordering",writev(copies[1],v,5)==32);VECTOR_CHECK("gather write queues the complete payload",ioctl(copies[0],FIONREAD,&destination)==0&&destination==32);
 memset(first,0xcc,sizeof(first));vector_setup(v,first);VECTOR_CHECK("read only first seventeen bytes",readv(copies[0],v,4)==17);VECTOR_CHECK("first vector prefix and guards match",vector_matches(first,expected,17,0xcc));VECTOR_CHECK("prefix read leaves fifteen bytes",ioctl(copies[0],FIONREAD,&destination)==0&&destination==15);
 memset(last,0xdd,sizeof(last));vector_setup(v,last);VECTOR_CHECK("short scatter read returns remaining fifteen bytes",readv(copies[0],v,5)==15);VECTOR_CHECK("short scatter payload and unwritten suffix match",vector_matches(last,expected+17,15,0xdd));
 VECTOR_CHECK("short read drains only duplicate queue",ioctl(copies[0],FIONREAD,&destination)==0&&destination==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 memset(last,0xdd,sizeof(last));errno=0;ssize_t empty=readv(copies[0],v,5);int empty_error=errno;VECTOR_CHECK("empty nonblocking scatter read refuses without writes",empty==-1&&empty_error==EAGAIN&&vector_matches(last,expected,0,0xdd));
 struct iovec none[2]={{0,0},{0,0}};VECTOR_CHECK("zero length scatter read succeeds",readv(copies[0],none,2)==0);VECTOR_CHECK("zero length gather write succeeds",writev(copies[1],none,2)==0);
 VECTOR_CHECK("file guards remain unchanged",pread(file,guards,sizeof(guards),0)==sizeof(guards)&&guards[0]==value+101&&guards[1]==value+102&&pread(file,guards,sizeof(guards),128)==sizeof(guards)&&guards[0]==value+101&&guards[1]==value+102);
 struct stat info;VECTOR_CHECK("file bytes current offset and size remain unchanged",pread(file,words,sizeof(words),64)==sizeof(words)&&!memcmp(words,zero,sizeof(words))&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&info)==0&&info.st_size==4096);
 VECTOR_CHECK("final queues and descriptor flags are unchanged",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==0&&fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 if(RT_PIPE_VECTOR_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,32,17,15,32,%d,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,empty_error,(unsigned long long)value);return lazy_log("/output/pipe-vector.csv",row,n,sizeof(row))||errors?1:0;
}
#undef VECTOR_CHECK
#ifndef RT_PIPE_VECTOR_MAIN
#define RT_PIPE_VECTOR_MAIN __wrap_main
#endif
int RT_PIPE_VECTOR_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_pressure_main(argc,argv)||lazy_init_file("/output/pipe-vector.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,read_full,read_prefix,read_tail,write_full,empty_errno,value\n",0620);return retained_pipe_pressure_main(argc,argv);}
