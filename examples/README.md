# Machine submissions

Each file contains the entire [C1](../native/compact/README.md) code span. An independent caller supplies the intended operation. Here x, y and cap denote unsigned RCX, RDX and R8. The output word is private. Evaluate these rules using unbounded mathematical integers. On any failure leave the output untouched.

| File | Intended behavior |
|---|---|
| [sum_cap.bin](sum_cap.bin) | Add x and y. Return 33 for overflow, then 37 if the sum exceeds cap, else store the sum. |
| [check_first.bin](check_first.bin) | Return 37 if x exceeds cap. Otherwise increment x, returning 33 if the result does not fit. The cap applies to the input. |
| [step4096.bin](step4096.bin) | Add 4096 to x, returning 33 on overflow. |
| [wrong_boundary.bin](wrong_boundary.bin) | Negative control for sum_cap. Incorrectly rejects equality at the cap. |
| [wrong_priority.bin](wrong_priority.bin) | Negative control for sum_cap. Incorrectly tests x against cap before testing overflow. |

The two negative controls pass structural checking. Never use their admission as a correctness signal. For x = 2⁶⁴−1, y = 1, cap = 0 the last file returns 37 where the contract requires 33. Testing only successful outputs misses the defect.
