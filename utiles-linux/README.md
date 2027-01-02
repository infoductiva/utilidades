# 🐧 Utilidades para Linux

Colección de scripts y herramientas para **administración de sistemas Linux**, pensadas principalmente para **Debian / Ubuntu y derivados** (Linux Mint, Pop!_OS, etc.), con interfaces modernas, ejecutables listos para usar y código abierto para que puedas aprender y modificarlos.

**Muy recomendable:** Ver los vídeos relacionados con cada utilidad. Están disponibles en el canal de YouTube @INFODUCTIVA2.

---

## 📦 Utilidades disponibles

| Utilidad | Descripción | Descarga | Tutorial |
|---|---|---|---|
| [**Cleanup GUI**](./cleanup_gui/) | Limpieza gráfica del sistema: logs antiguos, archivos temporales y caché de APT. Barra de progreso, tiempos y selector de tema claro/oscuro. | [⬇️ binario](https://github.com/infoductiva/utilidades/releases/tag/cleanup-gui-v1.0.0) | [💻](https://youtu.be/HjLzh2uUjWo) |

---

## 🚀 Cómo descargar un ejecutable

1. Ve a la pestaña **[Releases](../../releases)** del repositorio.
2. Busca la herramienta que quieras (por ejemplo, `cleanup-gui-v1.0.0`).
3. Descarga el binario `cleanup_gui` (Linux).
4. Dale permisos de ejecución y ejecútalo:

```bash
chmod +x cleanup_gui
xhost +SI:localuser:root
sudo -E ./cleanup_gui
```
> ⚠️ **Aviso**: Cleanup GUI necesita permisos de `sudo` para borrar archivos en `/var/log` y `/var/cache/apt`. `xhost +SI:localuser:root` permite temporalmente que `root` abra ventanas en tu sesión gráfica (se resetea al cerrar sesión).

---

## 🛠️ Compilar desde el código fuente

Cada utilidad tiene su propio README con instrucciones específicas. Como referencia general:

```bash
git clone https://github.com/infoductiva/utilidades.git
cd utilidades/utiles-linux/cleanup_gui
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
sudo -E $(which python) cleanup_gui.py
```

Para generar el ejecutable:
```bash
./build.sh
# resultado: ./dist/cleanup_gui
```

---

## 📄 Licencia
Distribuido bajo licencia MIT. Consulta [`../LICENSE`](LICENSE) para más información.


## 👤 Autor  
**Infoductiva**  
🐙 GitHub: [`@infoductiva`](https://github.com/infoductiva)  
📺 YouTube: [`@INFODUCTIVA2`](https://www.youtube.com/INFODUCTIVA2?sub_confirmation=1)  
TT TikTok: [`@infoductiva`](https://www.tiktok.com/@infoductiva)  

⭐ Si te resultan útiles, ¡déjale una estrella al repo!

---

