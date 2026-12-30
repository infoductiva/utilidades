# 🧹 Cleanup GUI

Herramienta gráfica para **limpiar logs antiguos, archivos temporales y la caché de APT** en sistemas Linux basados en Debian/Ubuntu (Linux Mint, Ubuntu, Debian...).

![Versión](https://img.shields.io/badge/versión-1.0.0-blue)
![Licencia](https://img.shields.io/badge/licencia-MIT-green)
![Plataforma](https://img.shields.io/badge/plataforma-Linux-orange)

---

## ✨ Características

- 🖥️ **Interfaz gráfica moderna** con `customtkinter`.
- 🌗 **Selector de tema** (Sistema / Claro / Oscuro) y **detección automática** del tema del SO (compatible con LXAppearance, GTK, XFCE, GNOME, Cinnamon).
- 📊 **Barra de progreso** con porcentaje, tiempo transcurrido y tiempo restante estimado.
- 📝 **Área de información en tiempo real** con los mensajes del proceso.
- 🧹 **Limpieza selectiva** (puedes marcar/desmarcar cada tarea):
  - Logs antiguos (>30 días) en `/var/log`
  - Archivos temporales en `/tmp`
  - Caché de APT (`apt-get clean`)
- ⚡ **Hilo en segundo plano** para no bloquear la interfaz.
- 📦 **Ejecutable autocontenido** disponible en [Releases](../../releases).

---

## 🚀 Uso rápido

### Opción A — Ejecutable (recomendado)

Descarga el binario `cleanup_gui` desde la sección [Releases](../../releases), dale permisos de ejecución y lánzalo con `sudo`:

```bash
chmod +x cleanup_gui
xhost +SI:localuser:root      # permite abrir ventanas como root
sudo -E ./cleanup_gui
```

### Opción B — Desde el código fuente (con venv)

```bash
git clone https://github.com/infoductiva/utilidades.git
cd utilidades/utiles-linux/cleanup_gui

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

xhost +SI:localuser:root
sudo -E $(which python) cleanup_gui.py
```

### 🛠️ Generar tu propio ejecutable

```bash
./build.sh
```

---

## ⚠️ Requisitos

- Sistema: Linux basado en Debian/Ubuntu (Linux Mint, Ubuntu, Debian, Pop!_OS...).
- Permisos: sudo (necesario para borrar archivos en /var/log y /var/cache/apt).
- Entorno gráfico: cualquier servidor X11 o Wayland/XWayland.
- Para ejecutar desde código: Python 3.10+ y python3-venv.

---

## 🧠 Cómo funciona

```text
**Archivo**         **Descripción**
cleanup.py          **Script principal:** GUI + lógica de limpieza + detección de tema.
requirements.txt    **Dependencias:** customtkinter y pyinstaller.
build.sh            Script que genera el ejecutable con PyInstaller.
```

---

## Detalles técnicos interesantes

- **Thread-safe:** las actualizaciones de UI desde el hilo de limpieza se programan con self.after(0, ...), porque Tkinter no es thread-safe.
- **Detección de tema con sudo:** como sudo cambia ~ a /root, usamos SUDO_USER para localizar el HOME real del usuario y leer sus archivos GTK (~/.gtkrc-2.0, ~/.config/gtk-3.0/settings.ini, LXAppearance...).
- **Repintado forzado** del CTkTextbox tras deshabilitar el widget (bug conocido).

---

## 📺 Contenido relacionado

- 🎬 **Vídeo explicativo (YouTube)** — (próximamente)
- 📱 **Short vertical** — (próximamente)

---

## 👤 Autor
**infoductiva**

- GitHub: [`@infoductiva`](https://github.com/infoductiva)
- Repositorio: [`utilidades`](../../)

---

## 📄 Licencia

MIT © infoductiva
