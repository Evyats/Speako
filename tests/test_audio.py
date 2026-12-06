import struct
import wave
from unittest.mock import Mock

import numpy as np
import pytest

from speako.audio import Recorder


def test_retry_after_stream_fails_to_start(monkeypatch):
    failed, working = Mock(), Mock()
    failed.start.side_effect = RuntimeError("Device busy")
    open_stream = Mock(side_effect=[failed, working])
    monkeypatch.setattr("speako.audio.sd.InputStream", open_stream)
    recorder = Recorder()

    with pytest.raises(RuntimeError, match="Device busy"):
        recorder.start()
    failed.close.assert_called_once_with()
    recorder.start()
    working.start.assert_called_once_with()
    callback = open_stream.call_args.kwargs["callback"]
    callback(np.array([[0.0], [1.0]], dtype=np.float32), 2, None, None)
    with wave.open(recorder.stop(), "rb") as wav:
        assert wav.readframes(2) == struct.pack("<hh", 0, 32767)
    working.close.assert_called_once_with()
