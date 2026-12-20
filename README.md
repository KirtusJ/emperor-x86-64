# Emperor x86-64

An experimental, machine-first assembly language for small unsigned functions. The primary program is a bounded sequence of AMD64 instructions. A separate checker reads the final bytes as data. Applications call approved functions with the Windows x64 ABI.

[Byte contract](native/x64/contract.md) · [Binary input](native/x64/README.md) · [Shared words](native/x64/concurrency.md) · [Verification](native/x64/verification.md) · [Design review](review/README.md)

## First check

Build on Windows x64 with LLVM Clang and LLD on PATH. From the repository root run these commands in PowerShell.

```powershell
.\native\x64\build.cmd
.\out\emx.exe check native\x64\examples\credit.bin
.\out\emx.exe wrap credit native\x64\examples\credit.bin out\credit.obj
```

The first command builds the command-line tool from assembly. The next two check a private function and wrap its bytes in a fresh COFF object. They never call the function. Choose a fresh output path on subsequent runs.

## Scope

The baseline supports register arithmetic, bounded failure branches and a single result word. It has no general memory operations, loops, calls or deployment sandbox. An admitted function can give the wrong answer. The caller must supply stable code, valid storage and a contract for the calculation. Treat all profiles as experimental.

## Origin and license

By Kirtus Justus. [MIT license](LICENSE). The baseline extracts the native assembler, checker, example streams and selected tests from [Emperor at 24c37d2](https://github.com/KirtusJ/emperor-lang/tree/24c37d298cac7a88a478e49da116ea81ca6863ca). The portable Core, applications and operating system remain in that project.

### AI acknowledgements

Codex, Claude Fable, Gemini Neon and an OpenAI API session contributed to the design investigation. Their proposals are subject to the same checks as other submissions.
