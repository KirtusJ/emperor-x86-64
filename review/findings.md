# Experimental decision

Retain C1 as an optional acceptance profile for conventional or machine-produced AMD64 spans. Keep emission open to existing assemblers. Retain strict error priority in the declared examples. Do not promote C1 to the default, deploy it as a sandbox or expand its memory model on this evidence.

The [commission and questions](README.md) predate the candidate. This focused ACR examines inspectable code and repeatable measurements. The authors supplied both candidates and proposed objections. Agreement among them carries no evidentiary weight.

## Findings

| Question | Disposition | Evidence and boundary |
|---|---|---|
| Does abandoning readable text itself reduce native code size? | REFUTED_IN_SCOPE | The original binary input already discarded text. Ordinary assembly emitted the exact candidate bytes. |
| Can changed instruction and exit rules save bytes? | SUPPORTED_IN_SCOPE | [Measured spans and objects](../bench/README.md) saved 15 bytes each for copy and increment relative to prior Emperor. Credit stayed at 43 bytes. Conventional assembly matched or beat the two candidates. |
| Do these changes improve speed? | UNRESOLVED | There was no consistent win across the paired samples on one CPU. Identical copies at different addresses had different medians. This observation sets no universal noise floor. |
| Does the checker reject the selected structural faults? | SUPPORTED_IN_SCOPE | [Differential checks](../tests/c1.py) agreed on 157,302 cases at both page edges, including an otherwise valid branch redirected to a different failure stub. This is a count of program cases, including repeated bytes. It is unrelated to the size of the runtime input domain. |
| Does structural admission identify the requested calculation? | NOT_IDENTIFIED_IN_SCOPE | The [three capped sums](../examples/README.md) all pass admission and disagree on observable results. |
| Can a caller obtain a distinguishing input? | SUPPORTED_IN_SCOPE | [Machine feedback](../tools/README.md) found both planted errors. Both witnesses replayed with independent integer arithmetic. Six intended spans passed in the decoded model. |
| Will a model author correct code more often, with lower cost? | UNRESOLVED | The handoffs involved different prompts and opportunities for correction. There is no controlled authoring comparison. |

## What separated the candidates

**Grounding and alternatives.** [NASM](https://www.nasm.us/doc/nasm13.html#section-13.2.1) already shortens eligible constant loads. [GNU as](https://sourceware.org/binutils/docs/as/i386_002dMnemonics.html) makes encoding choices available to the producer. [AsmJit](https://asmjit.com/doc/classasmjit_1_1x86_1_1Assembler.html) offers optional strict validation before emission. [LLVM MC](https://llvm.org/docs/CommandGuide/llvm-mc.html) supports inspecting instruction encodings. A machine author should be able to use those capabilities and then submit the actual bytes. C1 narrows admissible behavior across instructions. It does not compete on general instruction coverage, symbols, relaxation or linking.

**Construction.** The density proposal dropped unreferenced exits, shortened constants and removed gratuitous result moves. The unrestricted 14-byte increment clears EAX early, uses INC with a zero test, and writes AL on failure. It depends on preserving all other status bits along the way. The 18-byte candidate keeps each failure status self-contained and uses a common carry rule. We kept the four-byte cost visible. Page-sized steps use register arithmetic. The copy entry requires no flag initialization on entry.

**Challenge.** One objection was that a caller could silently trust an external profile tag. We kept explicit selection and checked the entire byte span under the chosen grammar, including every referenced destination. The selection still belongs to a trusted caller. Another objection was that two checks by pathname could inspect different bytes. Re-reading a file did not exclude replacement followed by restoration. The revised tool reads one immutable snapshot, passes it by length to the checker and disassembles that same object. A test replaces the source path between checks. This gives no guarantee about a later executable mapping.

**Competing interpretation.** Allowing any applicable error can admit more reordered guards. That is sensible only for a caller that really treats the failures as interchangeable. An application that retries a limit rejection and treats overflow as an invariant violation observes a different decision. The machine response therefore reports the weaker comparison separately. An early attempt to demonstrate this error changed operand width and failed admission. A second proposal used a different ABI and a signed branch. Restating the complete interface produced the [admissible priority control](../examples/wrong_priority.bin). The positive and adverse files are retained together.

## Two very different error frequencies

Write N = 2⁶⁴. Assume independent uniform x, y, cap in 0 through N−1 **only for this calculation**. The strict operation tests overflow first, then x + y > cap. It stores the sum only if both pass.

* The priority control adds x > cap before the overflow test. If the sum fits and x > cap, the sum also exceeds cap. All successes and stored words therefore agree. The statuses disagree precisely when x + y ≥ N and cap < x. For a fixed x there are x choices for y and x choices for cap. The mismatch count is Σ x² = (N−1)N(2N−1)/6 out of N³, close to one third. The input (N−1, 1, 0) gives 37 in place of 33.
* The boundary control rejects equality. It differs exactly when x + y = cap. For each cap there are cap + 1 pairs. The count is N(N+1)/2 out of N³, a fraction near 2⁻⁶⁵. A single directed input (0, 0, 0) exposes it.

The [integer replay](../tests/intent_check.py) exhausts both counts at widths one through six. At 64 bits it compares 512 boundary triples on each of three decoded functions and replays the actual solver witnesses. The formulas describe neither real workloads nor an exhaustive 64-bit run.

## Trust and remaining work

[Native Client](https://research.google/pubs/native-client-a-sandbox-for-portable-untrusted-x86-native-code/) and [RockSalt](https://jtristan.github.io/papers/pldi12.pdf) are precedents for validating constrained native code. RockSalt also illustrates the stronger obligation of proving a checker against a processor model. [Rattle](https://github.com/anthropics/rattle) includes a formal processor model and a verified compiler example. [Alive2](https://github.com/AliveToolkit/alive2) illustrates translation validation for LLVM. Their guarantees do not transfer here. We have an assembly checker, an independently organized test decoder and an offline specification comparison. None establishes that every accepted program has the claimed hardware behavior.

The most useful next evidence would compare the same predeclared set of application operations across producers, with unseen intent tests, validator cost, repair attempts, bytes after linking and paired measurements on more than one processor. Keep rejection and successful correction as separate outcomes. A broader instruction set or an extra encoding layer would require its own justification.

### AI acknowledgements

Claude Fable proposed the density changes and challenged the value of a new profile. The OpenAI API peer examined destination obligations and the identity of the artifact checked. Gemini Neon supplied two capped-sum cases and challenged fault priority. Codex contributed the bounded target-distance method, implementation and replay. The review combined these proposals without a deciding vote. The baseline retains the objections as well as the working examples.
