#!/bin/bash

# Generate PNG icons from SVG
# Requires ImageMagick or similar tool

echo "Generating extension icons..."

if command -v convert &> /dev/null; then
    # Using ImageMagick
    convert -background none -size 16x16 icon.svg icon16.png
    convert -background none -size 48x48 icon.svg icon48.png
    convert -background none -size 128x128 icon.svg icon128.png
    echo "✓ Icons generated with ImageMagick"
elif command -v sips &> /dev/null; then
    # Using macOS sips (fallback)
    echo "Using sips to create placeholder icons..."
    # Create simple colored squares as placeholders
    sips -z 16 16 -s format png icon.svg --out icon16.png 2>/dev/null || {
        # If sips doesn't work with SVG, create simple placeholder
        echo "Creating simple placeholder icons..."
        # We'll use the emoji in the manifest instead
        touch icon16.png icon48.png icon128.png
    }
else
    echo "⚠️  No image conversion tool found."
    echo "Options:"
    echo "1. Install ImageMagick: brew install imagemagick"
    echo "2. Use online tool to convert icon.svg to PNG (16x16, 48x48, 128x128)"
    echo "3. Extension will work without icons (uses browser default)"
fi

