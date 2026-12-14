# 💾 Backup Scheduler

[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)](https://github.com/infoductiva/utilidades/releases/tag/backup-scheduler-v1.0.0)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-yellow)](../../LICENSE)

Copia de seguridad automática con **marca de tiempo** para Windows. Selecciona carpeta origen y destino, pulsa el botón, y el programa crea una subcarpeta con el timestamp actual, copia todo el contenido y guarda un log JSON con el resultado.

> **"Deja de perder tus archivos": no sobrescribe nunca, registra cada operación, y sigue copiando aunque falle un archivo suelto.**

![GUI de Backup Scheduler](./screenshots/gui.png)

---

## ✨ Características

- 🗂️ **Carpeta con marca de tiempo**: cada backup es una carpeta `nombre_backup_2025-01-15_14-30-00/` única. Nunca sobrescribe.
- 📊 **Barra de progreso real**: primera pasada de enumeración para calcular el porcentaje exacto, no una estimación.
- ⏱️ **Tiempo transcurrido y restante** calculados dinámicamente.
- 🛑 **Cancelación cooperativa**: se detiene entre archivos, nunca a mitad de un `copy2` (integridad garantizada).
- 📝 **Log JSON por copia**: fuente, destino, archivos copiados, errores, duración, `error_details`. Se escribe incluso si se cancela.
- 🔒 **Validación de rutas**: evita que el destino esté dentro del origen (bucle infinito).
- 💾 **Persistencia de configuración**: recuerda las carpetas elegidas en `config.json`.
- 🧵 **Threading**: la copia corre en segundo plano sin congelar la ventana.
- 📦 **Ejecutable disponible** en [Releases](https://github.com/infoductiva/utilidades/releases).

---

## 📥 Descarga

1. Ve a la [última release](https://github.com/infoductiva/utilidades/releases/tag/backup-scheduler-v1.0.0).
2. Descarga `BackupScheduler-v1.0.0-Windows.zip`.
3. Descomprime y ejecuta `BackupScheduler.exe`.

> ⚠️ **SmartScreen**: al no estar firmado, Windows puede advertir. Pulsa **"Más información → Ejecutar de todas formas"**.

---

## 🖥️ Uso

1. Pulsa **Elegir...** en origen y selecciona la carpeta que quieres respaldar.
2. Pulsa **Elegir...** en destino y selecciona dónde guardar el backup.
3. Pulsa **INICIAR COPIA**.
4. Observa la barra, los contadores y los tiempos.
5. Al terminar, el resultado queda registrado en `logs/backup_<timestamp>.json`.

> 💡 La configuración se recuerda entre sesiones: la próxima vez no tienes que volver a seleccionar las carpetas.

### Ejemplo de log

```json
{
  "timestamp": "2025-01-15_14-30-00",
  "source": "C:\\Users\\Yo\\Documentos",
  "backup_path": "D:\\Backups\\Documentos_backup_2025-01-15_14-30-00",
  "total_files": 1523,
  "copied_files": 1523,
  "errors": 0,
  "total_bytes": 892341760,
  "copied_bytes": 892341760,
  "duration_seconds": 142.31,
  "cancelled": false,
  "error_details": []
}
```

---

## 🧠 Cómo funciona (resumen técnico)

### Patrón de dos pasadas
1. Enumeración (os.walk): cuenta archivos y bytes totales.
2. Copia (shutil.copy2): copia uno a uno mostrando progreso real.

Sin la primera pasada, la barra no podría mostrar un porcentaje exacto.

### shutil.copy2 vs shutil.copy
- shutil.copy: contenido + permisos.
- shutil.copy2: contenido + permisos + metadatos (mtime, atime). Es lo correcto para un backup porque preserva las fechas originales de los archivos.

### Carpeta con timestamp
```python
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
backup_name = f"{src_name}_backup_{timestamp}"
```

Garantiza que cada ejecución crea una carpeta nueva. Nunca se sobrescriben backups anteriores.

### Cancelación cooperativa
shutil.copy2 no se puede interrumpir a mitad sin riesgo de dejar el archivo corrupto. Por eso:

- Al pulsar CANCELAR, se activa cancel_requested = True.
- El bucle comprueba la bandera entre archivos, no durante la copia de uno.
- Se escribe log parcial con cancelled: true.

### Threading + actualización segura
La copia va en threading.Thread. La GUI se actualiza con self.after(0, ...) porque Tkinter no es thread-safe.

### Validación del destino
```python
if dst_abs == src_abs or dst_abs.startswith(src_abs + os.sep):
    return  # Evitar bucle infinito
```

Sin esta comprobación, copiar Documentos a Documentos\Backups haría que el backup se copiara dentro de sí mismo en bucle.

---

## 🛠️ Compilar tu propio .exe
``` bash
pip install customtkinter pyinstaller
pyinstaller --onefile --windowed --name "BackupScheduler" --clean backup_scheduler.py
```

El ejecutable queda en dist/BackupScheduler.exe. Al ejecutarlo, config.json, logs/ y las copias se gestionan junto al .exe.

---

## 📁 Estructura del proyecto
```text
backup-scheduler/
├── backup_scheduler.py
├── requirements.txt
├── README.md
├── LICENSE
└── screenshots/gui.png
```

---

## 💡 Ideas para ampliar
- **Programación**: usar schtasks de Windows para ejecutar el .exe cada día.
- **Backup incremental**: comparar mtime antes de copiar y saltar archivos sin cambios.
- **Verificación**: re-contar archivos en destino al terminar y avisar si no coinciden.
- **Exclusiones**: patrones tipo *.tmp, .git/, node_modules/.
- **Compresión**: usar zipfile para empaquetar el backup en un .zip.

---

## 📄 Licencia
MIT. Consulta [LICENSE](LICENSE).

---

## 👤 Autor  
**Infoductiva**  
🐙 GitHub: [`@infoductiva`](https://github.com/infoductiva)  
📺 YouTube: [`@INFODUCTIVA2`](https://www.youtube.com/INFODUCTIVA2?sub_confirmation=1)  
TT TikTok: [`@infoductiva`](https://www.tiktok.com/@infoductiva)  

⭐ Si te resultan útiles, ¡déjale una estrella al repo!

