// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include "stack_types.h"
static long stack_ioctl(struct file *file, unsigned int command, unsigned long address)
{
 struct stack_request request;
 struct bpf_prog *program;
 unsigned long entry;
 word x;
 long error = -EINVAL;
 command -= STACK_REQUEST_BASE;
 if (command >= 5 || copy_from_user(&request, (void __user *)address, sizeof(request))) return -EINVAL;
 program = bpf_prog_get_type(request.fd, BPF_PROG_TYPE_SYSCALL);
 if (IS_ERR(program)) return PTR_ERR(program);
 if (!program->aux->func || program->aux->func_cnt != 2 || !program->aux->func[1]->jited ||
     (!program->aux->trusted_kernel && !program->aux->func_info_aux[1].verified)) goto out;
 entry = (unsigned long)program->aux->func[1]->bpf_func;
 request.tier = program->aux->trusted_kernel ? 1 : 0;
 x = request.input;
 switch (command) {
 case 0: {
  word (*fn)(word,word,word,word,word,word,word) = (void *)entry;
  request.result = fn(x,x+1,x+2,x+3,x+4,x+5,x+6);
  break;
 }
 case 1: {
  word (*fn)(word,word,word,word,word,word,word,word,word,word) = (void *)entry;
  request.result = fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9);
  break;
 }
 case 2: {
  word (*fn)(struct abi_wide,word) = (void *)entry;
  struct abi_wide value = {x,x+1,x+2};
  request.result = fn(value,x+3);
  break;
 }
 case 3: {
  word (*fn)(word,word,word,word,word,struct abi_pair,word) = (void *)entry;
  struct abi_pair value = {x+5,x+6};
  request.result = fn(x,x+1,x+2,x+3,x+4,value,x+7);
  break;
 }
 case 4: {
  struct abi_wide (*fn)(word) = (void *)entry;
  struct abi_wide value = fn(x);
  request.result = value.a;request.result2 = value.b;request.result3 = value.c;
  break;
 }
 }
 error = copy_to_user((void __user *)address, &request, sizeof(request)) ? -EFAULT : 0;
out:
 bpf_prog_put(program);return error;
}
static const struct file_operations stack_fops = {.owner=THIS_MODULE,.unlocked_ioctl=stack_ioctl};
static struct miscdevice stack_device = {.minor=MISC_DYNAMIC_MINOR,.name="p_native_stack",.fops=&stack_fops};
static int __init stack_init(void) { return misc_register(&stack_device); }
static void __exit stack_exit(void) { misc_deregister(&stack_device); }
module_init(stack_init);
module_exit(stack_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P native stack ABI execution fixture");
