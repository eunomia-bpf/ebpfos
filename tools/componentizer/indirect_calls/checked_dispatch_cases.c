// SPDX-License-Identifier: GPL-2.0-only
/* One class PoC, compiled only by test_checked_dispatch.py. */
struct file {long value;};
long effects;
__attribute__((noinline)) long read_case(struct file *f,char *data,long count,long *pos)
{
	for(long i=0;i<count;++i)data[i]=(char)(f->value+i+*pos);
	*pos+=count;return count;
}
__attribute__((noinline)) long write_case(struct file *f,char *data,long count,long *pos)
{
	for(long i=0;i<count;++i)f->value+=(unsigned char)data[i];
	*pos+=count;return f->value;
}
__attribute__((noinline)) int register_case(void *callback) {return callback?17:-3;}
__attribute__((noinline)) void trace_case(void *data,int count) {*(long *)data+=count;}
__attribute__((noinline)) int notifier_case(void *data,long count,void *other) {return (int)(*(long *)data+count-*(long *)other);}
__attribute__((noinline)) long scalar_case(long value) {return value^0x55;}
__attribute__((noinline)) void void_case(void) {++effects;}
__attribute__((noinline)) struct file *pointer_case(struct file *f) {return f->value&1?0:f;}
__attribute__((noinline)) void wide_energy_case(void *data,struct file *f,int cpu,unsigned long energy,unsigned long maximum)
{
	*(unsigned long *)data+=energy+maximum+(unsigned int)cpu;
	f->value^=(long)(energy-maximum);
}
__attribute__((noinline)) void wide_switch_case(void *data,_Bool preempt,struct file *prev,struct file *next,unsigned int state)
{
	*(unsigned long *)data+=state+preempt;
	prev->value^=next->value^(long)state;
	next->value^=preempt?0x123:0x456;
}
/* Deliberately absent from the source registration BTF used by the producer. */
__attribute__((noinline)) long unlisted_read(struct file *f,char *data,long count,long *pos)
{
	return read_case(f,data,count,pos);
}

/* Four typed object registers plus one complete scalar-only status record. */
__attribute__((noinline)) long four_pointer_case(struct file *first,struct file *second,
	long *input,long *output,int count)
{
	*output+=first->value+count;
	second->value^=*input;
	return *output-*input;
}
