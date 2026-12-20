# Baseline tools

[Build the Windows command](../../README.md#first-check) once. The tool reads local files and writes only to fresh destinations. Check its exit status before relying on the output.

## Binary input

```powershell
.\out\emx.exe check native\x64\examples\credit.bin
.\out\emx.exe pack out\accounts.dll credit native\x64\examples\credit.bin sum native\x64\examples\sum.bin
.\out\emx.exe verify out\accounts.dll
.\out\emx.exe --shared check native\x64\examples\claim.bin
```

Only the caller selects the [shared profile](concurrency.md). It requires a different word ownership contract. A [library](library.md) contains functions of one profile. The checker cannot tell whether a valid library came from an authorized source.

## Optional text input

```powershell
.\out\emx.exe --raw native\x64\examples\sum.emx out\sum.bin
.\out\emx.exe object sum native\x64\examples\sum.emx out\sum.obj
```

[sum.emx](examples/sum.emx) adds three unsigned integers, branching on carry after each addition. The [assembler](assemble.inc) calculates displacements. The [checker](check.s) reads bytes independently. [The grammar](contract.md) fixes all instruction choices. An assembly spelling offers no size advantage over the same binary.
