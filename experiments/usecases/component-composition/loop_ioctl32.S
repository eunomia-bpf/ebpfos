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
    mov ecx, 0x4C03         /* LOOP_GET_STATUS */
    mov edx, offset buf
    int 0x80
    /* Exit with the ioctl's own result: -ENOTTY/-EINVAL is a visible
     * failure, so a wrong ioctl number cannot read as success. */
    mov ebx, eax
    mov eax, 1              /* exit */
    int 0x80
fail:
    mov eax, 1
    mov ebx, 3
    int 0x80
.data
path: .asciz "/dev/loop0"
.bss
buf: .space 256
