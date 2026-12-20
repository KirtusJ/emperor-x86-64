"""Offline C1 intent experiment. Never call submitted bytes."""
import argparse
import ctypes as C
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import capstone as cs
from capstone.x86 import X86_OP_IMM, X86_OP_REG
import z3 as z

CHECKER = Path(__file__).resolve().parents[1] / "out/emx-c1.dll"
INTENTS = ("copy", "inc", "sum_cap", "check_first", "step4096", "credit")
X, Y, CAP = z.BitVecs("x y cap", 64)
WIDE = {"eax": "rax", "ecx": "rcx", "edx": "rdx", "r8d": "r8",
        "r10d": "r10", "r11d": "r11"}
LIMIT = 1 << 64


def require(test, reason):
    if not test:
        raise ValueError(reason)


def specification(intent):
    """Mathematical u64 inputs widened before addition. Output matters only on success."""
    x, y, cap = [z.ZeroExt(1, arg) for arg in (X, Y, CAP)]
    if intent == "copy":
        return z.IntVal(0), X
    if intent == "credit":
        return z.If(z.UGT(x, cap), 37, 0), z.Extract(63, 0, z.If(z.UGT(x+y, cap), cap, x+y))
    step = {"inc": 1, "step4096": 4096, "sum_cap": y, "check_first": 1}[intent]
    value = x + step
    over = z.UGE(value, LIMIT)
    status = z.If(over, 33, 0)
    if intent == "sum_cap":
        status = z.If(over, 33, z.If(z.UGT(value, cap), 37, 0))
    if intent == "check_first":
        status = z.If(z.UGT(x, cap), 37, status)
    return status, z.Extract(63, 0, value)


def condition(suffix, flags):
    require(flags is not None, "flags unavailable")
    cf, zf = flags
    return {"b": cf, "ae": z.Not(cf), "e": zf, "ne": z.Not(zf),
            "be": z.Or(cf, zf), "a": z.Not(z.Or(cf, zf))}[suffix]


def lift(code):
    """Lift a checker-approved span. Read actual addresses and return values."""
    decoder = cs.Cs(cs.CS_ARCH_X86, cs.CS_MODE_64)
    decoder.detail = True
    ops = list(decoder.disasm(code, 0))
    require(sum(i.size for i in ops) == len(code), "incomplete disassembly")
    targets = {}
    while len(ops) >= 2 and ops[-2].mnemonic == "mov" and ops[-1].mnemonic == "ret":
        stub = ops[-2]
        dst, src = stub.operands
        require(dst.type == X86_OP_REG and stub.reg_name(dst.reg) == "eax"
                and src.type == X86_OP_IMM and src.imm in (33, 37), "unexpected exit")
        targets[stub.address] = src.imm
        del ops[-2:]
    require(len(ops) >= 3 and [(i.mnemonic, i.op_str) for i in ops[-2:]]
            == [("xor", "eax, eax"), ("ret", "")], "missing return")
    store = ops[-3]
    require(store.mnemonic == "mov" and store.op_str.startswith("qword ptr [r9], ")
            and store.operands[1].type == X86_OP_REG, "unexpected output")
    regs = {"rcx": X, "rdx": Y, "r8": CAP}
    branches, flags = [], None
    for op in ops[:-3]:
        name = op.mnemonic
        if name.startswith("j"):
            dest, = op.operands
            require(dest.type == X86_OP_IMM and dest.imm in targets, "unknown target")
            branches.append((condition(name[1:], flags), targets[dest.imm]))
            flags = None
            continue
        dest, src = op.operands
        require(dest.type == X86_OP_REG, "invalid destination")
        d = op.reg_name(dest.reg)
        if src.type == X86_OP_IMM:
            # MOV r32, imm32 clears bits 63:32. Capstone may return signed literals.
            value = z.BitVecVal(src.imm % (1 << (8 * dest.size)), 64)
        else:
            require(src.type == X86_OP_REG and src.size == 8, "invalid source")
            value = regs[op.reg_name(src.reg)]
        if dest.size == 4:
            require(name == "mov" and src.type == X86_OP_IMM, "unexpected 32-bit form")
            d = WIDE[d]
        require(d in WIDE.values(), "reserved register")
        if name in ("mov", "movabs"):
            regs[d], flags = value, None
        elif name in ("and", "or", "xor"):
            a = regs[d]
            regs[d] = {"and": a & value, "or": a | value, "xor": a ^ value}[name]
            flags = None
        elif name == "add":
            a = regs[d]
            regs[d] = a + value
            flags = z.ULT(regs[d], a), regs[d] == 0
        elif name in ("sub", "cmp"):
            a = regs[d]
            flags = z.ULT(a, value), a == value
            if name == "sub":
                regs[d] = a - value
        elif name.startswith("cmov"):
            regs[d] = z.If(condition(name[4:], flags), value, regs[d])
            flags = None
        else:
            raise ValueError("unsupported instruction " + name)
    status = z.IntVal(0)
    # Nest the earliest guard outermost. A failure skips the sole store.
    for cond, ret in reversed(branches):
        status = z.If(cond, ret, status)
    return status, regs[store.reg_name(store.operands[1].reg)]


def compare(intent, code):
    want, value = specification(intent)
    have, output = lift(code)
    weaker = z.Or((want == 0) != (have == 0), z.And(want == 0, have == 0, value != output))
    solver = z.Solver()
    solver.set(timeout=5000)
    solver.add(z.Or(have != want, weaker))
    result = solver.check()
    if result == z.unknown:
        return {"result": "unknown", "reason": solver.reason_unknown()}
    if result == z.unsat:
        return {"result": "equivalent_in_model"}
    model = solver.model()

    def number(term):
        return model.eval(term, model_completion=True).as_long()

    def describe(status, word):
        n = number(status)
        return {"status": n, "store": None if n else f"{number(word):016x}"}

    witness = {"result": "counterexample",
               "input": {str(v): f"{number(v):016x}" for v in (X, Y, CAP)},
               "expected": describe(want, value), "observed": describe(have, output)}
    solver.reset()
    solver.set(timeout=5000)
    solver.add(weaker)
    witness["ignoring_failure_codes"] = {
        "sat": "different", "unsat": "equivalent_in_model", "unknown": "unknown"
    }[str(solver.check())]
    return witness


@lru_cache(maxsize=1)
def native_checker(path):
    dll = C.WinDLL(str(path))
    check = dll.emx_check_c1
    check.argtypes = (C.c_char_p, C.c_uint32)
    check.restype = C.c_uint32
    return check


def admission(code):
    # Only the trusted checker is loaded. The buffer is length-delimited, and
    # may include NUL bytes. No path to the submission is given to the DLL.
    result = native_checker(CHECKER)(code, len(code))
    require(result in (0, 1), "checker failed")
    return result == 0


def review(intent, path):
    with path.open("rb") as file:
        code = file.read(129)
    note = {"profile": "C1", "intent": intent, "grammar": "rejected"}
    if len(code) > 128:
        return dict(note, result="rejected", reason="more than 128 bytes")
    note.update(length=len(code), sha256=hashlib.sha256(code).hexdigest(), binding="bytes_snapshot")
    if not admission(code):
        return dict(note, result="rejected", reason="structural check")
    note["grammar"] = "accepted"
    try:
        return dict(note, **compare(intent, code))
    except (cs.CsError, z.Z3Exception, ValueError, KeyError) as exc:
        return dict(note, result="unknown", reason=str(exc))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intent", choices=INTENTS)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        response = review(args.intent, args.path)
    except (OSError, AttributeError, ValueError) as exc:
        response = {"profile": "C1", "intent": args.intent, "grammar": "unknown",
                    "result": "unknown", "reason": str(exc)}
    print(json.dumps(response, sort_keys=True))
    raise SystemExit({"equivalent_in_model": 0, "counterexample": 1, "rejected": 2,
                      "unknown": 3}[response["result"]])
