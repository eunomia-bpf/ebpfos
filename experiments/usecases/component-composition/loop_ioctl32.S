# A 32-bit i386 ioctl on /dev/loop0: the compat path into lo_ioctl.
# open("/dev/loop0", O_RDONLY), then LOOP_GET_STATUS64, then exit.
.intel_syntax noprefix
.global _start
.text
_start:
    mov eax, 5              /* open */
    mov ebx, offset path
    xor ecx, ecx
    int 0x80
    cmp eax, 0
    jl  fail
    mov ebx, eax
    mov eax, 54             /* ioctl */
    mov ecx, 0x4C0B         /* LOOP_GET_STATUS64 */
    mov edx, offset buf
    int 0x80
    mov eax, 1              /* exit */
    xor ebx, ebx
    int 0x80
fail:
    mov eax, 1
    mov ebx, 3
    int 0x80
.data
path: .asciz "/dev/loop0"
.bss
buf: .space 256
