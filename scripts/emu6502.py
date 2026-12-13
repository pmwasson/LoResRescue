"""A small cycle-counting NMOS 6502 core (documented opcodes only).

Used by frameTime.py to time the game's own code. Memory is a flat 64K
bytearray; reads and writes in $C000-$C0FF go to the io_read / io_write
callbacks (Apple II soft switches). Cycle counts include the extra cycle
for a page crossing on indexed reads and for taken branches (two if the
branch crosses a page). Decimal mode is not emulated: SED raises an error
(the game never uses it).

    cpu = CPU(mem)
    cpu.pc = start
    while ...: cpu.step()       # cpu.cycles counts up
"""

C, Z, I, D, B, U, V, N = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80


class CPU:
    def __init__(self, mem, io_read=None, io_write=None):
        self.mem = mem
        self.a = self.x = self.y = 0
        self.sp = 0xFF
        self.p = U | I
        self.pc = 0
        self.cycles = 0
        self.io_read = io_read or (lambda addr: 0)
        self.io_write = io_write or (lambda addr, v: None)
        self.ops = [None] * 256
        self._build()

    # --- memory -------------------------------------------------------------
    def rd(self, addr):
        if 0xC000 <= addr <= 0xC0FF:
            return self.io_read(addr) & 0xFF
        return self.mem[addr]

    def wr(self, addr, v):
        if 0xC000 <= addr <= 0xC0FF:
            self.io_write(addr, v)
            return
        if addr >= 0xC000:
            return                      # ROM
        self.mem[addr] = v & 0xFF

    def rd16(self, addr):
        return self.rd(addr) | (self.rd((addr + 1) & 0xFFFF) << 8)

    def push(self, v):
        self.mem[0x100 + self.sp] = v & 0xFF
        self.sp = (self.sp - 1) & 0xFF

    def pull(self):
        self.sp = (self.sp + 1) & 0xFF
        return self.mem[0x100 + self.sp]

    # --- flags --------------------------------------------------------------
    def nz(self, v):
        self.p = (self.p & ~(N | Z)) | (v & N) | (0 if v else Z)
        return v

    # --- addressing: return an address (and add page-cross cycles) ----------
    def fetch(self):
        v = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def fetch16(self):
        v = self.mem[self.pc] | (self.mem[(self.pc + 1) & 0xFFFF] << 8)
        self.pc = (self.pc + 2) & 0xFFFF
        return v

    def a_zp(self, cross):  return self.fetch()
    def a_zpx(self, cross): return (self.fetch() + self.x) & 0xFF
    def a_zpy(self, cross): return (self.fetch() + self.y) & 0xFF
    def a_abs(self, cross): return self.fetch16()

    def a_absx(self, cross):
        base = self.fetch16()
        addr = (base + self.x) & 0xFFFF
        if cross and (base ^ addr) & 0xFF00:
            self.cycles += 1
        return addr

    def a_absy(self, cross):
        base = self.fetch16()
        addr = (base + self.y) & 0xFFFF
        if cross and (base ^ addr) & 0xFF00:
            self.cycles += 1
        return addr

    def a_indx(self, cross):
        z = (self.fetch() + self.x) & 0xFF
        return self.mem[z] | (self.mem[(z + 1) & 0xFF] << 8)

    def a_indy(self, cross):
        z = self.fetch()
        base = self.mem[z] | (self.mem[(z + 1) & 0xFF] << 8)
        addr = (base + self.y) & 0xFFFF
        if cross and (base ^ addr) & 0xFF00:
            self.cycles += 1
        return addr

    def a_imm(self, cross):
        addr = self.pc
        self.pc = (self.pc + 1) & 0xFFFF
        return addr

    # --- operations ---------------------------------------------------------
    def adc(self, v):
        if self.p & D:
            raise RuntimeError('decimal mode not emulated')
        r = self.a + v + (self.p & C)
        self.p &= ~(C | V)
        if r > 0xFF:
            self.p |= C
        if (~(self.a ^ v) & (self.a ^ r)) & 0x80:
            self.p |= V
        self.a = self.nz(r & 0xFF)

    def cmp(self, reg, v):
        r = (reg - v) & 0x1FF
        self.p = (self.p & ~C) | (C if reg >= v else 0)
        self.nz(r & 0xFF)

    def branch(self, cond):
        off = self.fetch()
        if cond:
            if off & 0x80:
                off -= 0x100
            new = (self.pc + off) & 0xFFFF
            self.cycles += 2 if (new ^ self.pc) & 0xFF00 else 1
            self.pc = new

    def step(self):
        op = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xFFFF
        f = self.ops[op]
        if f is None:
            raise RuntimeError('unknown opcode $%02X at $%04X' % (op, (self.pc - 1) & 0xFFFF))
        f()

    # --- opcode table -------------------------------------------------------
    def _build(self):
        ops = self.ops
        modes = {'imm': self.a_imm, 'zp': self.a_zp, 'zpx': self.a_zpx, 'zpy': self.a_zpy,
                 'abs': self.a_abs, 'absx': self.a_absx, 'absy': self.a_absy,
                 'indx': self.a_indx, 'indy': self.a_indy}

        def reader(code, mode, cyc, fn):
            am = modes[mode]
            def op():
                self.cycles += cyc
                fn(self.rd(am(True)))
            ops[code] = op

        def writer(code, mode, cyc, fn):
            am = modes[mode]
            def op():
                self.cycles += cyc
                self.wr(am(False), fn())
            ops[code] = op

        def rmw(code, mode, cyc, fn):
            am = modes[mode]
            def op():
                self.cycles += cyc
                addr = am(False)
                self.wr(addr, fn(self.rd(addr)))
            ops[code] = op

        def implied(code, cyc, fn):
            def op():
                self.cycles += cyc
                fn()
            ops[code] = op

        # loads / stores
        def lda(v): self.a = self.nz(v)
        def ldx(v): self.x = self.nz(v)
        def ldy(v): self.y = self.nz(v)
        for code, mode, cyc in ((0xA9, 'imm', 2), (0xA5, 'zp', 3), (0xB5, 'zpx', 4), (0xAD, 'abs', 4),
                                (0xBD, 'absx', 4), (0xB9, 'absy', 4), (0xA1, 'indx', 6), (0xB1, 'indy', 5)):
            reader(code, mode, cyc, lda)
        for code, mode, cyc in ((0xA2, 'imm', 2), (0xA6, 'zp', 3), (0xB6, 'zpy', 4), (0xAE, 'abs', 4), (0xBE, 'absy', 4)):
            reader(code, mode, cyc, ldx)
        for code, mode, cyc in ((0xA0, 'imm', 2), (0xA4, 'zp', 3), (0xB4, 'zpx', 4), (0xAC, 'abs', 4), (0xBC, 'absx', 4)):
            reader(code, mode, cyc, ldy)
        for code, mode, cyc in ((0x85, 'zp', 3), (0x95, 'zpx', 4), (0x8D, 'abs', 4), (0x9D, 'absx', 5),
                                (0x99, 'absy', 5), (0x81, 'indx', 6), (0x91, 'indy', 6)):
            writer(code, mode, cyc, lambda: self.a)
        for code, mode, cyc in ((0x86, 'zp', 3), (0x96, 'zpy', 4), (0x8E, 'abs', 4)):
            writer(code, mode, cyc, lambda: self.x)
        for code, mode, cyc in ((0x84, 'zp', 3), (0x94, 'zpx', 4), (0x8C, 'abs', 4)):
            writer(code, mode, cyc, lambda: self.y)

        # arithmetic / logic (the standard 8 addressing modes)
        std = ((0x09, 'imm', 2), (0x05, 'zp', 3), (0x15, 'zpx', 4), (0x0D, 'abs', 4),
               (0x1D, 'absx', 4), (0x19, 'absy', 4), (0x01, 'indx', 6), (0x11, 'indy', 5))
        def ora(v): self.a = self.nz(self.a | v)
        def and_(v): self.a = self.nz(self.a & v)
        def eor(v): self.a = self.nz(self.a ^ v)
        def adc(v): self.adc(v)
        def sbc(v): self.adc(v ^ 0xFF)
        def cmpa(v): self.cmp(self.a, v)
        for base, fn in ((0x00, ora), (0x20, and_), (0x40, eor), (0x60, adc), (0xE0, sbc), (0xC0, cmpa)):
            for code, mode, cyc in std:
                reader(base + (code & 0x1F), mode, cyc, fn)
        for code, mode, cyc in ((0xE0, 'imm', 2), (0xE4, 'zp', 3), (0xEC, 'abs', 4)):
            reader(code, mode, cyc, lambda v: self.cmp(self.x, v))
        for code, mode, cyc in ((0xC0, 'imm', 2), (0xC4, 'zp', 3), (0xCC, 'abs', 4)):
            reader(code, mode, cyc, lambda v: self.cmp(self.y, v))

        def bit(v):
            self.p = (self.p & ~(N | V | Z)) | (v & (N | V)) | (0 if v & self.a else Z)
        reader(0x24, 'zp', 3, bit)
        reader(0x2C, 'abs', 4, bit)

        # read-modify-write
        def asl(v):
            self.p = (self.p & ~C) | (v >> 7)
            return self.nz((v << 1) & 0xFF)
        def lsr(v):
            self.p = (self.p & ~C) | (v & 1)
            return self.nz(v >> 1)
        def rol(v):
            c = self.p & C
            self.p = (self.p & ~C) | (v >> 7)
            return self.nz(((v << 1) | c) & 0xFF)
        def ror(v):
            c = self.p & C
            self.p = (self.p & ~C) | (v & 1)
            return self.nz((v >> 1) | (c << 7))
        def inc(v): return self.nz((v + 1) & 0xFF)
        def dec(v): return self.nz((v - 1) & 0xFF)
        rmwmodes = ((0x06, 'zp', 5), (0x16, 'zpx', 6), (0x0E, 'abs', 6), (0x1E, 'absx', 7))
        for base, fn in ((0x00, asl), (0x40, lsr), (0x20, rol), (0x60, ror), (0xE0, inc), (0xC0, dec)):
            for code, mode, cyc in rmwmodes:
                rmw(base + code, mode, cyc, fn)
        def acc(fn):
            def f(): self.a = fn(self.a)
            return f
        implied(0x0A, 2, acc(asl))
        implied(0x4A, 2, acc(lsr))
        implied(0x2A, 2, acc(rol))
        implied(0x6A, 2, acc(ror))

        # registers
        def tax(): self.x = self.nz(self.a)
        def tay(): self.y = self.nz(self.a)
        def txa(): self.a = self.nz(self.x)
        def tya(): self.a = self.nz(self.y)
        def tsx(): self.x = self.nz(self.sp)
        def txs(): self.sp = self.x
        def inx(): self.x = self.nz((self.x + 1) & 0xFF)
        def iny(): self.y = self.nz((self.y + 1) & 0xFF)
        def dex(): self.x = self.nz((self.x - 1) & 0xFF)
        def dey(): self.y = self.nz((self.y - 1) & 0xFF)
        for code, fn in ((0xAA, tax), (0xA8, tay), (0x8A, txa), (0x98, tya), (0xBA, tsx), (0x9A, txs),
                         (0xE8, inx), (0xC8, iny), (0xCA, dex), (0x88, dey)):
            implied(code, 2, fn)

        # flags
        def setp(bit, on):
            def f(): self.p = (self.p | bit) if on else (self.p & ~bit)
            return f
        def sed(): raise RuntimeError('SED: decimal mode not emulated')
        for code, fn in ((0x18, setp(C, 0)), (0x38, setp(C, 1)), (0x58, setp(I, 0)), (0x78, setp(I, 1)),
                         (0xB8, setp(V, 0)), (0xD8, setp(D, 0)), (0xF8, sed), (0xEA, lambda: None)):
            implied(code, 2, fn)

        # stack
        implied(0x48, 3, lambda: self.push(self.a))
        implied(0x08, 3, lambda: self.push(self.p | B | U))
        def pla(): self.a = self.nz(self.pull())
        def plp(): self.p = (self.pull() & ~B) | U
        implied(0x68, 4, pla)
        implied(0x28, 4, plp)

        # branches (2 cycles, +1 taken, +2 taken across a page)
        for code, bitv, on in ((0x10, N, 0), (0x30, N, 1), (0x50, V, 0), (0x70, V, 1),
                               (0x90, C, 0), (0xB0, C, 1), (0xD0, Z, 0), (0xF0, Z, 1)):
            def br(bitv=bitv, on=on):
                self.cycles += 2
                self.branch(bool(self.p & bitv) == bool(on))
            ops[code] = br

        # jumps
        def jmp():
            self.cycles += 3
            self.pc = self.fetch16()
        def jmpi():
            self.cycles += 5
            ptr = self.fetch16()
            hi = (ptr & 0xFF00) | ((ptr + 1) & 0xFF)     # NMOS page wrap bug
            self.pc = self.rd(ptr) | (self.rd(hi) << 8)
        def jsr():
            self.cycles += 6
            target = self.fetch16()
            ret = (self.pc - 1) & 0xFFFF
            self.push(ret >> 8)
            self.push(ret)
            self.pc = target
        def rts():
            self.cycles += 6
            lo = self.pull()
            self.pc = (((self.pull() << 8) | lo) + 1) & 0xFFFF
        def rti():
            self.cycles += 6
            self.p = (self.pull() & ~B) | U
            lo = self.pull()
            self.pc = (self.pull() << 8) | lo
        def brk():
            raise RuntimeError('BRK at $%04X (A=$%02X X=$%02X Y=$%02X)'
                               % ((self.pc - 1) & 0xFFFF, self.a, self.x, self.y))
        ops[0x4C] = jmp
        ops[0x6C] = jmpi
        ops[0x20] = jsr
        ops[0x60] = rts
        ops[0x40] = rti
        ops[0x00] = brk
