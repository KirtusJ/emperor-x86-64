# Emperor x86-64

An experimental, machine-first assembly language for small unsigned functions. The primary program is a bounded sequence of AMD64 instructions. A separate checker reads the final bytes as data. Applications call approved functions with the Windows x64 ABI.

[Byte contract](native/x64/contract.md) · [Binary input](native/x64/README.md) · [Shared words](native/x64/concurrency.md) · [Verification](native/x64/verification.md) · [Review findings](review/findings.md)

## Current experiment

[C1](native/compact/README.md) checks a private byte profile with short constants, direct result stores and exactly the failure exits referenced in the instructions. [Test cases](examples/README.md) include accepted programs with deliberately wrong behavior. The default private and shared contracts remain available for comparison.

[Timing and code size](bench/README.md) cover two operations. Both saved 15 bytes against earlier Emperor functions. Conventional assembly matched the six-byte copy and beat the eighteen-byte increment by four bytes. The timings show no consistent speed advantage.

## First check

Build on Windows x64 with LLVM Clang and LLD on PATH. From the repository root run these commands in PowerShell.

```powershell
.\native\x64\build.cmd
.\out\emx.exe --c1 check examples\sum_cap.bin
.\out\emx.exe check native\x64\examples\credit.bin
.\out\emx.exe wrap credit native\x64\examples\credit.bin out\credit.obj
```

The first command builds the command-line tool from assembly. The remaining commands check a C1 function, check an inherited private function and wrap the latter in a fresh COFF object. They never call the function. Choose a fresh output path on subsequent runs.

## Checking machine submissions

An author can supply raw instructions or use an assembler that emits them. The caller chooses the profile and the required operation. [Offline intent comparison](tools/README.md) uses independent disassembly and bit-vector reasoning to check six fixed operations. Try these commands in a trusted Python environment after the build.

```powershell
python -m pip install -r tools/requirements.txt
python -B -O tools/intent.py sum_cap examples/sum_cap.bin
python -B -O tools/intent.py sum_cap examples/wrong_priority.bin
```

Both functions pass the structural checker. The second command that checks intent returns an error witness and exit code 1. With x = 2⁶⁴−1, y = 1 and cap = 0, that function reports a limit rejection where overflow has priority. The distinction matters to callers that retry only one kind of failure.

## Scope

The baseline supports register arithmetic, bounded failure branches and a single result word. It has no general memory operations, loops, calls or deployment sandbox. An admitted function can give the wrong answer. The caller must supply stable code, valid storage and a contract for the calculation. Treat all profiles as experimental.

## Origin and license

By Kirtus Justus. [MIT license](LICENSE). The baseline extracts the native assembler, checker, example streams and selected tests from [Emperor at 24c37d2](https://github.com/KirtusJ/emperor-lang/tree/24c37d298cac7a88a478e49da116ea81ca6863ca). The portable Core, applications and operating system remain in that project.

### AI acknowledgements

Codex, Claude Fable, Gemini Neon and an OpenAI API session contributed to the design investigation. Their proposals are subject to the same checks as other submissions.
