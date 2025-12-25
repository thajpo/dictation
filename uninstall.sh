#!/bin/bash

PLIST_NAME="com.local.dictation"

echo "Uninstalling dictation..."

# Stop and remove launch agent
launchctl unload "$HOME/Library/LaunchAgents/$PLIST_NAME.plist" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$PLIST_NAME.plist"

echo "Done. Launch agent removed."
echo "You can delete this folder to fully remove dictation."
