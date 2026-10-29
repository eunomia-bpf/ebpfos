// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long word;
struct local_record { word count;void *pointer; };
__attribute__((noinline)) word local_template(word x)
{
 struct local_record value={~0UL,0};
 // A compiler escape keeps the real automatic-object initialization in IR.
 __asm__ volatile(""::"r"(&value):"memory");
 return value.count+x+(value.pointer?3:7);
}
