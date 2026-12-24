from __future__ import annotations

import pytest

ultron_voice = pytest.importorskip("ultron.ultron_voice")
ultron_brain = pytest.importorskip("ultron.server.ultron_brain")
ultron_desktop = pytest.importorskip("ultron.ultron_desktop")


@pytest.mark.parametrize(
    "said", ["evet", "Evet, lütfen.", "Tamam", "onaylıyorum", "Evet efendim!"]
)
def test_turkish_yes(said):
    assert ultron_brain._YES.match(said)


@pytest.mark.parametrize(
    "said", ["hayır", "evet ama konuyu değiştir", "tamamen sil", "evet değil"]
)
def test_not_a_turkish_yes(said):
    assert not ultron_brain._YES.match(said)


@pytest.mark.parametrize("said", ["Hayır", "iptal et", "vazgeç", "dur", "yapma"])
def test_turkish_no(said):
    assert ultron_brain._NO.match(said)


def test_turkish_is_not_read_by_the_hindi_voice(monkeypatch):
    text = "Kar ne zaman?"
    monkeypatch.setattr(ultron_voice, "VOICE", "tr-TR-AhmetNeural")
    assert not ultron_voice.is_hindi(text)
    assert ultron_voice.is_hindi("नमस्ते")


def test_desktop_speech_uses_multilingual_model_and_detects_language(monkeypatch):
    import sys
    from types import SimpleNamespace

    models = []

    class FakeWhisperModel:
        def __init__(self, name, **_kwargs):
            models.append(name)

    monkeypatch.setitem(
        sys.modules,
        "faster_whisper",
        SimpleNamespace(WhisperModel=FakeWhisperModel),
    )
    monkeypatch.delenv("ULTRON_DESKTOP_STT", raising=False)
    monkeypatch.delenv("ULTRON_STT_LANGUAGE", raising=False)

    ultron_desktop.Ears(None)._models()

    assert models == ["tiny.en", "base"]
    assert ultron_desktop._stt_language() is None
    monkeypatch.setenv("ULTRON_STT_LANGUAGE", "tr")
    assert ultron_desktop._stt_language() == "tr"
