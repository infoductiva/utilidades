# ⚡ Silent Installer

[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)](https://github.com/infoductiva/utilidades/releases/tag/silent-installer-v1.0.0)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![winget](https://img.shields.io/badge/winget-Windows%20Package%20Manager-0078D6?logo=windows&logoColor=white)](#)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-yellow)](../../LICENSE)

Instalador masivo de aplicaciones para Windows usando **winget**. Lee una lista de IDs desde `apps.txt`, las instala silenciosamente y permite exportar las aplicaciones ya instaladas de vuelta al archivo. Ideal para configurar un PC nuevo en minutos.

![GUI de Silent Installer](./screenshots/gui.png)

---

## ✨ Características

- 📥 **Instalación por lotes** desde `apps.txt` (un ID de winget por línea, admite comentarios con `#`).
- 🤫 **Modo silencioso**: usa `--silent`, `--accept-package-agreements` y `--disable-interactivity` para minimizar prompts.
- 🔁 **Idempotente**: se consideran éxitos los códigos de winget `0`, `-1978335135` (ya instalada) y `-1978335189` (sin actualización disponible). Puedes ejecutarlo N veces con resultado coherente.
- ✅ **Casilla "Actualizar a la última versión"**: decide si actualizar las apps ya instaladas (`--no-upgrade` cuando está desmarcada, comportamiento por defecto).
- 📊 **Barra de progreso** y contadores de instaladas/fallidas en tiempo real.
- ⏱️ **Tiempo transcurrido y restante** estimados dinámicamente.
- 📤 **Exportación** con barra indeterminada y mensajes de estado: vuelca todas las apps instaladas a `apps.txt` con un solo clic.
- 🧵 **Threading**: instalación y exportación corren en segundo plano sin congelar la ventana.
- 🗂️ **`apps.txt` junto al `.exe`**: fix de PyInstaller para que no se cree en `%TEMP%`.
- 📦 **Ejecutable disponible** en [Releases](https://github.com/infoductiva/utilidades/releases).

---

## 📥 Descarga

### Opción 1: Ejecutable (.exe) — recomendado para usuarios finales

1. Ve a la [última release](https://github.com/infoductiva/utilidades/releases/tag/silent-installer-v1.0.0).
2. Descarga `SilentInstaller-v1.0.0-Windows.zip`.
3. Descomprime en cualquier carpeta.
4. Doble clic en `SilentInstaller.exe`.

> ⚠️ **SmartScreen**: al no estar firmado digitalmente, Windows puede advertir. Pulsa **"Más información → Ejecutar de todas formas"**. Todo el código es de código abierto, puedes revisarlo antes de ejecutarlo.

### Opción 2: Desde el código fuente

git clone https://github.com/infoductiva/utilidades.git  
cd utilidades/utiles-windows/silent-installer  
pip install -r requirements.txt  
python silent_installer.py  

---

## 🖥️ Uso
1. Preparar la lista
Edita apps.txt con un ID de winget por línea. Puedes buscar IDs con:  
winget search <nombre-de-la-app>  

Ejemplo de apps.txt:   
Google.Chrome  
Microsoft.VisualStudioCode  
Git.Git  
VideoLAN.VLC  
7zip.7zip  
Microsoft.PowerToys  

2. Instalar todo  
Pulsa INSTALAR TODO. La barra avanza, el contador muestra instaladas/fallidas y al final aparece un resumen.  

3. Exportar las apps instaladas  
Pulsa EXPORTAR INSTALADAS. El programa:  
1. Ejecuta winget export a un JSON temporal.  
2. Parsea el JSON y extrae los PackageIdentifier.  
3. Sobrescribe apps.txt con la lista ordenada.  
4. Limpia el JSON temporal automáticamente.  

Durante la exportación verás la barra en modo indeterminado y mensajes de estado en tiempo real.  

## ✅ Casilla "Actualizar a la última versión"
Debajo de la barra de progreso hay una casilla que controla el comportamiento con las apps ya instaladas:  

Estado	Flag aplicado	Comportamiento  
❌ Desmarcada (por defecto)	--no-upgrade	Solo instala lo que falta. Si ya está instalada, no toca la versión actual.  
✅ Marcada	(sin flag)	Si ya está instalada, intenta actualizarla a la última versión disponible.  
En ambos modos, si la app ya está en el estado deseado, se cuenta como éxito, no como fallo.  

## 💡 Recomendación:  
mantén la casilla desmarcada en equipos de producción o cuando quieras preservar versiones concretas. Márcala cuando quieras "poner al día" un PC de una sola pasada.

## 🧠 Cómo funciona (resumen técnico)
Comando de instalación por app  
winget install --id <ID> -e --silent \  
  --accept-package-agreements \  
  --accept-source-agreements \  
  --disable-interactivity \  
  [--no-upgrade]  
  
-e (o --exact): coincidencia exacta del ID (evita instalar otra app con nombre similar).  
--silent: pide a los instaladores que no muestren ventanas (algunos lo ignoran).  
--disable-interactivity: sin prompts interactivos.  
--no-upgrade: solo cuando la casilla está desmarcada.  

## Códigos de salida de winget
Winget no usa solo 0 para el éxito. Tratamos como éxito:  

Código	Significado  
0	Instalación correcta.  
-1978335135 (0x8A150061)	Ya instalada (--no-upgrade).  
-1978335189 (0x8A15002B)	Sin actualización disponible (con casilla marcada).  
Este es el mecanismo que hace el programa idempotente.  

## Fix de PyInstaller (sys.executable)
Cuando se empaqueta con --onefile, el .exe se descomprime a %TEMP%\_MEIxxxxx en cada arranque. Por eso __file__ apunta a esa carpeta temporal y no al directorio del .exe. Solución:  

def get_base_dir():  
    if getattr(sys, 'frozen', False):  
        return os.path.dirname(sys.executable)  
    return os.path.dirname(os.path.abspath(__file__))  
    
## Hilos y actualización de GUI
Tanto la instalación como la exportación corren en threading.Thread. Las actualizaciones de widgets se hacen con self.after(0, ...) porque Tkinter no es thread-safe.  

Durante un proceso largo se deshabilitan el otro botón y la casilla de actualización para evitar cambios de estado incoherentes.  

## 🛠️ Compilar tu propio .exe
pip install customtkinter pyinstaller  
pyinstaller --onefile --windowed --name "SilentInstaller" --clean silent_installer.py  
El ejecutable queda en dist/SilentInstaller.exe. Al ejecutarlo, apps.txt se crea junto al .exe (gracias al helper get_base_dir()).  

## 📁 Estructura del proyecto
silent-installer/  
├── silent_installer.py   # Código fuente principal (comentado por bloques)  
├── requirements.txt      # Dependencias  
├── apps.txt              # Lista de ejemplo  
├── README.md             # Este archivo  
├── LICENSE               # Licencia MIT  
└── screenshots/  
    └── gui.png           # Captura de la interfaz  
    
## 🐛 Problemas conocidos
1. winget no disponible: instala "App Installer" desde Microsoft Store.  
2. Algunas apps piden permisos de administrador: se contarán como fallidas sin romper el proceso. Vuelve a ejecutar el .exe como admin para esas concretas.  
3. Instaladores que no soportan --silent: mostrarán su ventana normal. El proceso continúa con la siguiente app cuando el instalador termina.  
4. Python 3.14 con CustomTkinter: usa Python 3.11 o 3.12 para compilar el .exe si encuentras glitches visuales. 

## 📄 Licencia
MIT. Consulta LICENSE.

## 👤 Autor  
**Infoductiva**  
🐙 GitHub: [`@infoductiva`](https://github.com/infoductiva)  
📺 YouTube: [`@INFODUCTIVA2`](https://www.youtube.com/INFODUCTIVA2?sub_confirmation=1)  
TT TikTok: [`@infoductiva`](https://www.tiktok.com/@infoductiva)  

⭐ Si te resultan útiles, ¡déjale una estrella al repo!
