from decimal import Decimal
import json
from types import SimpleNamespace

import pytest

from tcp_demux.reassembly import Stream
from tcp_demux.storage import inspect_connection, save_connection


def test_filename_payload_display_and_collision(tmp_path, capsys):
    stream = Stream()
    stream.add(4, b"hello\x00")
    connection = SimpleNamespace(
        timestamp_us=int(Decimal("1767225600.123456") * 1_000_000),
        source="127.0.0.1.40100",
        destination="127.0.0.1.18080",
        streams=(stream, Stream()),
    )
    path = save_connection(tmp_path, connection)
    assert path.name == "[20260101T000000.123456Z]127.0.0.1.40100-127.0.0.1.18080"
    original = path.read_bytes()
    assert json.loads(original)["streams"][0]["ranges"] == [
        {"offset": 0, "data_hex": "68656c6c6f00"}
    ]
    inspect_connection(path)
    assert "hello\\x00" in capsys.readouterr().out
    with pytest.raises(FileExistsError):
        save_connection(tmp_path, connection)
    assert path.read_bytes() == original


def test_write_failure_removes_partial_file(tmp_path, monkeypatch):
    def fail_after_partial_write(record, output, **kwargs):
        output.write("partial")
        raise OSError("disk write failed")

    monkeypatch.setattr(json, "dump", fail_after_partial_write)
    connection = SimpleNamespace(
        timestamp_us=0, source="127.0.0.1.1", destination="127.0.0.1.2",
        streams=(Stream(), Stream()),
    )
    with pytest.raises(OSError, match="disk write failed"):
        save_connection(tmp_path, connection)
    assert not list(tmp_path.iterdir())
