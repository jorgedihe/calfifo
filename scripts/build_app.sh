#!/bin/bash
# Construye calfifo.app como bundle nativo de macOS.
# El bundle llama al código en /Users/jorgedihe/Code/calfifo/ — no embebe nada.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$ROOT/build"
APP="$BUILD/calfifo.app"
ICNS="$ROOT/calfifo/assets/calfifo.icns"

if [ ! -f "$ICNS" ]; then
    echo "❌ Falta el icono: $ICNS"
    echo "   Ejecuta primero: python3 scripts/make_icon.py"
    exit 1
fi

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

# Icono
cp "$ICNS" "$APP/Contents/Resources/calfifo.icns"

# Info.plist
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>             <string>calfifo</string>
    <key>CFBundleDisplayName</key>      <string>calfifo</string>
    <key>CFBundleIdentifier</key>       <string>net.jorgedihe.calfifo</string>
    <key>CFBundleVersion</key>          <string>0.1.0</string>
    <key>CFBundleShortVersionString</key><string>0.1.0</string>
    <key>CFBundlePackageType</key>      <string>APPL</string>
    <key>CFBundleSignature</key>        <string>????</string>
    <key>CFBundleExecutable</key>       <string>calfifo</string>
    <key>CFBundleIconFile</key>         <string>calfifo</string>
    <key>LSMinimumSystemVersion</key>   <string>11.0</string>
    <key>NSHighResolutionCapable</key>  <true/>
    <key>NSRequiresAquaSystemAppearance</key><false/>
    <key>LSApplicationCategoryType</key><string>public.app-category.finance</string>
</dict>
</plist>
PLIST

# Launcher: encuentra python3 (preferencia pyenv shim) y lanza el módulo
cat > "$APP/Contents/MacOS/calfifo" <<'LAUNCHER'
#!/bin/bash
# Lanzador de calfifo.app
# Encuentra python3 y arranca el módulo desde el repo del usuario.

set -e
REPO="/Users/jorgedihe/Code/calfifo"

# Logs en ~/Library/Logs/calfifo.log para diagnóstico desde Console.app
LOG="$HOME/Library/Logs/calfifo.log"
mkdir -p "$(dirname "$LOG")"
exec >>"$LOG" 2>&1
echo "----- $(date '+%Y-%m-%d %H:%M:%S') launching calfifo -----"

# Buscar python3 (pyenv tiene prioridad; usuario ya lo usa para PyQt5)
PY=""
for candidate in \
    "$HOME/.pyenv/shims/python3" \
    "/opt/homebrew/bin/python3" \
    "/usr/local/bin/python3" \
    "/usr/bin/python3"
do
    if [ -x "$candidate" ]; then
        if "$candidate" -c "from PyQt5.QtCore import QT_VERSION_STR" 2>/dev/null; then
            PY="$candidate"
            break
        fi
    fi
done

if [ -z "$PY" ]; then
    osascript -e 'display alert "calfifo no puede arrancar" message "No se encontró un Python con PyQt5 instalado.\n\nInstala PyQt5:\n  pip3 install PyQt5"'
    exit 1
fi

echo "Python: $PY"
echo "Repo:   $REPO"

if [ ! -d "$REPO/calfifo" ]; then
    osascript -e "display alert \"calfifo no puede arrancar\" message \"Falta el código fuente en:\n$REPO\""
    exit 1
fi

cd "$REPO"
exec "$PY" -m calfifo
LAUNCHER

chmod +x "$APP/Contents/MacOS/calfifo"

# Refrescar el icono en LaunchServices (necesario en macOS para que se vea)
touch "$APP"

echo "✅ Bundle creado: $APP"
du -sh "$APP"
