/* SPDX-License-Identifier: GPL-2.0-only */
extern unsigned long rt_users_read(unsigned long),rt_users_add(unsigned long),rt_users_offset(unsigned long);
unsigned char v_users_values[64] __attribute__((aligned(8)));
void v_users_pause(void){}
static const void *const entries[]={rt_users_read,rt_users_add,rt_users_offset};
const void *const *const ebpfos_native_entry_functions=entries;
const unsigned ebpfos_native_entry_function_count=3;
static const unsigned char offsets[]={0,0,0};const unsigned char *const ebpfos_native_entry_offsets=offsets;
int main(void){return rt_users_read(0)+rt_users_offset(0)==4?0:1;}
