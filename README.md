# 🧰 Mis Utilidades

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![Linux](https://img.shields.io/badge/Linux-Compatible-FCC624?logo=linux&logoColor=black)](#)
[![Releases](https://img.shields.io/github/v/release/infoductiva/utilidades?label=última%20release&color=brightgreen)](https://github.com/infoductiva/utilidades/releases)
[![Stars](https://img.shields.io/github/stars/infoductiva/utilidades?style=social)](https://github.com/infoductiva/utilidades/stargazers)

Colección **Infoductiva** de utilidades y scripts para **Windows 10/11** y **Linux**, con interfaces modernas, ejecutables listos para usar y código abierto para que puedas aprender y modificarlos.

**Muy recomendable:** Ver los vídeos relacionados con cada utilidad. Están disponibles en el canal de YouTube @INFODUCTIVA2.

---

## 📦 Utilidades disponibles

### 🧰 Windows 10/11 → [`utiles-windows/`](./utiles-windows/)

| Utilidad | Descripción | Descarga | Tutorial |
|---|---|---|---|
| [**CleanTemp**](./utiles-windows/clean-temp/) | Limpiador de archivos temporales con GUI, barra de progreso y cálculo de espacio liberado. | [⬇️ .exe](https://github.com/infoductiva/utilidades/releases/tag/clean-temp-v1.0.0) | [📱](https://youtube.com/shorts/i27ytnD4GCg?feature=share) [💻](https://youtu.be/jvvbucbKwow) |
| [**SilentInstaller**](./utiles-windows/silent-installer/) | Instalador y Actualizador masivo con winget. | [⬇️ .exe](https://github.com/infoductiva/utilidades/releases/tag/silent-installer-v1.0.0) | [📱](https://youtube.com/shorts/tf6-C5dt1T0?feature=share) [💻](https://youtu.be/MthLeaZpp1A) |
| [**Backup Scheduler**](./utiles-windows/backup-scheduler/) | Copia de seguridad con marca de tiempo y log JSON. | [⬇️ .exe](https://github.com/infoductiva/utilidades/releases/tag/backup-scheduler-v1.0.0) | [📱](https://youtube.com/shorts/lNEm5x4WPxs?feature=share) [💻](https://youtu.be/1FleG7IkEDU) |
| [**WiFi Password Exporter**](./utiles-windows/wifi-password-exporter/) | Extrae y exporta contraseñas Wi-Fi guardadas. | [⬇️ .exe](https://github.com/infoductiva/utilidades/releases/tag/wifi-password-exporter-v1.0.0) | [📱](https://youtube.com/shorts/u_eNNtE3RSE?feature=share) [💻](https://youtu.be/N0ICOr6I-KM) |

### 🐧 Linux → [`utiles-linux/`](./utiles-linux/)

| Utilidad | Descripción | Descarga | Tutorial |
|---|---|---|---|
| [**Cleanup GUI**](./utiles-linux/cleanup_gui/) | Limpieza gráfica del sistema: logs antiguos, archivos temporales y caché de APT. Barra de progreso, tiempos y selector de tema claro/oscuro. | [⬇️ binario](https://github.com/infoductiva/utilidades/releases/tag/cleanup-gui-v1.0.0) | [💻](https://youtu.be/HjLzh2uUjWo) |

---

## 🚀 Cómo descargar un ejecutable

1. Ve a la pestaña **[Releases](../../releases)** del repositorio.
2. Busca la herramienta que quieras (por ejemplo, `clean-temp-v1.0.0` o `cleanup-gui-v1.0.0`).
3. Descarga el archivo de la plataforma correspondiente (`Windows` o `Linux`).
4. Descomprime (si aplica) y ejecuta.

> ⚠️ **Aviso Windows SmartScreen**: los `.exe` no están firmados digitalmente. Si Windows muestra un aviso al abrirlos, pulsa **"Más información → Ejecutar de todas formas"**. Todo el código es de código abierto, puedes revisarlo antes de ejecutarlo.

> ⚠️ **Aviso Linux (Cleanup GUI)**: al necesitar permisos para borrar archivos en `/var/log` y `/var/cache/apt`, debe ejecutarse con `sudo`. Recomendado:
> ```bash
> xhost +SI:localuser:root
> sudo -E ./cleanup_gui
> ```

---

## 🛠️ Compilar desde el código fuente

Cada utilidad tiene su propio README con instrucciones específicas. Como referencia general:

```bash
git clone https://github.com/infoductiva/utilidades.git
cd utilidades/utiles-windows/clean-temp
pip install -r requirements.txt
python clean_temp.py
```

Para generar el ejecutable:
```bash
pyinstaller --onefile --windowed --name "CleanTemp" clean_temp.py
```

Para las utilidades Linux, consulta el README.md de cada una (por ejemplo, ['utiles-linux/cleanup_gui/README.md'](utiles-linux/cleanup_gui/README.md)).

---

## 📄 Licencia
Distribuido bajo licencia MIT. Consulta [`LICENSE`](LICENSE) para más información.

## 👤 Autor  
**Infoductiva**  
🐙 GitHub: [`@infoductiva`](https://github.com/infoductiva)  
📺 YouTube: [`@INFODUCTIVA2`](https://www.youtube.com/INFODUCTIVA2?sub_confirmation=1)  
TT TikTok: [`@infoductiva`](https://www.tiktok.com/@infoductiva)  

⭐ Si te resultan útiles, ¡déjale una estrella al repo!

---

