// SPDX-License-Identifier: GPL-2.0-only
#include <linux/capability.h>
#include <linux/file.h>
#include <linux/fs.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include <linux/ebpfos_file_view.h>
#include "memory_probe.h"
static long memory_control(struct file *file,unsigned int cmd,unsigned long arg)
{
 struct memory_probe request;
 struct file *target=NULL;
 if(!capable(CAP_SYS_ADMIN))return -EPERM;
 if(cmd==MEMORY_CLEAR)return ebpfos_object_view_select(-1);
 if(cmd!=MEMORY_PROBE)return -ENOTTY;
 if(copy_from_user(&request,(void __user *)arg,sizeof(request)))return -EFAULT;
 if(request.descriptor!=-1){target=fget(request.descriptor);if(!target)return -EBADF;}
 ebpfos_test_file_memory(target,&request);
 if(target)fput(target);
 return copy_to_user((void __user *)arg,&request,sizeof(request))?-EFAULT:0;
}
static const struct file_operations memory_operations={.owner=THIS_MODULE,.unlocked_ioctl=memory_control,.llseek=noop_llseek};
static struct miscdevice memory_device={.minor=MISC_DYNAMIC_MINOR,.name="file-view-memory",.fops=&memory_operations,.mode=0600};
static int __init memory_test_init(void){return misc_register(&memory_device);}
late_initcall(memory_test_init);
