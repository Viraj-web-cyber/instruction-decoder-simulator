"""
Instruction Decoder & Control Signal Generator - toy 16-bit processor
Run:  python decoder_sim.py
Outputs: console report, control_table.csv, test_results.csv

Instruction formats (16 bit)
  R-type : [15:12]=opcode [11:9]=rd  [8:6]=rs1 [5:3]=rs2 [2:0]=000
  I-type : [15:12]=opcode [11:9]=rd  [8:6]=rs1 [5:0]=imm6 (signed)
  S-type : [15:12]=opcode [11:9]=rs2(data) [8:6]=rs1(base) [5:0]=imm6   (SW)
  B-type : [15:12]=opcode [11:9]=rs1 [8:6]=rs2 [5:0]=offset6 (signed)   (BEQ/BNE)
  J-type : [15:12]=opcode [11:0]=addr12                                 (JMP)
"""
import csv
from dataclasses import dataclass, asdict

# ---------------------------------------------------------------- ISA
OPCODES = {            # mnemonic: (opcode, format)
    "ADD":  (0x0, "R"), "SUB": (0x1, "R"), "AND": (0x2, "R"),
    "OR":   (0x3, "R"), "XOR": (0x4, "R"),
    "ADDI": (0x5, "I"), "LW":  (0x6, "I"), "SW":  (0x7, "S"),
    "BEQ":  (0x8, "B"), "BNE": (0x9, "B"), "JMP": (0xA, "J"),
    "LDI":  (0xB, "I"), "NOP": (0xE, "N"), "HALT": (0xF, "N"),
}
OP_TO_MNEM = {v[0]: k for k, v in OPCODES.items()}

# ALU operation codes (3-bit ALUOp bus)
ALU = {"ADD": 0, "SUB": 1, "AND": 2, "OR": 3, "XOR": 4, "PASSB": 5}

@dataclass
class Control:
    RegWrite: int = 0
    ALUSrc:   int = 0   # 0 = register rs2, 1 = immediate
    ALUOp:    int = 0   # 3 bit
    MemRead:  int = 0
    MemWrite: int = 0
    MemToReg: int = 0   # 1 = write memory data to register
    Branch:   int = 0   # BEQ
    BranchNE: int = 0   # BNE
    Jump:     int = 0
    Halt:     int = 0
    Illegal:  int = 0

# ------------------------------------------------- control-signal table (ROM)
CONTROL_TABLE = {
    #            RegW ALUSrc ALUOp          MemR MemW M2R Br BrNE Jmp Halt
    "ADD":  Control(1, 0, ALU["ADD"],   0, 0, 0, 0, 0, 0, 0),
    "SUB":  Control(1, 0, ALU["SUB"],   0, 0, 0, 0, 0, 0, 0),
    "AND":  Control(1, 0, ALU["AND"],   0, 0, 0, 0, 0, 0, 0),
    "OR":   Control(1, 0, ALU["OR"],    0, 0, 0, 0, 0, 0, 0),
    "XOR":  Control(1, 0, ALU["XOR"],   0, 0, 0, 0, 0, 0, 0),
    "ADDI": Control(1, 1, ALU["ADD"],   0, 0, 0, 0, 0, 0, 0),
    "LW":   Control(1, 1, ALU["ADD"],   1, 0, 1, 0, 0, 0, 0),
    "SW":   Control(0, 1, ALU["ADD"],   0, 1, 0, 0, 0, 0, 0),
    "BEQ":  Control(0, 0, ALU["SUB"],   0, 0, 0, 1, 0, 0, 0),
    "BNE":  Control(0, 0, ALU["SUB"],   0, 0, 0, 0, 1, 0, 0),
    "JMP":  Control(0, 0, ALU["ADD"],   0, 0, 0, 0, 0, 1, 0),
    "LDI":  Control(1, 1, ALU["PASSB"], 0, 0, 0, 0, 0, 0, 0),
    "NOP":  Control(),
    "HALT": Control(Halt=1),
}

def sext(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

# ------------------------------------------------------------- assembler
def reg(tok):
    t = tok.strip().upper().rstrip(",")
    assert t.startswith("R") and 0 <= int(t[1:]) <= 7, f"bad register {tok}"
    return int(t[1:])

def assemble(line):
    parts = line.replace(",", " ").split()
    m = parts[0].upper()
    op, fmt = OPCODES[m]
    a = parts[1:]
    if fmt == "R":
        return (op << 12) | (reg(a[0]) << 9) | (reg(a[1]) << 6) | (reg(a[2]) << 3)
    if fmt in ("I", "S", "B"):
        if m == "LDI":
            return (op << 12) | (reg(a[0]) << 9) | (int(a[1], 0) & 0x3F)
        return (op << 12) | (reg(a[0]) << 9) | (reg(a[1]) << 6) | (int(a[2], 0) & 0x3F)
    if fmt == "J":
        return (op << 12) | (int(a[0], 0) & 0xFFF)
    return op << 12

# --------------------------------------------------------------- decoder
def decode(word):
    """Return (mnemonic, fields dict, Control)."""
    op = (word >> 12) & 0xF
    if op not in OP_TO_MNEM:
        return "ILLEGAL", {"opcode": op}, Control(Illegal=1)
    m = OP_TO_MNEM[op]
    fmt = OPCODES[m][1]
    f = {"opcode": op}
    if fmt == "R":
        f.update(rd=(word >> 9) & 7, rs1=(word >> 6) & 7, rs2=(word >> 3) & 7)
    elif fmt == "I":
        f.update(rd=(word >> 9) & 7, rs1=(word >> 6) & 7, imm=sext(word & 0x3F, 6))
        if m == "LDI":
            f.pop("rs1")
    elif fmt == "S":
        f.update(rs2=(word >> 9) & 7, rs1=(word >> 6) & 7, imm=sext(word & 0x3F, 6))
    elif fmt == "B":
        f.update(rs1=(word >> 9) & 7, rs2=(word >> 6) & 7, offset=sext(word & 0x3F, 6))
    elif fmt == "J":
        f.update(addr=word & 0xFFF)
    return m, f, CONTROL_TABLE[m]

# ---------------------------------------------------------- test cases
# (assembly, expected mnemonic, expected control dict subset)
TESTS = [
    ("ADD R1, R2, R3",  "ADD",  dict(RegWrite=1, ALUSrc=0, ALUOp=0)),
    ("SUB R1, R2, R3",  "SUB",  dict(RegWrite=1, ALUOp=1)),
    ("AND R4, R5, R6",  "AND",  dict(RegWrite=1, ALUOp=2)),
    ("OR R4, R5, R6",   "OR",   dict(RegWrite=1, ALUOp=3)),
    ("XOR R7, R0, R1",  "XOR",  dict(RegWrite=1, ALUOp=4)),
    ("ADDI R1, R1, -1", "ADDI", dict(RegWrite=1, ALUSrc=1, ALUOp=0)),
    ("LW R2, R3, 4",    "LW",   dict(RegWrite=1, ALUSrc=1, MemRead=1, MemToReg=1)),
    ("SW R2, R3, 4",    "SW",   dict(RegWrite=0, ALUSrc=1, MemWrite=1)),
    ("BEQ R1, R2, 3",   "BEQ",  dict(Branch=1, RegWrite=0, ALUOp=1)),
    ("BNE R1, R2, -2",  "BNE",  dict(BranchNE=1, RegWrite=0, ALUOp=1)),
    ("JMP 0x100",       "JMP",  dict(Jump=1, RegWrite=0)),
    ("LDI R5, 31",      "LDI",  dict(RegWrite=1, ALUSrc=1, ALUOp=5)),
    ("NOP",             "NOP",  dict(RegWrite=0, MemWrite=0, Jump=0)),
    ("HALT",            "HALT", dict(Halt=1)),
]

def run_tests():
    rows, passed = [], 0
    for asm, exp_m, exp_c in TESTS:
        w = assemble(asm)
        m, f, c = decode(w)
        cd = asdict(c)
        ok = (m == exp_m) and all(cd[k] == v for k, v in exp_c.items())
        passed += ok
        rows.append(dict(asm=asm, hex=f"0x{w:04X}", bin=f"{w:016b}", decoded=m,
                         fields=f, result="PASS" if ok else "FAIL", **cd))
    # illegal-opcode tests (opcodes 0xC, 0xD unused)
    for w in (0xC000, 0xD123):
        m, f, c = decode(w)
        ok = m == "ILLEGAL" and c.Illegal == 1 and c.RegWrite == 0 and c.MemWrite == 0
        passed += ok
        rows.append(dict(asm="<undefined>", hex=f"0x{w:04X}", bin=f"{w:016b}",
                         decoded=m, fields=f, result="PASS" if ok else "FAIL", **asdict(c)))
    return rows, passed, len(rows)

# ------------------------------------------------ functional/perf analysis
PROGRAM = """LDI R1, 5
LDI R2, 0
ADD R2, R2, R1
ADDI R1, R1, -1
BNE R1, R0, -3
SW R2, R0, 0
LW R3, R0, 0
HALT"""

def switching_activity(prog):
    """Count control-line toggles between consecutive instructions
    (proxy for dynamic power on the control bus - relevant for low-power MCU design)."""
    keys = list(asdict(Control()).keys())
    prev, toggles = None, {k: 0 for k in keys}
    for line in prog.splitlines():
        _, _, c = decode(assemble(line))
        cur = asdict(c)
        if prev:
            for k in keys:
                bits = 3 if k == "ALUOp" else 1
                toggles[k] += bin((cur[k] ^ prev[k]) & ((1 << bits) - 1)).count("1")
        prev = cur
    return toggles

def main():
    # control table export
    with open("control_table.csv", "w", newline="") as fh:
        keys = ["Mnemonic", "Opcode"] + list(asdict(Control()).keys())
        wr = csv.writer(fh); wr.writerow(keys)
        for m, c in CONTROL_TABLE.items():
            wr.writerow([m, f"{OPCODES[m][0]:04b}"] + list(asdict(c).values()))

    rows, passed, total = run_tests()
    hdr = ["RegWrite","ALUSrc","ALUOp","MemRead","MemWrite","MemToReg","Branch","BranchNE","Jump","Halt","Illegal"]
    print(f"{'ASM':<17}{'HEX':<8}{'BINARY':<18}{'DEC':<8}" + " ".join(h[:6].ljust(6) for h in hdr) + " RES")
    for r in rows:
        print(f"{r['asm']:<17}{r['hex']:<8}{r['bin']:<18}{r['decoded']:<8}" +
              " ".join(str(r[h]).ljust(6) for h in hdr) + f" {r['result']}")
    print(f"\nFunctional result: {passed}/{total} tests passed")

    with open("test_results.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["asm","hex","binary","decoded","result"] + hdr)
        for r in rows:
            wr.writerow([r["asm"], r["hex"], r["bin"], r["decoded"], r["result"]] + [r[h] for h in hdr])

    print("\nSample program decode trace:")
    for pc, line in enumerate(PROGRAM.splitlines()):
        w = assemble(line); m, f, c = decode(w)
        print(f"  PC={pc}  0x{w:04X}  {line:<16} -> {f}")
    print("\nControl-line toggles over sample program:", switching_activity(PROGRAM))
    assert passed == total

if __name__ == "__main__":
    main()
