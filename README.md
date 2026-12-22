# Instruction Decoder and Control Signal Generator

A Python simulation of the instruction decode stage of a 16-bit toy CPU. It reads machine instructions, splits them into fields, and prints the control signals each instruction should produce. It also compares a single-cycle and a multi-cycle design to show the effect on speed.

## What it does

- Assembles instructions from `program.asm` (assembly text or raw hex words) into 16-bit machine words
- Decodes the opcode and extracts the register, immediate and address fields, with sign extension
- Generates a 10-bit control-signal vector and the ALU operation for every instruction
- Flags undefined opcodes as `ILLEGAL` and blocks all writes
- Compares single-cycle and multi-cycle execution time and reports the CPI

## Project files

| File | Purpose |
|---|---|
| `decoder.py` | Assembler, decoder, control table and performance model |
| `program.asm` | Input test program (16 instructions) |
| `test_decoder.py` | Unit tests |
| `screenshots/` | Output screenshots |

## How to run

Requires Python 3.

```
python decoder.py program.asm
```

To run the unit tests:

```
python -m unittest -v
```

Expected result: all 3 tests pass.

## Instruction set

The CPU has 8 registers (R0 to R7) and a 4-bit opcode. Opcodes 0xC, 0xD and 0xE are undefined.

| Instruction | Opcode | Format | Control signals that are 1 | ALU operation |
|---|---|---|---|---|
| NOP | 0000 | N | none | none |
| ADD | 0001 | R | RegWrite | ADD |
| SUB | 0010 | R | RegWrite | SUB |
| AND | 0011 | R | RegWrite | AND |
| OR | 0100 | R | RegWrite | OR |
| XOR | 0101 | R | RegWrite | XOR |
| ADDI | 0110 | I | RegWrite, ALUSrc | ADD |
| LW | 0111 | I | RegWrite, ALUSrc, MemRead, MemToReg | ADD |
| SW | 1000 | S | ALUSrc, MemWrite | ADD |
| BEQ | 1001 | B | Branch | SUB |
| BNE | 1010 | B | Branch, BranchNE | SUB |
| JMP | 1011 | J | Jump | none |
| HALT | 1111 | N | Halt | none |

## Instruction formats (16 bit)

| Type | [15:12] | [11:9] | [8:6] | [5:3] | [2:0] |
|---|---|---|---|---|---|
| R | opcode | rd | rs1 | rs2 | 000 |
| I | opcode | rd | rs1 | imm6 (bits 5:0) | |
| S | opcode | rs2 (data) | rs1 (base) | imm6 (bits 5:0) | |
| B | opcode | rs1 | rs2 | offset6 (bits 5:0) | |
| J | opcode | addr12 (bits 11:0) | | | |

Immediates and branch offsets are 6 bits and sign-extended (-32 to +31).

## Control signal order

The 10-bit control vector is printed in this order:

`RegWrite, ALUSrc, MemRead, MemWrite, MemToReg, Branch, BranchNE, Jump, Halt, Illegal`

For example, `LW` gives `1110100000` and `BNE` gives `0000011000`.

## Sample output

![Unit tests](screenshots/01_unit_tests_passing.png)

![Input program](screenshots/02_input_program_asm.png)

![Decode trace and CPI](screenshots/03_decode_trace_and_cpi.png)

## Performance result

For the 16-instruction test program:

| Design | Calculation | Total time |
|---|---|---|
| Single-cycle | 16 instructions x 5 time units | 80 |
| Multi-cycle | 56 cycles x 1 time unit | 56 (CPI = 3.50) |

The multi-cycle design is about 1.43 times faster, because short instructions such as jumps and branches do not wait for the slowest instruction. The cost is a more complex control unit.

## Limitations

- Software model only, with no gate delays, real clock timing or pipeline
- Instructions are decoded but not executed, so there is no register file, ALU or memory model
- Cycle counts are idealised assumptions, not measurements of real hardware

## Possible extensions

- Execute the instructions with a register file, ALU and memory model
- Build the decoder as a circuit in Logisim Evolution or Verilog
- Run the decoder on a microcontroller, with LEDs showing the control signals
