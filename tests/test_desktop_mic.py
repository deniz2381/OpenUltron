from __future__ import annotations

import sys
from types import SimpleNamespace

import numpy as np
import pytest

ultron_desktop = pytest.importorskip("ultron.ultron_desktop")


def _sounddevice(monkeypatch, devices, default=-1):
    def query_devices(device=None):
        return devices[device] if device is not None else devices

    sounddevice = SimpleNamespace(
        default=SimpleNamespace(device=(default, -1)),
        query_hostapis=lambda: [
            {"name": "MME"},
            {"name": "Windows WASAPI"},
        ],
        query_devices=query_devices,
    )
    monkeypatch.setitem(sys.modules, "sounddevice", sounddevice)


def test_pick_mic_falls_back_when_mme_has_no_inputs(monkeypatch):
    devices = [
        {"name": "Stereo Mix", "max_input_channels": 2, "hostapi": 1},
        {"name": "Built-in Microphone", "max_input_channels": 2, "hostapi": 1},
    ]
    _sounddevice(monkeypatch, devices)

    assert ultron_desktop.pick_mic("") == 1
    assert ultron_desktop.list_mics() == ["Built-in Microphone"]


def test_pick_mic_keeps_mme_preference(monkeypatch):
    devices = [
        {"name": "MME Microphone", "max_input_channels": 1, "hostapi": 0},
        {"name": "WASAPI Microphone", "max_input_channels": 1, "hostapi": 1},
    ]
    _sounddevice(monkeypatch, devices)

    assert ultron_desktop.pick_mic("") == 0
    assert ultron_desktop.list_mics() == ["MME Microphone"]


def test_pick_mic_honors_saved_device_name_on_fallback_api(monkeypatch):
    devices = [
        {"name": "Stereo Mix", "max_input_channels": 2, "hostapi": 1},
        {"name": "Built-in Microphone", "max_input_channels": 2, "hostapi": 1},
    ]
    _sounddevice(monkeypatch, devices)

    assert ultron_desktop.pick_mic("built-in") == 1


def test_wdm_ks_microphone_uses_callback_and_resamples(monkeypatch):
    captured = {}

    class FakeStream:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def __enter__(self):
            self.callback = captured["callback"]
            self.callback(np.full((4410, 1), 1234, dtype=np.int16), 4410, None, None)
            return self

        def __exit__(self, *_exc):
            return False

    sounddevice = SimpleNamespace(
        default=SimpleNamespace(device=(0, -1)),
        query_devices=lambda _device: {
            "hostapi": 0,
            "default_samplerate": 44100,
        },
        query_hostapis=lambda: [{"name": "Windows WDM-KS"}],
        InputStream=FakeStream,
    )
    reader = ultron_desktop._open_mic_stream(sounddevice, 0)

    assert captured["callback"] is not None
    assert captured["samplerate"] == 44100
    with reader as stream:
        audio, overflow = stream.read(ultron_desktop.CHUNK)
    assert audio.shape == (ultron_desktop.CHUNK, 1)
    assert np.all(audio == 1234)
    assert overflow is False
