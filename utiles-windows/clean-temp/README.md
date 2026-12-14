# 🧹 CleanTemp

[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)](https://github.com/infoductiva/utilidades/releases/tag/clean-temp-v1.0.0)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-5.2%2B-1f6feb)](https://github.com/TomSchimansky/CustomTkinter)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-yellow)](../../LICENSE)

Limpiador de **archivos temporales del usuario** para Windows 10/11 con interfaz gráfica moderna, barra de progreso en tiempo real, cálculo de tiempo restante y resumen de espacio liberado.

![GUI de CleanTemp](./screenshots/gui.png)

---

## ✨ Características

- 🎨 **Interfaz moderna** con [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter): esquinas redondeadas, modo oscuro automático, botones con hover.
- 📊 **Barra de progreso** en tiempo real con porcentaje calculado sobre archivos reales.
- ⏱️ **Tiempo transcurrido y tiempo restante** estimados dinámicamente.
- 💾 **Contador de espacio liberado** en KB / MB / GB según magnitud.
- 🔒 **Limpieza segura**: solo toca la carpeta `%TEMP%` del usuario. **Ignora archivos en uso** por el sistema para evitar corrupción.
- 🧵 **Threading**: la limpieza corre en un hilo secundario para que la ventana no se congele.
- 📦 **Ejecutable disponible**: descarga el `.exe` sin necesidad de tener Python instalado.

---

## 📥 Descarga

### Opción 1: Ejecutable (.exe) — recomendado para usuarios finales

1. Ve a la [última release](https://github.com/infoductiva/utilidades/releases/tag/clean-temp-v1.0.0).  
2. Descarga `CleanTemp-v1.0.0-Windows.zip`.  
3. Descomprime en cualquier carpeta.  
4. Doble clic en `CleanTemp.exe`.  

> ⚠️ **SmartScreen**: si Windows muestra una advertencia, pulsa **"Más información → Ejecutar de todas formas"**. El código es abierto, puedes revisarlo.  

### Opción 2: Desde el código fuente

git clone https://github.com/infoductiva/utilidades.git  
cd utilidades/utiles-windows/clean-temp  
pip install -r requirements.txt  
python clean_temp.py  

## 🖥️ Uso
1. Abre CleanTemp.exe (o ejecuta python clean_temp.py).  
2. Pulsa "INICIAR LIMPIEZA".  
3. Observa cómo avanza la barra, el contador de espacio y los tiempos.  
4. Al terminar, aparecerá un resumen con el número de archivos eliminados y el espacio liberado.  
**Consejo:** ejecútalo cada 1-2 semanas o cuando tu disco C: se acerque al límite.  

## 🧠 Cómo funciona (resumen técnico)
1. Obtiene la ruta %TEMP% del usuario mediante os.environ.get('TEMP').  
2. Lista todos los archivos recursivamente con os.walk() para calcular el total.  
3. Recorre uno a uno: obtiene tamaño, borra, suma bytes.  
4. Los archivos bloqueados (PermissionError) se ignoran en silencio.  
5. El tiempo restante se calcula por regla de tres: elapsed / progress - elapsed.  
6. La GUI se actualiza con self.after(0, ...) para respetar el hilo principal de Tkinter.  

Si quieres ver la explicación completa paso a paso, mira el vídeo tutorial en YouTube.  

## 🛠️ Compilar tu propio .exe
pip install customtkinter pyinstaller  
pyinstaller --onefile --windowed --name "CleanTemp" --clean clean_temp.py  
El ejecutable queda en dist/CleanTemp.exe.  

## 📁 Estructura del proyecto
clean-temp/  
├── clean_temp.py         # Código fuente principal  
├── requirements.txt      # Dependencias  
├── README.md             # Este archivo  
├── LICENSE               # Licencia MIT  
└── screenshots/  
    ├── gui.png           # Captura de la interfaz  
    └── demo.gif          # Demo animada (opcional)  

## 🐛 Problemas conocidos
**Python 3.14:** customtkinter aún no soporta oficialmente Python 3.14. Si tienes problemas, usa **Python 3.11 o 3.12** para compilar el ejecutable.  
**Archivos en uso:** algunos archivos temporales están bloqueados por programas en ejecución y no se pueden borrar. Es el comportamiento esperado y seguro.  

## 📄 Licencia
Distribuido bajo licencia MIT. Consulta [`LICENSE`](../../LICENSE) para más información.

## 👤 Autor  
**Infoductiva**  
🐙 GitHub: [`@infoductiva`](https://github.com/infoductiva)  
📺 YouTube: [`@INFODUCTIVA2`](https://www.youtube.com/INFODUCTIVA2?sub_confirmation=1)  
TT TikTok: [`@infoductiva`](https://www.tiktok.com/@infoductiva)  

⭐ Si te resultan útiles, ¡déjale una estrella al repo!

