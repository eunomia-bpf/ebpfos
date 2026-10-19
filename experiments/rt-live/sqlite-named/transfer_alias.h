/* SPDX-License-Identifier: GPL-2.0-only */
/* Fault controls on the actual outgoing component lease, at idle boundaries. */
static void transfer_alias_row(FILE *out,unsigned offer,unsigned group,const char *check,
 int rc,int expected,int live,int reused,int resource,unsigned errors)
{
 fprintf(out,"%u,%u,%s,%d,%d,%d,%d,%d,%u\n",offer,group,check,rc,expected,live,reused,resource,errors);
 fflush(out);
}
static int transfer_alias_begin_check(FILE *out,unsigned offer,unsigned group,
 struct rt_cooperative_transfer *transfer,struct rt_cooperative_transfer *copy)
{
 *copy=*transfer;int pin=transfer->descriptor;
 int rc=rt_cooperative_delegate_release(copy),live=fcntl(pin,F_GETFD)>=0;
 unsigned errors=rc!=-EXDEV||!live;
 transfer_alias_row(out,offer,group,"copy-release",rc,-EXDEV,live,0,0,errors);
 if(!errors)return 0;
 /* Diagnostic old implementation: the copy closed the real queued lease.
  * Reuse that number and observe the original closing the unrelated memfd.
  * No worker is released to import the broken queued capability. */
 if(!live){
  int unrelated=memfd_create("unrelated-transfer-resource",MFD_CLOEXEC);if(unrelated<0)return 1;
  rc=rt_cooperative_delegate_release(transfer);int survives=fcntl(unrelated,F_GETFD)>=0;
  transfer_alias_row(out,offer,group,"original-release-after-reuse",rc,0,0,unrelated==pin,survives,rc!=0||!survives);
  if(survives)close(unrelated);
 }
 return 1;
}
static int transfer_alias_finish_check(FILE *out,unsigned offer,unsigned group,
 struct rt_cooperative_transfer *transfer,struct rt_cooperative_transfer *copy,int acknowledgement,unsigned expected)
{
 int pin=transfer->descriptor;
 int rc=rt_cooperative_delegate_finish(copy,acknowledgement,expected),live=fcntl(pin,F_GETFD)>=0;
 transfer_alias_row(out,offer,group,"copy-finish",rc,-EXDEV,live,0,0,rc!=-EXDEV||!live);
 if(rc!=-EXDEV||!live)return 1;
 rc=rt_cooperative_delegate_finish(transfer,acknowledgement,expected);live=fcntl(pin,F_GETFD)>=0;
 transfer_alias_row(out,offer,group,"original-finish",rc,0,live,0,0,rc!=0||live);
 if(rc||live)return 1;
 int unrelated=memfd_create("reused-transfer-resource",MFD_CLOEXEC);if(unrelated<0)return 1;
 int reused=unrelated==pin,errors=0;
 rc=rt_cooperative_delegate_release(copy);live=fcntl(unrelated,F_GETFD)>=0;
 transfer_alias_row(out,offer,group,"stale-copy-release",rc,-EXDEV,0,reused,live,rc!=-EXDEV||!live||!reused);errors|=rc!=-EXDEV||!live||!reused;
 rc=rt_cooperative_delegate_finish(copy,acknowledgement,expected);live=fcntl(unrelated,F_GETFD)>=0;
 transfer_alias_row(out,offer,group,"stale-copy-finish",rc,-EXDEV,0,reused,live,rc!=-EXDEV||!live);errors|=rc!=-EXDEV||!live;
 if(live)close(unrelated);return errors;
}
