# Dictation

Local speech-to-text for macOS using [whisper.cpp](https://github.com/ggerganov/whisper.cpp). Runs entirely on your machine.

Press `Cmd+Shift+;` to record, press again to stop. Transcription gets pasted into the active app.

## Install

```bash
brew install sox cmake
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone https://github.com/thajpo/dictation.git
cd dictation
./install.sh
```

Or with a specific model:

```bash
./install.sh small   # faster, less accurate
./install.sh medium  # default, balanced
./install.sh large   # slower, more accurate
```

After install, grant Accessibility permission:

**System Settings → Privacy & Security → Accessibility → add Dictation.app**

## Config

Settings live in `config.json`:

```json
{
  "model": "medium",
  "language": "en",
  "hotkey": "<cmd>+<shift>+;"
}
```

| Option | Values | Notes |
|--------|--------|-------|
| `model` | `tiny`, `base`, `small`, `medium`, `large` | Larger = slower but more accurate. You'll need to download the model first (see below). |
| `language` | `en`, `es`, `fr`, `de`, `ja`, etc. | Use `auto` for auto-detection. |
| `hotkey` | pynput format | Modifiers: `<cmd>`, `<ctrl>`, `<alt>`, `<shift>` |

After changing config, restart the service:

```bash
launchctl unload ~/Library/LaunchAgents/com.local.dictation.plist
launchctl load ~/Library/LaunchAgents/com.local.dictation.plist
```

### Downloading other models

```bash
# Example: download the small model
curl -L -o models/ggml-small.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin
```

Then set `"model": "small"` in config.json.

## Uninstall

```bash
./uninstall.sh
```

## Logs

```bash
tail -f /tmp/dictation.log
tail -f /tmp/dictation.err
```

## License

MIT
