# C1 private byte profile

C1 accepts a contiguous 6–128 byte AMD64 function, entered at byte zero. Supply the byte length separately. There is no header, relocation, text stage or intermediate execution format. This experiment keeps the [private Windows x64 call boundary](../x64/contract.md#call-boundary) and changes the body and exit encodings. It has no shared word mode.

```powershell
.\native\x64\build.cmd
.\out\emx.exe --c1 check examples\sum_cap.bin
.\out\emx.exe --c1 wrap capped examples\sum_cap.bin out\capped.obj
```

The CLI returns 0 on acceptance, 1 for a rejected program and 2 for usage or I/O failures. The input reader itself is bounded to 16 KiB. A file larger than that can fail at the reader. Wrapping requires a fresh destination. The deterministic COFF object has 60 bytes before the code and 22 after it. The object does not encode profile or intent. Neither command calls the function. C1 currently has no textual assembler, library, stream or package mode.

## Registers and effects

The inputs are RCX, RDX and R8. They hold unsigned 64-bit values. RAX, R10 and R11 have no entry value. These six registers form the entire data set. R9 must point to a private, aligned, writable 64-bit word disjoint from the stack and code. The caller must maintain that ownership and the identity of the checked code until return. Follow the Windows x64 ABI, including home space and return address.

A success stores one word and returns status 0 in EAX. The first taken failure branch exits without storing. Unsigned overflow and borrow return 33. An explicit comparison rejection returns 37. Failure leaves any prior word in place. Faults, timing, speculative effects and a caller entering in the middle are outside this contract.

## Encoding

Hexadecimal bytes below use Intel operand order. A body is zero or more units from the table followed by the exact suffix. All constants are little endian. For register pairs use ModRM with mod=3. The REX byte is 48 plus 4 if the reg field names a high register and 1 if r/m names a high register. No extra prefixes. A source must be initialized. Every data destination except a plain move also requires an initialized value, including XOR with itself and both choices of CMOV.

| Operation | Bytes and operands | Required next instruction |
|---|---|---|
| Load a value below 2³² | B8+rd and four bytes, prefixed by 41 only for high registers. The 32-bit write zero extends. | None |
| Load a value at least 2³² | 48 or 49, B8+rd and eight bytes. Upper dword must be nonzero. | None |
| Copy | REX 89 ModRM, r/m receives reg | None |
| AND, OR, XOR | REX 21, 09 or 31 then ModRM, r/m receives result | None |
| ADD, SUB | REX 01 or 29 then ModRM, r/m receives result | 72 rel8 to status 33 |
| ADD, SUB by 1 through 127 | 48 or 49, 83, ModRM /0 or /5, one positive signed byte | 72 rel8 to status 33 |
| Compare | REX 39 ModRM, r/m compared to reg | One rejection branch or conditional move |

For B8+rd use the low three bits of the register number. A rejection is 72 through 77 and rel8 to status 37. A conditional move is REX 0F 42 through 47 and register ModRM, **reg receives r/m** if the condition holds. The six conditions in order are unsigned below, at least, equal, unequal, at most and above. Every displacement is relative to the end of its branch. The 128-byte cap makes every legal forward jump fit. A step of 4096 uses a register, as in [step4096.bin](../../examples/step4096.bin).

## Suffix and target check

1. Store the initialized result register to [R9] with 49 or 4D, 89, then ModRM 01 plus eight times its low register index. Append 31 C0 C3.
2. Append B8 21 00 00 00 C3 exactly when a checked ADD or SUB appears.
3. Append B8 25 00 00 00 C3 exactly when a comparison rejection appears.

The [checker](check.s) consumes complete units in order. At a branch it subtracts the displacement byte from the number of bytes left after that branch. Rejection must give 6. Carry must give 6 or 12, with the same value at every carry site. An encoded negative rel8 is at least 128 as an unsigned byte and cannot yield either distance. At success, the distance saved for carry must equal the remaining suffix length after the store and return. Finally the checker matches every required status and demands no bytes left over. This ties each branch to its particular status even when a different valid boundary exists. It counts syntactic references. A referenced guard can be impossible for every input.

The minimum of six remaining bytes covers a three-byte pair with a short branch, a four-byte immediate with its branch and a high 32-bit load. The checker separately checks ten-byte literals, four bytes after a comparison for CMOV, and the exact remaining suffix size before each status read. The exported Windows x64 function `int emx_check_c1(const unsigned char *, uint32_t length)` returns 0 or 1. Its caller must provide a stable readable span for every in-range non-null input. It takes constant auxiliary space and makes a single forward pass.

## Evidence and limits

[tests/c1.py](../../tests/c1.py) generates legal encodings from register tables, resolves absolute targets after parsing and compares the result with the assembly checker at both boundaries of a guarded data page. It includes a redirected carry with both status stubs still referenced, literal widths, byte mutations, undefined inputs, length limits and CLI output checks. Run `python -B -O tests/c1.py` after building. Use a disposable process for this test because an out-of-range read can terminate it.

C1 and the inherited private profile overlap. Both admit [credit.bin](../x64/examples/credit.bin). C1 rejects an unused failure suffix or a small MOVABS even when legal under the old profile. Always select the profile before checking. No automatic fallback occurs. Admission alone gives no application-level approval.
