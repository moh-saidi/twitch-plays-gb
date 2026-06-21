#!/usr/bin/env python3
"""Generate a minimal (summy) Game Boy ROM for testing Twitch Plays.

No commercial ROM needed. Creates a 32KB .gb file with a valid header,
LCD init, and a visible checkerboard pattern. Works with PyBoy.

Run:  python generate_rom.py   →   summy.gb
"""

NINTENDO_LOGO = bytes([
    0xCE, 0xED, 0x66, 0x66, 0xCC, 0x0D, 0x00, 0x0B,
    0x03, 0x73, 0x00, 0x83, 0x00, 0x0C, 0x00, 0x0D,
    0x00, 0x08, 0x11, 0x1F, 0x88, 0x89, 0x00, 0x0E,
    0xDC, 0xCC, 0x6E, 0xE6, 0xDD, 0xDD, 0xD9, 0x99,
    0xBB, 0xBB, 0x67, 0x63, 0x6E, 0x0E, 0xEC, 0xCC,
    0xDD, 0xDC, 0x99, 0x9F, 0xBB, 0xB9, 0x33, 0x3E,
])


def make_rom(title="SUMMY"):
    rom = bytearray(0x8000)  # 32KB

    # Entry point at 0x100: NOP, JP 0x150
    rom[0x100] = 0x00
    rom[0x101] = 0xC3
    rom[0x102] = 0x50
    rom[0x103] = 0x01

    # Nintendo logo at 0x104
    rom[0x104:0x134] = NINTENDO_LOGO

    # Title 0x134 (15 bytes)
    t = title.encode('ascii').ljust(15, b'\x00')[:15]
    rom[0x134:0x143] = t

    rom[0x143] = 0x80        # CGB flag
    rom[0x144] = 0x30        # New licensee '00'
    rom[0x145] = 0x30
    rom[0x146] = 0x00        # SGB flag
    rom[0x147] = 0x00        # Cartridge: ROM ONLY
    rom[0x148] = 0x00        # ROM size: 32KB
    rom[0x149] = 0x00        # RAM size: none
    rom[0x14A] = 0x01        # Destination: non-Japanese
    rom[0x14B] = 0x33        # Old licensee
    rom[0x14C] = 0x00        # Mask ROM version

    # Header checksum at 0x14D
    x = 0
    for i in range(0x134, 0x14D):
        x = (x - rom[i] - 1) & 0xFF
    rom[0x14D] = x

    # ───── Program code at 0x150 ─────
    # Hand-assembled Z80. Initialises LCD, fills tile 0 with a checkerboard
    # pattern, fills the tile map, then loops forever.
    code = bytes([
        0x3E, 0xE4,           # LD A, $E4    palette: light→dark
        0xE0, 0x47,           # LDH ($47), A  — BGP
        0xE0, 0x48,           # LDH ($48), A  — OBP0

        0x21, 0x00, 0x80,     # LD HL, $8000  VRAM tile data
        0x01, 0x10, 0x00,     # LD BC, $0010  16 bytes
        0x3E, 0xAA,           # LD A, $AA    checkerboard
        0x22,                 # LD (HL+), A
        0x0B,                 # DEC BC
        0x78,                 # LD A, B
        0xB1,                 # OR C
        0x20, 0xFA,           # JR NZ, -6

        0x21, 0x00, 0x98,     # LD HL, $9800  tile map
        0x01, 0x00, 0x04,     # LD BC, $0400  1024 entries
        0x3E, 0x00,           # LD A, $00    tile index 0
        0x22,                 # LD (HL+), A
        0x0B,                 # DEC BC
        0x78,                 # LD A, B
        0xB1,                 # OR C
        0x20, 0xFA,           # JR NZ, -6

        0x3E, 0x91,           # LD A, $91    LCD on, BG on
        0xE0, 0x40,           # LDH ($40), A  — LCDC

        0x18, 0xFE,           # JR -2   infinite loop
    ])

    rom[0x150:0x150 + len(code)] = code
    return bytes(rom)


if __name__ == '__main__':
    rom = make_rom()
    path = 'summy.gb'
    with open(path, 'wb') as f:
        f.write(rom)
    print(f'Created {path}  ({len(rom)} bytes, valid GB ROM)')
