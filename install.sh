#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_NAME="Dictation"
PLIST_NAME="com.local.dictation"

echo "Installing dictation..."

# Check dependencies
if ! command -v sox &> /dev/null; then
    echo "Error: sox not found. Install with: brew install sox"
    exit 1
fi

if ! command -v uv &> /dev/null; then
    echo "Error: uv not found. Install from: https://docs.astral.sh/uv/"
    exit 1
fi

if ! command -v cmake &> /dev/null; then
    echo "Error: cmake not found. Install with: brew install cmake"
    exit 1
fi

# Clone and build whisper.cpp if needed
if [ ! -f "$SCRIPT_DIR/whisper.cpp/build/bin/whisper-cli" ]; then
    echo "Building whisper.cpp..."
    
    if [ ! -d "$SCRIPT_DIR/whisper.cpp" ]; then
        git clone https://github.com/ggerganov/whisper.cpp.git "$SCRIPT_DIR/whisper.cpp"
    fi
    
    cd "$SCRIPT_DIR/whisper.cpp"
    cmake -B build
    cmake --build build --config Release
    cd "$SCRIPT_DIR"
fi

# Download model if needed
MODEL="${1:-medium}"
mkdir -p "$SCRIPT_DIR/models"
if [ ! -f "$SCRIPT_DIR/models/ggml-${MODEL}.bin" ]; then
    echo "Downloading whisper $MODEL model..."
    curl -L -o "$SCRIPT_DIR/models/ggml-${MODEL}.bin" \
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-${MODEL}.bin"
fi

# Create default config if missing
if [ ! -f "$SCRIPT_DIR/config.json" ]; then
    cat > "$SCRIPT_DIR/config.json" << EOF
{
  "model": "$MODEL",
  "language": "en",
  "hotkey": "<cmd>+<shift>+;"
}
EOF
fi

# Install Python dependencies
echo "Installing Python dependencies..."
cd "$SCRIPT_DIR"
uv sync

# Create app bundle
echo "Creating app bundle..."
mkdir -p "$SCRIPT_DIR/$APP_NAME.app/Contents/MacOS"

cat > "$SCRIPT_DIR/$APP_NAME.app/Contents/Info.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>dictation</string>
    <key>CFBundleIdentifier</key>
    <string>$PLIST_NAME</string>
    <key>CFBundleName</key>
    <string>$APP_NAME</string>
    <key>CFBundleVersion</key>
    <string>1.0</string>
    <key>LSBackgroundOnly</key>
    <true/>
    <key>LSUIElement</key>
    <true/>
</dict>
</plist>
EOF

cat > "$SCRIPT_DIR/$APP_NAME.app/Contents/MacOS/dictation" << EOF
#!/bin/bash
cd "$SCRIPT_DIR"
exec $(which uv) run dictate.py
EOF

chmod +x "$SCRIPT_DIR/$APP_NAME.app/Contents/MacOS/dictation"

# Install launch agent
echo "Installing launch agent..."
mkdir -p "$HOME/Library/LaunchAgents"

cat > "$HOME/Library/LaunchAgents/$PLIST_NAME.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$PLIST_NAME</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/open</string>
        <string>-W</string>
        <string>$SCRIPT_DIR/$APP_NAME.app</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/dictation.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/dictation.err</string>
</dict>
</plist>
EOF

# Load the agent
launchctl unload "$HOME/Library/LaunchAgents/$PLIST_NAME.plist" 2>/dev/null || true
launchctl load "$HOME/Library/LaunchAgents/$PLIST_NAME.plist"

echo ""
echo "Done! Dictation is now running."
echo ""
echo "IMPORTANT: Grant Accessibility permission to Dictation.app"
echo "  System Settings → Privacy & Security → Accessibility"
echo "  Add: $SCRIPT_DIR/$APP_NAME.app"
echo ""
echo "Config: $SCRIPT_DIR/config.json"
echo "Hotkey: Cmd+Shift+; (change in config.json)"
