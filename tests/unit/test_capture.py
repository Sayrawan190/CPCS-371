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
