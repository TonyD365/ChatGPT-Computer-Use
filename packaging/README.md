# Packaging

- `chatgpt_computer_use.spec` — shared PyInstaller spec used by all build scripts.
- `icon.svg` — source icon concept. Generate platform icons before building:

## macOS (.icns)
```bash
mkdir icon.iconset
for s in 16 32 64 128 256 512; do
  sips -z $s $s icon-1024.png --out icon.iconset/icon_${s}x${s}.png
  sips -z $((s*2)) $((s*2)) icon-1024.png --out icon.iconset/icon_${s}x${s}@2x.png
done
iconutil -c icns icon.iconset -o icon.icns
```
(Render `icon.svg` to `icon-1024.png` first, e.g. with `rsvg-convert` or Inkscape.)

## Windows (.ico)
Render `icon.svg` to PNGs and combine, e.g. with ImageMagick:
```bash
magick icon-256.png icon-128.png icon-64.png icon-32.png icon-16.png icon.ico
```

The branding is always **ChatGPT Computer Use**. The word "Universe" refers only
to the universal-architecture build concept and never appears in the icon or UI.
