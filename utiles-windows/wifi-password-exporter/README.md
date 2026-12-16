# 📶 WiFi Password Exporter

[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)](https://github.com/infoductiva/utilidades/releases/tag/wifi-password-exporter-v1.0.0)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?logo=windows&logoColor=white)](#)
[![License](https://img.shields.io/badge/License-MIT-yellow)](../../LICENSE)

Extrae las contraseñas de las redes Wi-Fi guardadas en Windows 10/11. Usa `netsh` internamente, muestra las credenciales en una interfaz moderna y permite exportarlas a CSV o JSON.

![GUI de WiFi Password Exporter](./screenshots/gui.png)

---

## ✨ Características

- 🔍 **Escaneo automático** de todos los perfiles Wi-Fi guardados.
- 📋 **Lista visual** con SSID y contraseña, con botón para copiar cada una.
- 📤 **Exportación a CSV y JSON** con marca de tiempo.
- 🌍 **Compatible con Windows en español e inglés** (regex multilenguaje).
- 🔤 **Decodificación correcta** (GBK) para evitar caracteres raros en consolas de Windows.
- 🛡️ **No requiere permisos de administrador** para perfiles del usuario actual.
- 🧵 **Threading**: el escaneo no congela la ventana.
- 📦 **Ejecutable disponible** en [Releases](https://github.com/infoductiva/utilidades/releases).

---

## 📥 Descarga

1. Ve a la [última release](https://github.com/infoductiva/utilidades/releases/tag/wifi-password-exporter-v1.0.0).
2. Descarga `WifiPasswordExporter-v1.0.0-Windows.zip`.
3. Descomprime y ejecuta `WifiPasswordExporter.exe`.

> ⚠️ **SmartScreen**: al no estar firmado, Windows puede advertir. Pulsa **"Más información → Ejecutar de todas formas"**.

---

## 🖥️ Uso

1. Pulsa **ESCANEAR REDES**.
2. Espera a que termine (la barra se anima en modo indeterminado).
3. Revisa la lista de SSID y contraseñas.
4. Pulsa **Copiar** en cualquiera para llevarla al portapapeles.
5. Pulsa **EXPORTAR CSV** o **EXPORTAR JSON** para guardar todo en `exports/`.

---

## 🧠 Cómo funciona (resumen técnico)

### Comandos utilizados

```bash
netsh wlan show profiles
netsh wlan show profile name="<SSID>" key=clear
```

El flag key=clear es obligatorio para que Windows muestre la contraseña en texto plano; sin él, el campo aparece vacío.

### Parseo multilenguaje
Windows puede estar en español o inglés. El código prueba varios patrones regex:

```python
PROFILE_LABELS = [
    r"All User Profile\s*:\s*(.*)",
    r"Todos los perfiles de usuario\s*:\s*(.*)",
]
```

Los espacios variables (\s+) evitan depender del formato exacto de cada versión de Windows.

### Decodificación GBK
Las consolas de Windows en español usan GBK, no UTF-8. Forzamos encoding="gbk" en subprocess.run para evitar caracteres corruptos en los nombres de red.

### Fix de PyInstaller: stdin=subprocess.DEVNULL
Al compilar con --windowed (sin consola), PyInstaller no asigna handles de entrada/salida. Llamar a subprocess.run sin stdin=subprocess.DEVNULL provoca el error WinError 6: handle is invalid. Añadirlo en todas las llamadas lo resuelve.

### Argumentos como lista
```python
["netsh", "wlan", "show", "profile", f"name={ssid}", "key=clear"]
Pasar los argumentos como lista (no como cadena concatenada) evita problemas con SSID que contienen espacios, tildes o caracteres especiales.
```

## 🛠️ Compilar tu propio .exe
```bash
pip install customtkinter pyinstaller
pyinstaller --onefile --windowed --name "WifiPasswordExporter" --clean wifi_password_exporter.py
```

## ⚠️ Aviso legal y ético
Esta herramienta solo debe usarse en equipos propios o con autorización explícita. Extraer contraseñas Wi-Fi de equipos ajenos puede ser ilegal en tu país. El uso es bajo tu responsabilidad.

## 📄 Licencia
MIT. Consulta LICENSE.

## 👤 Autor
Infoductiva — [`@INFODUCTIVA2`](https://www.youtube.com/INFODUCTIVA2?sub_confirmation=1)  

---