# Reading the DE10-Standard project report

The [Vietnamese course report](17_TH_HTN_22DTV_CLC.pdf) and [English slide deck](17_TH_HTN_22DTV_CLC_presentation.pdf) describe a five-person embedded systems project. A PC or Android device sends up to six characters to a DE10-Standard board over a local network.

## Hardware and software

| Question | Where to look |
|---|---|
| How does a command reach the board? | The [Tkinter client](DoAn/pc_hex_tcp_pink_gui.py) opens one connection per request. The [Python server](DoAn/s1.cpp) receives text on TCP port 5000. |
| How does Linux reach the FPGA? | [Platform Designer](DoAn/de10_hex_text_ssh_project/hw/quartus/soc_system.qsys) assigns six peripheral offsets to the lightweight bridge. Add each offset to the bridge base `0xFF200000`. |
| Which display receives the first character? | The [VHDL top level](DoAn/de10_hex_text_ssh_project/hw/hdl/project.vhd) routes each exported port to its matching display. The first character goes to `HEX5` and the last goes to `HEX0`. |
| What was demonstrated? | The [board photograph](assets/20260420_155346.jpg), [PC interface](assets/Python.png) and [Android screen](assets/Android.jpg) document the lab setup. |

## Reproducing the check

1. Follow the [board setup instructions](DoAn/de10_hex_text_ssh_project/README.md) on the matching DE10-Standard system.
2. Send `ABC123` followed by a line feed and compare the six display codes with the [worked example](README.md#trace-a-command).
3. Send a shorter string such as `AB`. The first two characters should appear on `HEX5` and `HEX4`. The remaining displays should be blank.
4. Clear all six positions and compare the PC and Android behavior using the same payload.

## Later verification

The course photographs predate the Python 3 acknowledgment and line assembly fixes. The [offline tests](scripts/test_display.py) exercise software behavior with simulated register writes. They check the register addresses and VHDL signal names against the project files. Physical timing, network latency and the revised code on a live board remain unmeasured.
