"""Local Mac speech. No network, vault writes, or task execution."""
from pathlib import Path
import io
import re
import subprocess
import tempfile
import threading

VOICES = {"en-US": "Samantha", "id-ID": "Damayanti"}
_engine = None
_lock = threading.Lock()


def transcribe(data, lang):
    global _engine
    if lang not in VOICES or not data or len(data)>4_000_000:
        raise ValueError("Invalid audio")
    from faster_whisper import WhisperModel
    from faster_whisper.audio import decode_audio
    with _lock:
        samples = decode_audio(io.BytesIO(data), sampling_rate=16000)
        if not 3200 <= len(samples) <= 16000*48:
            raise ValueError("Check recording duration")
        if _engine is None:
            _engine = WhisperModel("small",device="cpu",compute_type="int8",
                                   local_files_only=True,cpu_threads=4)
        segments, _ = _engine.transcribe(samples,language=lang[:2],beam_size=2,
                                        vad_filter=True,condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segments).strip()


def clean(text):
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(?m)^\s*[-*•]\s+", "", text)
    return re.sub(r"[\[\]#*_~`]", "", text).strip()


def speak(text, lang):
    if lang not in VOICES or not isinstance(text,str) or not 0 < len(text) <= 6000:
        raise ValueError("Invalid speech request")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "reply.wav"
        subprocess.run(["/usr/bin/say","-v",VOICES[lang],"-o",str(path),
                        "--file-format=WAVE","--data-format=LEI16@22050"],
                       input=clean(text).encode(),check=True,timeout=30,stderr=subprocess.DEVNULL)
        return path.read_bytes()


def wake_result(text):
    # Only accept a direct address at the start of the utterance.
    match = re.match(r"^\s*(?:hey|hei)[,\s!]+edith\b[\s,.!?:;–—-]*", text, re.I)
    if not match:
        return {"heard": False}
    return {"heard": True, "question": text[match.end():].strip()}
