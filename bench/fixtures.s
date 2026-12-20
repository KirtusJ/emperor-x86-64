    .intel_syntax noprefix

    # Each section contains one leaf, with no inter-function padding.
    # Windows x64: x in RCX, output word at R9, status in EAX.
    .section .text$previous_copy,"xr"
    .p2align 6
    .globl previous_copy
previous_copy:
    mov rax, rcx
    mov [r9], rax
    xor eax, eax
    ret
    mov eax, 33
    ret
    mov eax, 37
    ret

    .section .text$candidate_copy,"xr"
    .p2align 6
    .globl candidate_copy
candidate_copy:
    mov [r9], rcx
    xor eax, eax
    ret

    .section .text$hand_copy,"xr"
    .p2align 6
    .globl hand_copy
hand_copy:
    mov [r9], rcx
    xor eax, eax
    ret

    .section .text$previous_inc,"xr"
    .p2align 6
    .globl previous_inc
previous_inc:
    movabs rax, 1
    add rax, rcx
    jc .Lprevious_overflow
    mov [r9], rax
    xor eax, eax
    ret
.Lprevious_overflow:
    mov eax, 33
    ret
    mov eax, 37
    ret

    .section .text$candidate_inc,"xr"
    .p2align 6
    .globl candidate_inc
candidate_inc:
    add rcx, 1
    jc .Lcandidate_overflow
    mov [r9], rcx
    xor eax, eax
    ret
.Lcandidate_overflow:
    mov eax, 33
    ret

    .section .text$hand_inc,"xr"
    .p2align 6
    .globl hand_inc
hand_inc:
    xor eax, eax
    inc rcx
    jz .Lhand_overflow
    mov [r9], rcx
    ret
.Lhand_overflow:
    mov al, 33
    ret
