# Checking an intended operation

The caller chooses a fixed operation before examining a candidate. The producer controls only the proposed bytes. The optional [intent checker](intent.py) reports structural acceptance, modeled behavior and a counterexample when it finds one. It never executes the candidate. It cannot decide whether the caller chose an appropriate operation.

## Use

Build the native checker from this checkout in a trusted environment. On 64-bit Windows, use CPython with [Capstone](https://www.capstone-engine.org/lang_python.html) and [Z3](https://microsoft.github.io/z3guide/docs/theories/Bitvectors/). These dependencies belong to the offline experiment. The native CLI uses neither.

```powershell
.\native\x64\build.cmd
python -m pip install -r tools/requirements.txt
python -B -O tools/intent.py sum_cap examples/sum_cap.bin
python -B -O tools/intent.py sum_cap examples/wrong_priority.bin
```

The second intent command deliberately exits with code 1. Repeating a call can produce a different valid witness. The fixed operations use unsigned inputs x, y, cap in RCX, RDX, R8. Test rules in order using mathematical integers, with M = 2⁶⁴−1. Success stores the specified word and returns 0. Failure performs no store.

| Intent | First failing rule | Success word |
|---|---|---|
| copy | None | x |
| inc | x = M gives 33 | x + 1 |
| step4096 | x + 4096 > M gives 33 | x + 4096 |
| sum_cap | x + y > M gives 33, then x + y > cap gives 37 | x + y |
| check_first | x > cap gives 37, then x = M gives 33 | x + 1 |
| credit | x > cap gives 37 | min(x + y, cap) |

## Response

One JSON object is written on a handled review. A consumer must reject missing, malformed or contradictory responses, unexpected exits, mismatched digest, profile or intent, and any result other than its explicitly required verdict. Invalid command syntax, unavailable dependencies or a process failure can prevent JSON output.

| Exit | result | Meaning |
|---|---|---|
| 0 | equivalent_in_model | The solver found the mismatch formula unsatisfiable for this snapshot under the stated model. |
| 1 | counterexample | The response contains an input and both effects. |
| 2 | rejected | Length or structural rejection. The semantic check was skipped. |
| 3 | unknown | No conclusion. This includes a solver timeout on the required query. |

For an admitted span the object includes `profile` (C1), `intent`, `grammar` (accepted), `binding` (bytes_snapshot), `length` and `sha256`. For a counterexample, `input` carries x, y and cap as 16-digit hexadecimal strings. Both `expected` and `observed` contain a decimal status and either a 16-digit hexadecimal store or null for no store. Observed means computed from decoded instructions. Hex strings avoid roundoff in JSON clients. The optional `ignoring_failure_codes` field reruns a weaker query for diagnosis. It cannot change the required verdict.

## Model and trust boundary

The reader takes at most 129 bytes and rejects oversized input. The in-process assembly checker in out/emx-c1.dll receives the immutable bytes with an explicit length. The same Python object supplies the digest and the independent disassembly. No second file lookup connects the two checks. The snapshot may differ from a concurrently changing source or a later deployed artifact. A digest alone supplies no authenticity or execution authority.

The lifter reads the addresses and values of status stubs from the instructions. It constructs 64-bit register expressions on the success path and nests branch decisions with the earliest outermost. The reference widens operands to 65 bits before addition. The query asks for an input where the status differs, the presence of a store differs or the two successful words differ. Each solver call has a five-second timeout. A failure with a stale prior word is distinct from successfully storing that same word.

The argument depends on the C1 checker enforcing the [specified shape](../native/compact/README.md), in particular the single terminal store. It also assumes the integrity of the process, DLL, decoder, modeled instructions, reference specification and solver. A checker bug could invalidate the lifting assumptions or terminate the process. The model excludes timing, alignment faults, exceptions, concurrent storage and every execution environment outside the caller obligations. It proves no theorem about the checker implementation. This is an offline research tool.

[Tests](../tests/intent_check.py) exercise all six contracts and both adverse files, compare solver inputs to unbounded integer arithmetic, force an unknown, change a source path after admission, and check all six comparison predicates in both uses. [Review findings](../review/findings.md) explain why equality and fault order deserve separate tests.
