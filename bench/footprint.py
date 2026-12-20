"""Compare the C1 and inherited profiles, conventional assembly and object overhead."""
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from run import spans

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
BIN = ROOT / "bench/spans"


def text_size(file):
    data = file.read_bytes()
    arch, count = struct.unpack_from("<HH", data)
    if arch != 0x8664 or not count or data[20:28].rstrip(b"\0") != b".text":
        raise ValueError(file)
    return struct.unpack_from("<I", data, 36)[0]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp)/"reference.obj"
        subprocess.run([os.environ.get("CLANG", "clang.exe"), "-target", "x86_64-pc-windows-msvc",
                        "-c", ROOT/"bench/fixtures.s", "-o", obj], check=True)
        actual = list(spans(obj))
        if len(actual) != 6 or len({name for name, _ in actual}) != 6:
            raise ValueError("expected six different assembly sections")
        for key, data in actual:
            if (BIN/(key+".bin")).read_bytes() != data:
                raise ValueError(key)
        print("Six conventional assembly sections match the recorded bytes")
        print("span,bytes,private_obj,c1_obj")
        for file in [*sorted(BIN.glob("*.bin")), ROOT/"native/x64/examples/credit.bin"]:
            data = file.read_bytes()
            result = []
            for mode in ([], ["--c1"]):
                target = Path(tmp)/"leaf.obj"
                r = subprocess.run([OUT/"emx.exe", *mode, "wrap", "leaf", file, target],
                                   capture_output=True)
                if r.returncode == 1 and not target.exists():
                    result.append("-")
                elif r.returncode == 0 and target.read_bytes()[60:-22] == data:
                    result.append(str(target.stat().st_size))
                    target.unlink()
                else:
                    raise ValueError(file, mode, r.returncode, r.stderr)
            print(",".join([file.stem, str(len(data)), *result]))
        for name in ("emx-check.obj", "emx-c1.obj"):
            print(name, ".text", text_size(OUT/name))
        print("Standalone C1 checker DLL", (OUT/"emx-c1.dll").stat().st_size)


if __name__ == "__main__":
    main()
