/* SPDX-License-Identifier: GPL-2.0-only */
#include "manager.h"
struct module_input module_input;
struct ebpfos_program_batch module_candidates;
__attribute__((section("syscall"),used))
int module_prepare(struct module_request *request)
{
 if (module_input.description.instructions != 2 || module_input.description.functions > 1) return -22;
 if (request->operation == 0)
  request->result=ebpfos_program_batch_load(&module_candidates,request->epoch,
   &module_input.description,module_input.instructions,
   module_input.description.functions?&module_input.function:0,&module_input.attachment,0,0);
 else if(request->operation == 1)
  request->result=ebpfos_program_batch_release(&module_candidates,request->epoch);
 else return -22;
 return 0;
}
char module_license[] __attribute__((section("license"),used))="GPL";
