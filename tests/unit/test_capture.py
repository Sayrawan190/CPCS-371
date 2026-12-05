from unittest.mock import Mock

import pytest

from tcp_demux import capture


def test_capture_initializes_selected_interface_and_filter(monkeypatch):
    from scapy.arch import libpcap

    listener = Mock()
    monkeypatch.setattr(libpcap, "L2pcapListenSocket", listener, raising=False)
    monkeypatch.setattr(capture, "conf", Mock(use_pcap=False, L2listen=listener))
    assert capture.open_capture("lo", "tcp and port 18080") is listener.return_value
    assert capture.conf.use_pcap is True
    listener.assert_called_once_with(iface="lo", filter="tcp and port 18080", promisc=False)


def test_capture_rejects_wrong_backend(monkeypatch):
    from scapy.arch import libpcap

    monkeypatch.setattr(libpcap, "L2pcapListenSocket", Mock(), raising=False)
    monkeypatch.setattr(capture, "conf", Mock(L2listen=object()))
    with pytest.raises(RuntimeError, match="libpcap listener"):
        capture.open_capture("lo", "tcp")


def test_capture_drains_buffer_before_waiting_again(monkeypatch):
    listener = Mock()
    listener.select.side_effect = [[listener], KeyboardInterrupt]
    listener.nonblock_recv.side_effect = ["packet one", "packet two", None]
    capture_socket = Mock()
    capture_socket.__enter__ = Mock(return_value=listener)
    capture_socket.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(capture, "open_capture", lambda *_: capture_socket)
    packets = []
    with pytest.raises(KeyboardInterrupt):
        capture.capture_live("lo", "tcp", packets.append)
    assert packets == ["packet one", "packet two"]
    capture_socket.__exit__.assert_called_once()
