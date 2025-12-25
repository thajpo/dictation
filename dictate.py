#!/usr/bin/env python3
"""
Local speech-to-text using whisper.cpp.
Press hotkey to record, press again to transcribe and paste.
"""

import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from pynput import keyboard

# Paths
SCRIPT_DIR = Path(__file__).parent.resolve()
CONFIG_PATH = SCRIPT_DIR / "config.json"
WHISPER_CLI = SCRIPT_DIR / "whisper.cpp" / "build" / "bin" / "whisper-cli"
MODELS_DIR = SCRIPT_DIR / "models"

# Available models (name -> filename)
MODELS = {
    "tiny": "ggml-tiny.bin",
    "base": "ggml-base.bin",
    "small": "ggml-small.bin",
    "medium": "ggml-medium.bin",
    "large": "ggml-large.bin",
}

DEFAULT_CONFIG = {
    "model": "medium",
    "language": "en",
    "hotkey": "<cmd>+<shift>+;",
}


def load_config():
    """Load config from file, creating default if missing."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            user_config = json.load(f)
        # Merge with defaults
        return {**DEFAULT_CONFIG, **user_config}
    else:
        # Create default config
        with open(CONFIG_PATH, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return DEFAULT_CONFIG.copy()


CONFIG = load_config()


def get_model_path():
    """Get path to the configured model."""
    model_name = CONFIG["model"]
    if model_name not in MODELS:
        print(f"Unknown model: {model_name}. Using medium.")
        model_name = "medium"
    return MODELS_DIR / MODELS[model_name]


def find_sox():
    """Find sox binary, checking common locations."""
    path = shutil.which("sox")
    if path:
        return path
    for loc in ["/opt/homebrew/bin/sox", "/usr/local/bin/sox"]:
        if Path(loc).exists():
            return loc
    return "sox"


SOX_PATH = find_sox()


def play_sound(name: str):
    """Play a system sound."""
    subprocess.Popen(
        ["afplay", f"/System/Library/Sounds/{name}.aiff"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def paste_to_active_app():
    """Paste clipboard into the currently active application using AppleScript."""
    script = """
    tell application "System Events"
        keystroke "v" using command down
    end tell
    """
    subprocess.run(["osascript", "-e", script], check=False)


# State
recording = False
sox_process = None
audio_file = None


def start_recording():
    global recording, sox_process, audio_file

    if recording:
        return

    # Create temp file for audio
    fd, audio_file = tempfile.mkstemp(suffix=".wav")
    os.close(fd)

    print("Recording... (press Cmd+Shift+; again to stop)")
    play_sound("Blow")  # Start recording sound

    # Start sox recording: 16kHz mono (whisper requirements)
    sox_process = subprocess.Popen(
        [SOX_PATH, "-q", "-d", "-r", "16000", "-c", "1", "-b", "16", audio_file],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    recording = True


def stop_recording_and_transcribe():
    global recording, sox_process, audio_file

    if not recording:
        return

    print("Stopping recording...")
    play_sound("Bottle")  # Stop recording sound

    # Stop sox
    if sox_process:
        sox_process.terminate()
        sox_process.wait()
        sox_process = None

    recording = False

    if not audio_file or not Path(audio_file).exists():
        print("No audio file found")
        return

    print("Transcribing...")

    # Run whisper
    result = subprocess.run(
        [
            str(WHISPER_CLI),
            "-m",
            str(get_model_path()),
            "-f",
            audio_file,
            "--no-timestamps",
            "-l",
            CONFIG["language"],
        ],
        capture_output=True,
        text=True,
    )

    # Clean up audio file
    Path(audio_file).unlink(missing_ok=True)

    if result.returncode != 0:
        print(f"Whisper error: {result.stderr}")
        return

    # Extract transcription (whisper outputs extra info, we want just the text)
    lines = result.stdout.strip().split("\n")
    # Filter out whisper's status lines, keep actual transcription
    text = " ".join(
        line.strip()
        for line in lines
        if line.strip() and not line.startswith("whisper_") and not line.startswith("[")
    )

    if not text:
        print("No speech detected")
        return

    # Copy to clipboard
    subprocess.run(["pbcopy"], input=text.encode(), check=True)
    print(f"Copied to clipboard: {text[:100]}{'...' if len(text) > 100 else ''}")

    # Auto-paste into active application
    paste_to_active_app()


def on_hotkey():
    """Toggle recording on/off."""
    if recording:
        # Run in thread to not block the hotkey listener
        threading.Thread(target=stop_recording_and_transcribe).start()
    else:
        start_recording()


def main():
    # Verify paths
    if not WHISPER_CLI.exists():
        print(f"Error: whisper-cli not found at {WHISPER_CLI}")
        print("Make sure whisper.cpp is built")
        return 1

    model_path = get_model_path()
    if not model_path.exists():
        print(f"Error: Model not found at {model_path}")
        print(f"Run: ./install.sh to download, or change model in config.json")
        return 1

    print(
        f"Dictation ready! (model: {CONFIG['model']}, language: {CONFIG['language']})"
    )
    print(f"Hotkey: {CONFIG['hotkey']}")
    print("Press Ctrl+C to quit")
    print()

    # Set up hotkey listener
    hotkey = keyboard.HotKey(keyboard.HotKey.parse(CONFIG["hotkey"]), on_hotkey)

    def on_press(key):
        hotkey.press(listener.canonical(key))

    def on_release(key):
        hotkey.release(listener.canonical(key))

    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
