// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "handle_binding_fixture.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/vfs.h>
#include <unistd.h>

static const char *prefix;
static char expected[4096];
static ssize_t extent;
static int control;
static FILE *observations;
static void marker(const char *suffix, int wait)
{
 char path[4096];snprintf(path,sizeof(path),"%s.%s",prefix,suffix);
 if (!wait) {int fd=open(path,O_WRONLY|O_CREAT,0644);assert(fd>=0);close(fd);return;}
 for (unsigned i=0;i<6000;i++) {if (!access(path,F_OK)) return;usleep(10000);}
 assert(!"file choice phase timed out");
}
static struct handle_snapshot observe(int fd, const char *phase, const char *handle)
{
 struct handle_snapshot s={.fd=fd};assert(!ioctl(control,HANDLE_SNAPSHOT,&s));
 fprintf(observations,"%s,%s,%llu,%llu,%llu,%llu,%u\n",phase,handle,
  (unsigned long long)s.handle,(unsigned long long)s.inode,
  (unsigned long long)s.operations_table,(unsigned long long)s.splice_read,s.bound_operations);
 fflush(observations);
 fprintf(stderr,"FILE_CHOICE %s %s bound=%u table=%llu splice=%llu\n",phase,handle,s.bound_operations,
  (unsigned long long)s.operations_table,(unsigned long long)s.splice_read);return s;
}
static void transfer(int fd, const char *phase, const char *handle,
                     const char *bytes, ssize_t length)
{
 int pipefd[2];char actual[4096];assert(!pipe(pipefd));assert(lseek(fd,0,SEEK_SET)==0);
 fprintf(stderr,"FILE_SPLICE_ENTER %s %s expected=%zd\n",phase,handle,length);
 ssize_t n=splice(fd,NULL,pipefd[1],NULL,sizeof(actual),0);
 fprintf(stderr,"FILE_SPLICE_RETURN %s %s actual=%zd\n",phase,handle,n);assert(n==length);
 assert(read(pipefd[0],actual,n)==n);assert(!memcmp(actual,bytes,n));
 fprintf(stderr,"FILE_SPLICE_BYTES_OK %s %s bytes=%zd\n",phase,handle,n);
 close(pipefd[0]);close(pipefd[1]);
}
int main(int argc,char **argv)
{
 bool same=argc==5 && !strcmp(argv[4],"same-filesystem");
 assert(argc==3 || argc==4 || same);prefix=argv[2];
 char output[4096];snprintf(output,sizeof(output),"%s.csv",prefix);
 observations=fopen(output,"w");assert(observations);
 fputs("phase,handle,file,inode,table,splice_read,bound_operations\n",observations);
 control=open("/dev/handle-binding",O_RDWR);assert(control>=0);
 int old=open(argv[1],O_RDONLY);assert(old>=0);
 extent=read(old,expected,sizeof(expected));assert(extent>0);
 struct handle_snapshot baseline=observe(old,"before","old");assert(!baseline.bound_operations);
 int peer_old=-1,peer_active=-1;char peer_bytes[4096];ssize_t peer_length=0;
 struct handle_snapshot peer_baseline={0},peer_published={0};
 const char *peer_old_label=same?"same-filesystem-old":"other-filesystem-old";
 const char *peer_new_label=same?"same-filesystem-new":"other-filesystem-new";
 const char *peer_retained_label=same?"same-filesystem-retained":"other-filesystem-retained";
 const char *peer_fresh_label=same?"same-filesystem-fresh":"other-filesystem-fresh";
 if(argc>=4) {
  peer_old=open(argv[3],O_RDONLY);assert(peer_old>=0);
  peer_length=read(peer_old,peer_bytes,sizeof(peer_bytes));assert(peer_length>0);
  struct statfs selected_fs,peer_fs;
  assert(!fstatfs(old,&selected_fs) && !fstatfs(peer_old,&peer_fs));
  assert((selected_fs.f_type==peer_fs.f_type)==same);
  fprintf(stderr,"FILE_CHOICE_FILESYSTEMS selected=%lx peer=%lx\n",
      (unsigned long)selected_fs.f_type,(unsigned long)peer_fs.f_type);
  peer_baseline=observe(peer_old,"before",peer_old_label);
  assert(!peer_baseline.bound_operations);
  assert((peer_baseline.splice_read==baseline.splice_read)==same);
  assert(peer_baseline.inode!=baseline.inode);
 }
 marker("ready",0);marker("published",1);
 int selected=open(argv[1],O_RDONLY);assert(selected>=0);
 struct handle_snapshot active=observe(selected,"published","selected");
 struct handle_snapshot peer=observe(old,"published","old");
 assert(active.inode==peer.inode && active.handle!=peer.handle);
 assert(active.bound_operations && !peer.bound_operations);
 assert(active.splice_read!=baseline.splice_read && peer.splice_read==baseline.splice_read);
 transfer(old,"published","old",expected,extent);transfer(selected,"published","selected",expected,extent);
 if(argc>=4) {
  peer_active=open(argv[3],O_RDONLY);assert(peer_active>=0);
  if(same) {
   struct handle_snapshot old_peer=observe(peer_old,"published",peer_old_label);
   assert(!old_peer.bound_operations && old_peer.splice_read==peer_baseline.splice_read);
  }
  struct handle_snapshot other=observe(peer_active,"published",peer_new_label);
  assert(other.inode==peer_baseline.inode && other.handle!=peer_baseline.handle);
  assert(other.bound_operations==same);
  assert(other.splice_read==(same?active.splice_read:peer_baseline.splice_read));
  peer_published=other;
  transfer(peer_old,"published",peer_old_label,peer_bytes,peer_length);
  transfer(peer_active,"published",peer_new_label,peer_bytes,peer_length);
 }
 marker("observed",0);marker("withdrawn",1);
 struct handle_snapshot retained=observe(selected,"withdrawn","selected");
 assert(retained.operations_table==active.operations_table && retained.splice_read==active.splice_read);
 int fresh=open(argv[1],O_RDONLY);assert(fresh>=0);
 struct handle_snapshot restored=observe(fresh,"withdrawn","fresh");
 assert(!restored.bound_operations && restored.splice_read==baseline.splice_read);
 transfer(old,"withdrawn","old",expected,extent);transfer(selected,"withdrawn","selected",expected,extent);
 transfer(fresh,"withdrawn","fresh",expected,extent);
 if(argc>=4) {
  if(same) {
   struct handle_snapshot old_peer=observe(peer_old,"withdrawn",peer_old_label);
   assert(!old_peer.bound_operations && old_peer.splice_read==peer_baseline.splice_read);
   transfer(peer_old,"withdrawn",peer_old_label,peer_bytes,peer_length);
  }
  struct handle_snapshot other=observe(peer_active,"withdrawn",peer_retained_label);
  assert(other.bound_operations==same);
  assert(other.operations_table==peer_published.operations_table &&
         other.splice_read==peer_published.splice_read);
  int peer_fresh=open(argv[3],O_RDONLY);assert(peer_fresh>=0);
  other=observe(peer_fresh,"withdrawn",peer_fresh_label);
  assert(!other.bound_operations && other.splice_read==peer_baseline.splice_read);
  transfer(peer_active,"withdrawn",peer_retained_label,peer_bytes,peer_length);
  transfer(peer_fresh,"withdrawn",peer_fresh_label,peer_bytes,peer_length);
  close(peer_fresh);close(peer_active);close(peer_old);
 }
 close(fresh);close(selected);close(old);close(control);fclose(observations);marker("done",0);
 return 0;
}
