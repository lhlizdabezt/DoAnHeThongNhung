# Cyclone V Ethernet display controller

Our five-person team used a DE10-Standard board to display six characters sent from a PC or Android device. A Python server on the Cyclone V hard processor system (HPS) converts the text to active-low segment patterns. It writes those patterns through the lightweight HPS-to-FPGA bridge to six parallel I/O (PIO) registers. The FPGA drives the displays.

![A command passes from the client to HPS Linux, then through the bridge to the displays](assets/soc-ethernet-flow.gif)

[Course report](17_TH_HTN_22DTV_CLC.pdf) | [English presentation](17_TH_HTN_22DTV_CLC_presentation.pdf) | [Editable slides](SoC_Ethernet_Integration_Blueprint.pptx) | [Software release](https://github.com/lhlizdabezt/DoAnHeThongNhung/releases/latest)

[Worked command and offline tests](PROTOCOL.md) | [TCP message sequence](assets/portfolio-motion.svg)

## Trace a command

Send `abc123` followed by a line feed to TCP port `5000`. The server returns `OK:ABC123` followed by a newline. From left to right, the display bank runs from `HEX5` to `HEX0`. The code writes the registers in ascending address order, so the first write sets the rightmost display.

![The six characters ABC123 appear from HEX5 to HEX0. The first register write sets HEX0.](assets/soc-ethernet-hero.svg)

<details>
<summary>Display codes and register addresses as text</summary>

| Display | Character | Active-low value, decimal | Register address |
|---|---|---:|---|
| HEX5 | A | 8 | `0xFF200090` |
| HEX4 | B | 3 | `0xFF200080` |
| HEX3 | C | 70 | `0xFF200070` |
| HEX2 | 1 | 121 | `0xFF200060` |
| HEX1 | 2 | 36 | `0xFF200050` |
| HEX0 | 3 | 48 | `0xFF200040` |

</details>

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

## Run the board demonstration

1. Use a trusted, isolated lab network. Load the matching FPGA design, boot HPS Linux and confirm the address map in the [board guide](DoAn/de10_hex_text_ssh_project/README.md). Direct register writes require the correct bitstream and access to `devmem`.
2. Copy the three shell wrappers to the board. From that folder, run `sh s1.cpp`, `sh s2.cpp` and `sh s3.cpp` in order. The first two write scripts in `/tmp`. The third starts the server using the board's `python` command.
3. On the PC, run `python DoAn/pc_hex_tcp_pink_gui.py` from the repository root. Enter the board address and port `5000`.
4. Send `abc123`. Compare the reply and the physical displays with the table above. Press **CLEAR** to send six spaces. **Test Connection** writes `HELLO-` to the board.

## Board and client photographs

| DE10-Standard board | PC client |
| --- | --- |
| ![DE10-Standard board and seven-segment display](assets/20260420_155346.jpg) | ![Tkinter client for sending text to HPS Linux](assets/Python.png) |
| The board displays the command on six seven-segment digits. | The GUI accepts the target IP address, TCP port, and display text. |

| Android client | FPGA peripheral configuration |
| --- | --- |
| ![Android client sending a text payload to the DE10-Standard](assets/Android.jpg) | ![Quartus Platform Designer view of the FPGA peripheral interfaces](assets/platform_designer.png) |
| The Android client uses the same TCP service as the PC. | The PIO connections define the register path from the HPS to the FPGA fabric. |

## Frequently asked questions

**Why do the wrappers have a C++ extension?** The original lab files store shell commands. [s1.cpp](DoAn/s1.cpp) writes the Python server, [s2.cpp](DoAn/s2.cpp) creates the launcher and [s3.cpp](DoAn/s3.cpp) starts it. Use a shell to run them.

**What does a successful reply confirm?** All six write commands completed. The server has no hardware readback. Check the display to confirm the result. If a write fails, earlier registers may already have changed.

**Can I use this service outside the lab?** It handles one short request per connection on a trusted LAN. The prototype has no authentication or transport encryption.

The [report guide](REPORT_REVIEW_GUIDE.md) separates the course demonstration from the later software tests. The [animation script](scripts/render_soc_ethernet_flow.py) uses Pillow to regenerate the command sequence.

[Luong Hai Long](https://github.com/lhlizdabezt) | [LinkedIn](https://www.linkedin.com/in/lhlizdabezt) | [Email](mailto:luonghailong.work@gmail.com)
