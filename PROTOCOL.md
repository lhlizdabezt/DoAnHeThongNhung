# DE10-Standard display protocol

The protocol package contains the two Python endpoints, shell wrappers, register-map references and offline tests. For the complete hardware design, photographs and reports, see the [tagged project](https://github.com/lhlizdabezt/DoAnHeThongNhung/tree/v1.0.12).

## Trace a command

Send `abc123` followed by a line feed to TCP port `5000`. The server returns `OK:ABC123` followed by a newline. From left to right, the display bank runs from `HEX5` to `HEX0`. The code writes the registers in ascending address order, so the first write sets the rightmost display.

| Display | Character | Active-low value, decimal | Register address |
|---|---|---:|---|
| HEX5 | A | 8 | `0xFF200090` |
| HEX4 | B | 3 | `0xFF200080` |
| HEX3 | C | 70 | `0xFF200070` |
| HEX2 | 1 | 121 | `0xFF200060` |
| HEX1 | 2 | 36 | `0xFF200050` |
| HEX0 | 3 | 48 | `0xFF200040` |

The [server](DoAn/s1.cpp) converts letters to uppercase, strips surrounding whitespace and pads short commands on the right. It accepts digits, `A` through `F`, `H`, `L`, `O`, `P`, `U`, `Y`, hyphens, underscores and spaces. Other characters occupy a blank position. Each display uses seven segments, so some letters resemble lowercase glyphs and `O` looks like zero.

## Message framing

The course protocol uses one UTF-8 line per TCP connection. End each command with a line feed (`\n`). The server joins partial reads before decoding the text. For example, if the network delivers `ab`, `c12`, and `3\n` separately, the board still receives one six-character update. Each connection processes only its first line.

A blank line clears all six displays. Closing the connection before the line feed leaves the registers unchanged. The server also rejects malformed UTF-8 and frames exceeding 1,024 bytes including the line feed. A three-second idle timeout applies between reads. If the Android client waits for a reply, check its line-ending setting.

## Run the offline checks

Use Python 3.9 or later with Tkinter. Run the command from the repository root.

```sh
python scripts/test_display.py
```

The [test suite](scripts/test_display.py) exchanges messages over local socket pairs and substitutes a mock for `devmem`. The 18 tests cover split requests, UTF-8 decoding, timeouts, length limits, reply format, glyph conversion, padding, write order, and error handling. It also compares the six addresses with the [Platform Designer offsets](DoAn/de10_hex_text_ssh_project/hw/quartus/soc_system.qsys) and checks the [VHDL output assignments](DoAn/de10_hex_text_ssh_project/hw/hdl/project.vhd).

## Using the board

Follow the [hardware guide](https://github.com/lhlizdabezt/DoAnHeThongNhung/blob/v1.0.12/DoAn/de10_hex_text_ssh_project/README.md) on the matching DE10-Standard board. The tests above use mock register writes. This archive does not contain an FPGA programming file.
