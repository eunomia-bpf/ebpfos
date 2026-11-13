# A 64-bit LOOP_CTL_GET_FREE on /dev/loop-control: loop_control_ioctl ->
# loop_control_get_free -> loop_add, all direct calls on the 64-bit path.
.intel_syntax noprefix
.global _start
.text
_start:
    mov rax, 2          /* open */
    lea rdi, [rip+path]
    mov rsi, 0          /* O_RDONLY */
    syscall
    test rax, rax
    js fail
    mov rdi, rax
    mov rax, 16         /* ioctl */
    mov rsi, 0x4C82     /* LOOP_CTL_GET_FREE */
    xor rdx, rdx
    syscall
    mov rdi, rax        /* exit with the ioctl's own result */
    mov rax, 60
    syscall
fail:
    mov rdi, 3
    mov rax, 60
    syscall
.data
path: .asciz "/dev/loop-control"
