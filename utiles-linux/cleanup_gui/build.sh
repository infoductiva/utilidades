#!/bin/bash
# build.sh - Genera un ejecutable único de cleanup_gui.py usando PyInstaller
# Uso: ./build.sh  (con el venv activado)

set -e  # Detener el script si ocurre cualquier error

# Moverse a la carpeta del script (funciona aunque se llame desde otro sitio)
cd "$(dirname "$0")"

echo "🔧 Instalando/verificando dependencias..."
pip install -r requirements.txt

echo "📦 Generando ejecutable con PyInstaller..."
# --onefile         → un único binario autocontenido
# --windowed        → sin consola (app GUI)
# --clean           → limpia caché previa de PyInstaller
# --collect-data    → imprescindible: incluye fuentes y temas de customtkinter
# --hidden-import   → asegura que darkdetect (import dinámico) se incluya
pyinstaller --onefile --windowed --clean \
    --name cleanup_gui \
    --collect-data customtkinter \
    --hidden-import darkdetect \
    cleanup_gui.py

echo ""
echo "✅ Ejecutable creado en: ./dist/cleanup_gui"
ls -lh dist/cleanup_gui
