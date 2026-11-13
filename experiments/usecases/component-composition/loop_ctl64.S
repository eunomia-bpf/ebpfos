# LOOP_CTL_ADD on /dev/loop-control: loop_control_ioctl -> loop_add(parm),
# a direct call, on the 64-bit path this kernel can exec.
#
# LOOP_CTL_GET_FREE was the first choice and is wrong for this purpose: the
# image creates CONFIG_BLK_DEV_LOOP_MIN_COUNT=8 devices at boot, and
# loop_control_get_free() returns the first unbound one without calling
# loop_add at all. Measured in agent-loopadd2-boot-20261113: the helper
# succeeded ("free index 1", rc 0) and loop_add was never entered.
# LOOP_CTL_ADD calls loop_add(parm) unconditionally.
#
# The requested index is above the boot pool, so a new device is allocated
# rather than looked up. Prints its own outcome and exits with the failure's
# errno, so a reader can tell which stage failed.
.intel_syntax noprefix
.global _start
.text
_start:
    mov rax, 2                  /* open */
    lea rdi, [rip+path]
    mov rsi, 0                  /* O_RDONLY */
    syscall
    test rax, rax
    js open_failed
    mov rdi, rax
    mov rax, 16                 /* ioctl */
    mov rsi, 0x4C80             /* LOOP_CTL_ADD */
    mov rdx, 32                 /* an index past the boot pool of 8 */
    syscall
    test rax, rax
    js ioctl_failed
    lea rdi, [rip+okmsg]
    mov rsi, rax
    call print_num
    xor rdi, rdi
    jmp exit_with
ioctl_failed:
    neg rax
    push rax
    lea rdi, [rip+errmsg]
    mov rsi, rax
    call print_num
    pop rdi
    jmp exit_with
open_failed:
    neg rax
    push rax
    lea rdi, [rip+openmsg]
    mov rsi, rax
    call print_num
    pop rdi
    jmp exit_with
print_num:                      /* rdi = message, rsi = value */
    mov r8, rdi
0:  cmp byte ptr [r8], 0
    je 1f
    mov rax, 1                  /* write */
    mov rdi, 1
    mov rdx, 1
    push rsi
    mov rsi, r8
    syscall
    pop rsi
    inc r8
    jmp 0b
1:  lea r9, [rip+buf+31]
    mov byte ptr [r9], 0
    mov rax, rsi
    mov r10, 10
2:  xor rdx, rdx
    div r10
    add dl, '0'
    dec r9
    mov [r9], dl
    test rax, rax
    jne 2b
    lea rdx, [rip+buf+31]
    sub rdx, r9
    mov rax, 1
    mov rdi, 1
    mov rsi, r9
    syscall
    mov rax, 1
    mov rdi, 1
    lea rsi, [rip+nl]
    mov rdx, 1
    syscall
    ret
exit_with:
    mov rax, 60
    syscall
.data
path:   .asciz "/dev/loop-control"
okmsg:  .asciz "loop-ctl added index "
errmsg: .asciz "loop-ctl ioctl errno "
openmsg:.asciz "loop-ctl open errno "
nl:     .byte 10
buf:    .space 32
