"""
E.D.I.T.H. Voice Engine
Always listening. Always judging.
No push-to-talk. Microphone is ALWAYS active.
"""

import os
import threading
import queue
import asyncio
import tempfile
import time
from typing import Callable, Optional

import speech_recognition as sr

# ── Wake Words ────────────────────────────────────────────────────────────────
WAKE_WORDS = ["edith", "hey edith", "e.d.i.t.h", "edyth", "edit"]

# ── TTS Engine ────────────────────────────────────────────────────────────────

def _speak_edge_tts(text: str, voice: str = "en-US-AriaNeural"):
    """Use Microsoft Edge-TTS (free, high quality neural voice)."""
    import asyncio
    import edge_tts
    import subprocess
    import os

    async def _do_tts():
        clean = text.replace("[", "").replace("]", "").replace("*", "").strip()
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp = f.name
        communicate = edge_tts.Communicate(clean, voice)
        await communicate.save(tmp)
        return tmp

    try:
        loop = asyncio.new_event_loop()
        tmp_file = loop.run_until_complete(_do_tts())
        loop.close()

        # Play audio (Windows: use built-in player)
        subprocess.run(
            ["powershell", "-c", f'(New-Object Media.SoundPlayer "{tmp_file}").PlaySync()'],
            capture_output=True, timeout=30
        )
        os.unlink(tmp_file)
    except Exception as e:
        _speak_pyttsx3(text)  # fallback


def _speak_pyttsx3(text: str):
    """Fallback TTS using pyttsx3 (offline, robotic but works)."""
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 185)
        engine.setProperty("volume", 0.95)

        # Try to find a good voice
        voices = engine.getProperty("voices")
        for v in voices:
            if "zira" in v.name.lower() or "aria" in v.name.lower():
                engine.setProperty("voice", v.id)
                break

        clean = text.replace("[", "").replace("]", "").replace("*", "").strip()
        engine.say(clean)
        engine.runAndWait()
    except Exception as e:
        print(f"[TTS ERROR] {e}")


def speak(text: str, prefer_edge: bool = True):
    """Speak text using the best available TTS engine."""
    if prefer_edge:
        try:
            import edge_tts
            _speak_edge_tts(text)
            return
        except ImportError:
            pass
    _speak_pyttsx3(text)


# ── Always-On Listener ────────────────────────────────────────────────────────

class VoiceListener:
    """
    Continuously listens on the microphone.
    Fires callback when speech is detected (wake word optional).
    """

    def __init__(
        self,
        on_command: Callable[[str], None],
        require_wake_word: bool = True,
        energy_threshold: int = 300,
    ):
        self.on_command = on_command
        self.require_wake_word = require_wake_word
        self.energy_threshold = energy_threshold

        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = energy_threshold
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._mic: Optional[sr.Microphone] = None
        self._audio_queue = queue.Queue()
        self.is_speaking = False   # Set True while TTS is playing to avoid feedback
        self.status = "idle"       # idle | listening | processing

    def start(self):
        """Start the always-on listening loop in a background thread."""
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop listening."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    def _listen_loop(self):
        """The main always-on loop using Recognizer.listen_in_background."""
        mic = sr.Microphone()
        
        with mic as source:
            # Calibrate for ambient noise once at start
            self.recognizer.adjust_for_ambient_noise(source, duration=1.5)

        # Background listening — fires callback on each detected utterance
        stop_fn = self.recognizer.listen_in_background(
            mic,
            self._audio_callback,
            phrase_time_limit=10
        )

        self.status = "listening"
        try:
            while self._running:
                time.sleep(0.1)
        finally:
            stop_fn(wait_joined=False)
            self.status = "idle"

    def _audio_callback(self, recognizer: sr.Recognizer, audio: sr.AudioData):
        """Called by background listener for each detected phrase."""
        if self.is_speaking:
            return  # Skip while EDITH is talking (avoid feedback loop)

        self.status = "processing"
        try:
            text = recognizer.recognize_google(audio, language="en-US").lower().strip()
        except sr.UnknownValueError:
            self.status = "listening"
            return
        except sr.RequestError as e:
            self.status = "listening"
            return

        if not text:
            self.status = "listening"
            return

        # Wake word detection
        if self.require_wake_word:
            triggered = False
            for wake in WAKE_WORDS:
                if wake in text:
                    triggered = True
                    # Strip the wake word from the command
                    text = text.replace(wake, "").strip()
                    break
            if not triggered:
                self.status = "listening"
                return

        if text:
            # Fire command in separate thread so listener keeps going
            threading.Thread(
                target=self.on_command,
                args=(text,),
                daemon=True
            ).start()

        self.status = "listening"

    def set_mute_during_speech(self, muted: bool):
        """Call this before/after TTS to avoid feedback."""
        self.is_speaking = muted


# ── Standalone Speak Helper ───────────────────────────────────────────────────

def speak_async(text: str, listener: Optional[VoiceListener] = None):
    """Speak text without blocking, optionally muting listener during speech."""
    def _speak():
        if listener:
            listener.set_mute_during_speech(True)
        try:
            speak(text)
        finally:
            if listener:
                listener.set_mute_during_speech(False)

    t = threading.Thread(target=_speak, daemon=True)
    t.start()
    return t
