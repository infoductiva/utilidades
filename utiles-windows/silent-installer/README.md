# ⚡ Silent Installer

[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)](https://github.com/infoductiva/utilidades/releases/tag/silent-installer-v1.0.0)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![winget](https://img.shields.io/badge/winget-Windows%20Package%20Manager-0078D6?logo=windows&logoColor=white)](#)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)

Instalador masivo de aplicaciones para Windows usando **winget**. Lee una lista de IDs desde `apps.txt`, las instala silenciosamente y permite exportar las aplicaciones ya instaladas de vuelta al archivo.

![GUI de Silent Installer](./screenshots/gui.png)

---

## ✨ Características

- 📥 **Instalación por lotes** desde `apps.txt` (un ID de winget por línea).
- 🤫 **Modo silencioso**: usa `--silent`, `--accept-package-agreements` y `--disable-interactivity` para evitar prompts.
- 📊 **Barra de progreso** y contadores de instaladas/fallidas en tiempo real.
- ⏱️ **Tiempo transcurrido y restante** estimados.
- 📤 **Exportación**: botón para volcar todas las apps instaladas a `apps.txt` usando `winget export`.
- 🧵 **Threading**: la instalación corre en segundo plano sin congelar la ventana.
- 📦 **Ejecutable disponible** en [Releases](https://github.com/infoductiva/utilidades/releases).

---

## 📥 Descarga

1. Ve a la [última release](https://github.com/infoductiva/utilidades/releases/tag/silent-installer-v1.0.0).
2. Descarga `SilentInstaller-v1.0.0-Windows.zip`.
3. Descomprime y ejecuta `SilentInstaller.exe`.

> ⚠️ **SmartScreen**: al no estar firmado, Windows puede advertir. Pulsa **“Más información → Ejecutar de todas formas”**.

---

## 🖥️ Uso

1. Edita `apps.txt` con los IDs de winget que quieras instalar (o usa el botón **EXPORTAR INSTALADAS** para generarlo desde tu PC actual).
2. Pulsa **INSTALAR TODO**.
3. Observa el progreso. Al final aparecerá un resumen.

---

## 🧠 Cómo funciona

- Cada ID se instala con: `winget install --id <ID> -e --silent --accept-package-agreements --accept-source-agreements --disable-interactivity`.
- La exportación ejecuta `winget export -o temp.json` y parsea el JSON para extraer los `PackageIdentifier`.
- Se usa `subprocess.CREATE_NO_WINDOW` para que no aparezcan consolas negras.

---

## 🐛 Notas técnicas (para curiosos)

- **¿Dónde se guarda `apps.txt`?** Junto al `.exe` o al `.py`, nunca en `%TEMP%`. PyInstaller con `--onefile` extrae el código a una carpeta temporal, por eso usamos `sys.executable` cuando `sys.frozen` es `True`.
- **¿Por qué la exportación es indeterminada?** `winget export` no reporta progreso granular. Se usa `progress_bar.start()` (modo indeterminado) mientras dura.
- **¿Por qué el botón se deshabilita durante la exportación?** Para evitar ejecuciones concurrentes que colisionen escribiendo el mismo `apps.txt`.

---

## 📄 Licencia

MIT. Consulta [LICENSE](../../LICENSE).
