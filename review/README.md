# Preliminary design review

**Decision.** Which changes to native Emperor merit a further experiment for machine authors? Keep the inherited tool as a control. A shorter text file, a smaller code section, a smaller final artifact, fewer cycles and a more reliable author are five separate claims.

The owner directly commissioned this focused adversarial claim review under ACR Core 1.0. The scope is small native integer functions. The procedure covers grounding, a faithful case, challenge selection, construction, checking and release. Contributions from the harnesses are proposals. No vote establishes a result.

[Findings and remaining uncertainties](findings.md) · [Reproduction](../native/x64/verification.md)

## Questions fixed before construction

1. Can private entries take fewer bytes while preserving the selected status, output and no-write-on-error contract? Compare exact streams with the old grammar and a competent conventional assembler. Include a case with no savings.
2. Can the final bytes enforce exact failure destinations with no unused exits? Challenge a valid-looking branch that lands on the wrong status, malformed lengths and incorrect register reads.
3. Can a machine obtain a usable distinguishing input when accepted bytes implement the wrong function? Check a separate, fixed intent and replay a wrong candidate as data. Never execute a model submission.
4. Does shorter code improve performance? Keep measurements separate from structural claims. Hold the call boundary fixed and include contrary results.

## Initial grounding

The [inherited contract](../native/x64/contract.md) charges eighteen bytes for three private exits even for a copy. Its optional text spelling disappears when assembled. [NASM](https://www.nasm.us/doc/nasm13.html#section-13.2.1) already selects short constant moves. [GNU as](https://sourceware.org/binutils/docs/as/i386_002dMnemonics.html) exposes encoding preferences. [LLVM MC](https://llvm.org/docs/CommandGuide/llvm-mc.html) offers encoding inspection. An improvement over an intentionally restrictive baseline alone cannot establish an advantage over these tools.

The [LZ4 branch placement experiment](https://github.com/lz4/lz4/pull/1963) found target-dependent speed changes with increased code size. It motivates recording layout and CPU. Its measurements do not transfer to Emperor.

A first pass will stop at a reproducible design decision. No production, whole-application, sandbox or universal speed claim is in scope.
