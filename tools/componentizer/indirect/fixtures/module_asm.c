// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Ordinary C return effect; no kernel function or body is replaced here.
extern void asm_return_leaf(void);
asm(".text\n.globl asm_return_leaf\n.type asm_return_leaf,@function\n"
    "asm_return_leaf: ret; int3\n.size asm_return_leaf,.-asm_return_leaf\n");
__attribute__((section("syscall"), used)) int program(void)
{
    asm_return_leaf();
    return 0;
}
__attribute__((section("license"), used)) char _license[] = "GPL";
