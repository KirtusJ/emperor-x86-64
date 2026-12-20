# Experimental C1. Windows x64, int emx_check_c1(bytes in RCX, uint32 length in EDX).
# Only this length and the bytes are authoritative. There is no producer table.
# EDX is always the number of bytes left at RCX. R8D is the defined set.
# R9D is the distance from the carry target to the end (0 unseen, 6 or 12).
# R10D is 0 or 1 according to whether a rejection branch has appeared.
.intel_syntax noprefix
.text
.equ C1_ARGS, (1<<1)|(1<<2)|(1<<8)
.equ C1_SET, C1_ARGS|1|(1<<10)|(1<<11)

# Extract reg (EAX) and r/m (R11D). Caller already checked available bytes.
.macro pair prefix, offset
    movzx eax,byte ptr [rcx+\prefix]
    mov r11d,eax
    and r11d,0xfa
    cmp r11d,0x48
    jne .Lno
    movzx r11d,byte ptr [rcx+\offset]
    cmp r11d,0xc0
    jb .Lno
    and eax,1
    and r11d,7
    lea r11d,[r11+rax*8]
    movzx eax,byte ptr [rcx+\offset]
    shr eax,3
    and eax,7
    test byte ptr [rcx+\prefix],4
    jz 1f
    or eax,8
1:
    bt r8d,eax
    jnc .Lno
.endm

.globl emx_check_c1
emx_check_c1:
    test rcx,rcx
    jz .Lno
    cmp edx,128
    ja .Lno
    mov r8d,C1_ARGS
    xor r9d,r9d
    xor r10d,r10d
.Lunit:
    # Every possible continuation includes a six-byte success exit.
    cmp edx,6
    jb .Lno
    movzx eax,byte ptr [rcx]
    cmp al,0x41
    je .Lhigh32
    sub eax,0xb8
    cmp eax,7
    jbe .Llow32
    movzx eax,byte ptr [rcx+1]
    sub eax,0xb8
    cmp eax,7
    jbe .Lwide
    cmp byte ptr [rcx+1],0x83
    je .Limm
    cmp byte ptr [rcx+1],0x89
    jne .Lregister
    cmp byte ptr [rcx+2],0xc0
    jb .Lsuccess
.Lregister:
    pair 0,2
    movzx eax,byte ptr [rcx+1]
    add rcx,3
    sub edx,3
    cmp al,0x89
    je .Lassign
    bt r8d,r11d
    jnc .Lno
    cmp al,0x21
    je .Lunit
    cmp al,0x09
    je .Lunit
    cmp al,0x31
    je .Lunit
    cmp al,0x01
    je .Lcarry
    cmp al,0x29
    je .Lcarry
    cmp al,0x39
    jne .Lno
    # At least three bytes remain after CMP.
    movzx eax,byte ptr [rcx]
    sub eax,0x72
    cmp eax,5
    ja .Lselect
    movzx eax,byte ptr [rcx+1]
    sub edx,2
    add rcx,2
    sub eax,edx
    cmp eax,-6
    jne .Lno
    mov r10d,1
    jmp .Lunit
.Lselect:
    cmp edx,4
    jb .Lno
    cmp byte ptr [rcx+1],0x0f
    jne .Lno
    movzx eax,byte ptr [rcx+2]
    sub eax,0x42
    cmp eax,5
    ja .Lno
    pair 0,3
    bt r8d,r11d
    jnc .Lno
    add rcx,4
    sub edx,4
    jmp .Lunit

.Lhigh32:
    movzx eax,byte ptr [rcx+1]
    sub eax,0xb8
    cmp eax,7
    ja .Lno
    add eax,8
    inc rcx
    dec edx
.Llow32:
    mov r11d,eax
    add rcx,5
    sub edx,5
    jmp .Lassign
.Lwide:
    cmp edx,10
    jb .Lno
    cmp dword ptr [rcx+6],0
    je .Lno
    movzx r11d,byte ptr [rcx]
    sub r11d,0x48
    cmp r11d,1
    ja .Lno
    lea r11d,[rax+r11*8]
    add rcx,10
    sub edx,10
.Lassign:
    mov eax,C1_SET
    bt eax,r11d
    jnc .Lno
    bts r8d,r11d
    jmp .Lunit

.Limm:
    movzx eax,byte ptr [rcx]
    sub eax,0x48
    cmp eax,1
    ja .Lno
    movzx r11d,byte ptr [rcx+2]
    and r11d,0xf8
    cmp r11d,0xc0
    je .Lsmall
    cmp r11d,0xe8
    jne .Lno
.Lsmall:
    movzx r11d,byte ptr [rcx+2]
    and r11d,7
    lea r11d,[r11+rax*8]
    bt r8d,r11d
    jnc .Lno
    cmp byte ptr [rcx+3],1
    jl .Lno                         # signed byte in 1..127
    sub edx,4
    add rcx,4
.Lcarry:
    cmp byte ptr [rcx],0x72
    jne .Lno
    movzx eax,byte ptr [rcx+1]
    add rcx,2
    sub edx,2
    mov r11d,edx
    sub r11d,eax
    cmp r11d,6
    je .Ldistance
    cmp r11d,12
    jne .Lno
.Ldistance:
    test r9d,r9d
    jz .Lfirst
    cmp r9d,r11d
    jne .Lno
.Lfirst:
    mov r9d,r11d
    jmp .Lunit

.Lsuccess:
    # Only [r9], without SIB or displacement, from an initialized register.
    movzx eax,byte ptr [rcx]
    and eax,0xfb
    cmp eax,0x49
    jne .Lno
    movzx eax,byte ptr [rcx+2]
    and eax,0xc7
    cmp eax,1
    jne .Lno
    movzx eax,byte ptr [rcx+2]
    shr eax,3
    test byte ptr [rcx],4
    jz .Lstore
    or eax,8
.Lstore:
    bt r8d,eax
    jnc .Lno
    cmp word ptr [rcx+3],0xc031
    jne .Lno
    cmp byte ptr [rcx+5],0xc3
    jne .Lno
    sub edx,6
    add rcx,6
    test r9d,r9d
    jz .Lreject
    cmp r9d,edx
    jne .Lno
    cmp dword ptr [rcx],0x21b8
    jne .Lno
    cmp word ptr [rcx+4],0xc300
    jne .Lno
    add rcx,6
    sub edx,6
.Lreject:
    test r10d,r10d
    jz .Lend
    cmp edx,6
    jne .Lno
    cmp dword ptr [rcx],0x25b8
    jne .Lno
    cmp word ptr [rcx+4],0xc300
    jne .Lno
    sub edx,6
.Lend:
    test edx,edx
    jnz .Lno
    xor eax,eax
    ret
.Lno:
    mov eax,1
    ret
