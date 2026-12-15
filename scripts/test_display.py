"""Offline DE10-Standard protocol tests. No physical memory access is needed."""

import importlib.util
import socket
import types
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1] / "DoAn"
HW = APP / "de10_hex_text_ssh_project" / "hw"


def load_server():
    """Read the Python here-document without executing the shell wrapper."""
    wrapper = (APP / "s1.cpp").read_text(encoding="utf-8")
    source = wrapper.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    module = types.ModuleType("board_tcp_hex_server")
    exec(compile(source, "board_tcp_hex_server.py", "exec"), module.__dict__)
    return module


server = load_server()


class DisplayTests(unittest.TestCase):
    def exchange(self, payload, returncode=0):
        endpoint, peer = socket.socketpair()
        process = Mock(returncode=returncode)
        process.communicate.return_value = (b"", b"")
        with endpoint, peer, patch.object(server.subprocess, "Popen", return_value=process) as call:
            peer.settimeout(1)
            if payload:
                peer.sendall(payload)
            peer.shutdown(socket.SHUT_WR)
            server.handle_client(endpoint, ("test", 0))
            reply = peer.recv(1024)
        return reply, [item.args[0] for item in call.call_args_list]

    def test_split_request(self):
        # Force separate reads independent of the host TCP stack's buffering.
        payload = b"abc123\n"
        for split in range(1, len(payload)):
            with self.subTest(split=split):
                conn = Mock()
                conn.recv.side_effect = [payload[:split], payload[split:]]
                with patch.object(server, "write_hex") as write:
                    server.handle_client(conn, ("test", 0))
                write.assert_called_once_with("ABC123")
                conn.sendall.assert_called_once_with(b"OK:ABC123\n")
                conn.close.assert_called_once()

    def test_split_utf8_character(self):
        conn = Mock()
        conn.recv.side_effect = [b"A\xc3", b"\xa9B", b"\n"]
        self.assertEqual(server.sanitize_text(server.read_command(conn)), "A B   ")

    def test_one_command_per_connection(self):
        reply, writes = self.exchange(b"AB\r\nCD\n")
        self.assertEqual(reply, b"OK:AB    \n")
        self.assertEqual(len(writes), 6)

    def test_incomplete_request_does_not_write(self):
        self.assertEqual(self.exchange(b"AB"), (b"ERR:incomplete command\n", []))

    def test_frame_limit_includes_lf(self):
        self.assertEqual(self.exchange(b"F" * 1023 + b"\n")[0], b"OK:FFFFFF\n")
        reply, writes = self.exchange(b"F" * 1024)
        self.assertIn(b"ERR:command exceeds", reply)
        self.assertEqual(writes, [])

    def test_invalid_utf8_does_not_write(self):
        reply, writes = self.exchange(b"A\xff\n")
        self.assertTrue(reply.startswith(b"ERR:"))
        self.assertEqual(writes, [])

    def test_idle_connection_does_not_write(self):
        conn = Mock()
        conn.recv.side_effect = [b"AB", socket.timeout("timed out")]
        with patch.object(server, "write_hex") as write:
            server.handle_client(conn, ("test", 0))
        conn.settimeout.assert_called_once_with(server.IDLE_SECONDS)
        write.assert_not_called()
        conn.sendall.assert_called_once_with(b"ERR:timed out\n")
        conn.close.assert_called_once()

    def test_reverse_order_and_bit_patterns(self):
        reply, writes = self.exchange(b"abc123\n")
        self.assertEqual(reply, b"OK:ABC123\n")
        self.assertEqual(len(writes), 6)
        for i, value in enumerate((48, 36, 121, 70, 3, 8)):
            address = 0xFF200040 + 16 * i
            self.assertEqual(writes[i], ["devmem", f"0x{address:08X}", "32", str(value)])

    def test_truncation_and_padding(self):
        self.assertEqual(self.exchange(b"hello-12\n")[0], b"OK:HELLO-\n")
        self.assertEqual(self.exchange(b"1\n")[0], b"OK:1     \n")

    def test_acknowledgment_reflects_supported_glyphs(self):
        reply, writes = self.exchange(b"Z*9_A-\n")
        self.assertEqual(reply, b"OK:  9_A-\n")
        self.assertEqual([int(cmd[3]) for cmd in writes], [63, 8, 119, 16, 127, 127])

    def test_clear_display(self):
        reply, writes = self.exchange(b"\n")
        self.assertEqual(reply, b"OK:      \n")
        self.assertEqual([cmd[3] for cmd in writes], ["127"] * 6)

    def test_closed_peer_does_not_write(self):
        self.assertEqual(self.exchange(b""), (b"", []))

    def test_failed_write_stops_sequence(self):
        reply, writes = self.exchange(b"123456\n", returncode=1)
        self.assertTrue(reply.startswith(b"ERR:"))
        self.assertEqual(len(writes), 1)

    def test_qsys_addresses_and_vhdl_exports(self):
        qsys = ET.parse(HW / "quartus" / "soc_system.qsys")
        vhdl = (HW / "hdl" / "project.vhd").read_text(encoding="utf-8")
        for i in range(6):
            name = "pio_hex" + str(i)
            port = qsys.find(f"./connection[@start='hps_0.h2f_lw_axi_master'][@end='{name}.s1']")
            offset = int(port.find("parameter[@name='baseAddress']").get("value"), 0)
            self.assertEqual(int(getattr(server, "A" + str(i)), 0), 0xFF200000 + offset)
            self.assertRegex(vhdl, rf"\b{name}_external_export\s*=>\s*HEX{i}\b")


class ClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("display_client", APP / "pc_hex_tcp_pink_gui.py")
        cls.client = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.client)

    def response(self, reply):
        endpoint, peer = socket.socketpair()
        with endpoint, peer, patch.object(socket, "create_connection", return_value=endpoint):
            endpoint.settimeout(1)
            peer.sendall(reply)
            peer.shutdown(socket.SHUT_WR)
            result = self.client.tcp_send("board", 5000, "abc")
            self.assertEqual(peer.recv(1024), b"abc\n")
            return result

    def test_client_preserves_padding(self):
        self.assertEqual(self.response(b"OK:ABC   \n"), "OK:ABC   ")

    def test_client_rejects_write_failure(self):
        with self.assertRaisesRegex(OSError, "write failed"):
            self.response(b"ERR:write failed\n")

    def test_client_rejects_incomplete_reply(self):
        for reply in (b"", b"OK:ABC", b"OK:ABC   "):
            with self.subTest(reply=reply), self.assertRaises(ConnectionError):
                self.response(reply)

    def test_client_rejects_wrong_format(self):
        for reply in (b"OK:X\n", b"HELLO\n"):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.response(reply)


if __name__ == "__main__":
    unittest.main(verbosity=2)
