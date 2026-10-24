/* SPDX-License-Identifier: GPL-2.0-only */
/* Native callers for differential checks of integer record result registers.
 * Build the kernel arm as an extra diagnostic object, never a replacement.
 */
#define RESULT_IOCTL_MAGIC 'e'
#ifdef __KERNEL__
#include <linux/init.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/tnum.h>
#include <linux/uaccess.h>
#include <linux/zstd_lib.h>
struct result_request { u64 words[4], result[2]; };
/* Volatile targets preserve real native calls through Linux LTO. */
static struct tnum (*volatile result_const)(u64)=tnum_const;
static struct tnum (*volatile result_and)(struct tnum,struct tnum)=tnum_and;
static struct tnum (*volatile result_cast)(struct tnum,u8)=tnum_cast;
static struct tnum (*volatile result_lshift)(struct tnum,u8)=tnum_lshift;
static struct tnum (*volatile result_rshift)(struct tnum,u8)=tnum_rshift;
static struct tnum (*volatile result_arshift)(struct tnum,u8,u8)=tnum_arshift;
static struct tnum (*volatile result_const_subreg)(struct tnum,u32)=tnum_const_subreg;
static ZSTD_bounds (*volatile result_bounds)(ZSTD_dParameter)=ZSTD_dParam_getBounds;
static long result_ioctl(struct file *file,unsigned int command,unsigned long argument)
{
 struct result_request r;struct tnum value;
 if(_IOC_TYPE(command)!=RESULT_IOCTL_MAGIC || _IOC_SIZE(command)!=sizeof(r))return -ENOTTY;
 command=_IOC_NR(command);
 if(copy_from_user(&r,(void __user *)argument,sizeof(r)))return -EFAULT;
 if(command==0)value=result_const(r.words[0]);
 else if(command==1)value=result_and((struct tnum){r.words[0],r.words[1]},(struct tnum){r.words[2],r.words[3]});
 else if(command==2 && r.words[2]<8)value=result_cast((struct tnum){r.words[0],r.words[1]},r.words[2]);
 else if(command==3 && r.words[2]<64)value=result_lshift((struct tnum){r.words[0],r.words[1]},r.words[2]);
 else if(command==4 && r.words[2]<64)value=result_rshift((struct tnum){r.words[0],r.words[1]},r.words[2]);
 else if(command==5 && (r.words[3]==32 || r.words[3]==64) && r.words[2]<r.words[3])
  value=result_arshift((struct tnum){r.words[0],r.words[1]},r.words[2],r.words[3]);
 else if(command==6)value=result_const_subreg((struct tnum){r.words[0],r.words[1]},(u32)r.words[2]);
 else if(command==7) {
  ZSTD_bounds bounds=result_bounds((ZSTD_dParameter)r.words[0]);
  r.result[0]=bounds.error;
  r.result[1]=(u32)bounds.lowerBound|((u64)(u32)bounds.upperBound<<32);
  return copy_to_user((void __user *)argument,&r,sizeof(r))?-EFAULT:0;
 }
 else return -EINVAL;
 r.result[0]=value.value;r.result[1]=value.mask;
 return copy_to_user((void __user *)argument,&r,sizeof(r))?-EFAULT:0;
}
static const struct file_operations result_ops={.unlocked_ioctl=result_ioctl};
static struct miscdevice result_device={.minor=MISC_DYNAMIC_MINOR,.name="ebpfos_result_test",.fops=&result_ops,.mode=0600};
static int __init result_init(void){return misc_register(&result_device);}
device_initcall(result_init);
#else
#include <stdint.h>
#include <stdio.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <errno.h>
struct result_request { uint64_t words[4], result[2]; };
int main(void)
{
 int fd=open("/dev/ebpfos_result_test",O_RDONLY);if(fd<0)return 2;
 uint64_t state=0x123456789abcdefULL,checksum=0;
 for(unsigned i=0;i<4096;i++)for(unsigned operation=0;operation<8;operation++) {
  struct result_request r={0};uint64_t a,b;
  for(unsigned j=0;j<4;j++){state^=state<<13;state^=state>>7;state^=state<<17;r.words[j]=state;}
  if(operation==0){a=r.words[0];b=0;}
  else if(operation==1){a=r.words[0]&r.words[2];b=(r.words[0]|r.words[1])&(r.words[2]|r.words[3])&~a;}
  else if(operation==2){r.words[2]=i%8;uint64_t mask=(1ULL<<(r.words[2]*8))-1;a=r.words[0]&mask;b=r.words[1]&mask;}
  else if(operation==3){r.words[2]=i%64;a=r.words[0]<<r.words[2];b=r.words[1]<<r.words[2];}
  else if(operation==4){r.words[2]=i%64;a=r.words[0]>>r.words[2];b=r.words[1]>>r.words[2];}
  else if(operation==5){
   r.words[3]=i&1?32:64;r.words[2]=(i/2)%r.words[3];
   if(r.words[3]==32){a=(uint32_t)((int32_t)r.words[0]>>r.words[2]);b=(uint32_t)((int32_t)r.words[1]>>r.words[2]);}
   else {a=(uint64_t)((int64_t)r.words[0]>>r.words[2]);b=(uint64_t)((int64_t)r.words[1]>>r.words[2]);}
  }else if(operation==6) {a=(r.words[0]&0xffffffff00000000ULL)|(uint32_t)r.words[2];b=(r.words[1]&0xffffffff00000000ULL)&~a;}
  else {
   static const uint32_t parameters[]={100,1000,1001,1002,1003,1004,1005,0,99,101,999,1006,UINT32_MAX,0x80000000,0x7fffffff};
   uint32_t parameter=parameters[i%(sizeof(parameters)/sizeof(parameters[0]))];
   r.words[0]=parameter;a=0;
   if(parameter==100)b=10ULL|(31ULL<<32);
   else if(parameter>=1000 && parameter<=1004)b=1ULL<<32;
   else if(parameter==1005)b=1024ULL|(131072ULL<<32);
   else {a=(uint64_t)-40;b=0;}
  }
  int rc=ioctl(fd,_IOWR(RESULT_IOCTL_MAGIC,operation,struct result_request),&r);
  if(rc || r.result[0]!=a || r.result[1]!=b){printf("mismatch,%u,%u,rc=%d,errno=%d,w0=%llx,w1=%llx,w2=%llx,expected=%llx/%llx,actual=%llx/%llx\n",i,operation,rc,errno,(unsigned long long)r.words[0],(unsigned long long)r.words[1],(unsigned long long)r.words[2],(unsigned long long)a,(unsigned long long)b,(unsigned long long)r.result[0],(unsigned long long)r.result[1]);return 3;}
  checksum+=r.result[0]^(r.result[1]*0x9e3779b97f4a7c15ULL);
 }
 close(fd);printf("record_result_pairs,32768\nmixed_result_pairs,4096\nchecksum,%llu\n",(unsigned long long)checksum);return 0;
}
#endif
