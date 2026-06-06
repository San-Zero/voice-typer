✅ **Suggested phrasing:** *"Give me the project structure for this in Python with UV."* (Your question looks good — just a small clarification added for context!)

---

## 📁 Project Structure

Here's a clean UV-based Python project layout for this voice hotkey app:

```
voice-typer/
├── .venv/                          # Created by UV automatically
├── src/
│   └── voice_typer/
│       ├── __init__.py
│       ├── main.py                 # Entry point, wires everything together
│       ├── hotkey.py               # Global hotkey listener (pynput)
│       ├── audio.py                # Microphone capture (sounddevice)
│       ├── transcriber.py          # STT engine wrapper (faster-whisper)
│       ├── output.py               # Paste result to focused window (pyperclip)
│       └── tray.py                 # System tray icon (pystray)
├── models/                         # Store downloaded Whisper model weights here
│   └── .gitkeep
├── tests/
│   ├── test_audio.py
│   ├── test_transcriber.py
│   └── test_hotkey.py
├── .python-version                 # e.g. 3.12
├── pyproject.toml                  # UV/PEP 517 project config
├── uv.lock                         # UV lockfile (commit this)
└── README.md
```

---

## ⚙️ `pyproject.toml`

```toml
[project]
name = "voice-typer"
version = "0.1.0"
description = "Background hotkey-triggered voice-to-text app"
requires-python = ">=3.12"

dependencies = [
    "pynput>=1.7",
    "sounddevice>=0.5",
    "numpy>=2.0",
    "faster-whisper>=1.0",
    "pyperclip>=1.9",
    "pystray>=0.19",
    "Pillow>=10.0",       # required by pystray for tray icon rendering
]

[project.scripts]
voice-typer = "voice_typer.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/voice_typer"]
```

---

## 🚀 UV Commands to Get Started

```bash
# Create the project
uv init voice-typer
cd voice-typer

# Set Python version
echo "3.12" > .python-version

# Add dependencies
uv add pynput sounddevice numpy faster-whisper pyperclip pystray Pillow

# Run the app
uv run voice-typer

# Run a specific script during development
uv run python src/voice_typer/main.py
```

> For `faster-whisper` with **CUDA support**, you'll also need to install `nvidia-cublas-cu12` and `nvidia-cudnn-cu12` separately, or ensure your system CUDA toolkit is accessible. You can add them as optional dependencies later.

---

## 🧠 Module Responsibility Summary

- **`main.py`** — initializes all components, starts the tray icon and hotkey listener on separate threads
- **`hotkey.py`** — uses `pynput` to listen globally; calls a callback when the trigger combo is pressed/released
- **`audio.py`** — starts/stops microphone recording via `sounddevice`; returns a NumPy array or WAV bytes
- **`transcriber.py`** — loads the `faster-whisper` model once at startup; exposes a `transcribe(audio)` method
- **`output.py`** — takes the transcribed string and pastes it into the currently focused window
- **`tray.py`** — runs `pystray` with a simple menu (e.g. Show Status, Quit)

---

> 🔭 **You might also want to explore:**
> 1. How to configure **`uv` workspaces** if you later want to split the STT engine into a reusable separate package
> 2. How to add **`ruff`** and **`pyright`** to `pyproject.toml` as dev tools for linting and type checking in this UV project
> 3. How to write a **`Dockerfile`** or **Windows startup task** to auto-launch `voice-typer` silently on login