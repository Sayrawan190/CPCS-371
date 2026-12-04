from tcp_demux.reassembly import SEQUENCE_MODULUS, Stream


def test_out_of_order_and_partial_retransmission():
    stream = Stream()
    stream.add(99, b"", syn=True)
    stream.add(104, b"ef")
    stream.add(100, b"abc")
    stream.add(102, b"cde")
    stream.add(100, b"abcdef")
    assert list(stream.contiguous_ranges()) == [(0, b"abcdef")]
    assert stream.conflicts == 0


def test_wrap_gap_and_conflict():
    stream = Stream()
    stream.add(SEQUENCE_MODULUS - 3, b"ab", syn=True)
    stream.add(2, b"ef")
    stream.add(3, b"xg")
    assert list(stream.contiguous_ranges()) == [(0, b"ab"), (4, b"efg")]
    assert stream.conflicts == 1


def test_midstream_earlier_data():
    stream = Stream()
    stream.add(20, b"b")
    stream.add(19, b"a")
    assert list(stream.contiguous_ranges()) == [(-1, b"ab")]
