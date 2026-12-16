"""
wifi_password_exporter.py — Exportador de contraseñas Wi-Fi para Windows
Autor: Infoductiva
Versión: 1.0.0
Descripción: Extrae las credenciales Wi-Fi guardadas en el sistema usando
             netsh, las muestra en una GUI moderna y permite exportarlas
             a CSV o JSON. Compatible con Windows 10 y 11 en español/inglés.
"""

import os
import sys
import re
import csv
import json
import subprocess
import threading
import time
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

# ============================================================
# [BLOQUE 0] INTERRUPTOR DE DIAGNÓSTICO
#
# Ponlo en True para volcar exports/_debug_netsh.txt en cada
# escaneo. Útil si algún día el parser deja de encontrar redes
# en otro Windows distinto.
# Ponlo en False para uso normal (no escribe archivos extra).
# ============================================================
DEBUG_NETSH = False


# ============================================================
# [BLOQUE 1] CONFIGURACIÓN VISUAL GLOBAL
# ============================================================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ============================================================
# [BLOQUE 2] HELPER PARA OBTENER LA CARPETA REAL DEL EJECUTABLE
# Mismo patrón que el resto de utilidades del repo.
# ============================================================
def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def decode_netsh_output(raw_bytes):
    """
    Decodifica la salida de netsh probando varias codificaciones.
    
    Estrategia:
    1. Si empieza con BOM UTF-8 (b'\\xef\\xbb\\xbf'), usar utf-8-sig
       (elimina el BOM automáticamente). Es lo que devuelve netsh
       en Windows modernos en español.
    2. Si no, probar en orden: utf-8, gbk, cp850, cp1252.
    3. Si todo falla, latin-1 con errors='replace' (nunca lanza excepción).
    """
    # Detección explícita de BOM UTF-8
    if raw_bytes.startswith(b'\xef\xbb\xbf'):
        return raw_bytes[3:].decode('utf-8', errors='replace')

    for enc in ('utf-8', 'gbk', 'cp850', 'cp1252'):
        try:
            return raw_bytes.decode(enc)
        except UnicodeDecodeError:
            continue

    return raw_bytes.decode('latin-1', errors='replace')

# ============================================================
# [BLOQUE 3] CONSTANTES DE PARSING
#
# Windows devuelve etiquetas distintas según idioma y versión.
# En lugar de regex rígidas, usamos patrones flexibles que
# aceptan todas las variantes conocidas:
#
#   ES: "Perfil de todos los usuarios : X"
#   ES: "Perfil de usuario : X"
#   EN: "All User Profile     : X"
#
# Y para contraseñas:
#   ES: "Contenido de la clave : X"
#   EN: "Key Content           : X"
#
# El orden de las palabras puede variar entre builds de Windows,
# por eso probamos varios patrones y también filtramos por
# palabras clave (evitando falsos positivos como
# "directiva de grupo" o "<Ninguno>").
# ============================================================
PASSWORD_PATTERNS = [
    r"Contenido de la clave\s*:\s*(.+)",
    r"Key Content\s*:\s*(.+)",
]

# Palabras que indican secciones NO válidas aunque contengan "perfil"
INVALID_PROFILE_LINES = (
    "directiva de grupo",
    "group policy",
    "<ninguno>",
    "<none>",
    "perfiles en la interfaz",   # encabezado sin SSID
)


class WifiPasswordExporterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("WiFi Password Exporter — Exportador de contraseñas Wi-Fi")
        self.geometry("820x680")
        self.resizable(False, False)

        # --- Rutas de trabajo (junto al .exe/.py) ---
        self.base_dir = get_base_dir()
        self.export_dir = os.path.join(self.base_dir, "exports")
        os.makedirs(self.export_dir, exist_ok=True)

        # --- Variables de estado ---
        self.is_scanning = False
        self.wifi_data = []          # Lista de dicts: {"ssid": ..., "password": ...}
        self._last_export_path = None

        self._create_widgets()

    # ============================================================
    # [BLOQUE 4] CONSTRUCCIÓN DE LA INTERFAZ
    # ============================================================
    def _create_widgets(self):
        self.lbl_title = ctk.CTkLabel(
            self, text="Exportador de Contraseñas Wi-Fi",
            font=("Segoe UI", 24, "bold"))
        self.lbl_title.pack(pady=(20, 5))

        self.lbl_subtitle = ctk.CTkLabel(
            self, text="Extrae las credenciales de las redes guardadas en este PC",
            font=("Segoe UI", 12), text_color="gray")
        self.lbl_subtitle.pack(pady=(0, 20))

        # --- Botones de acción ---
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=5)

        self.btn_scan = ctk.CTkButton(
            btn_frame, text="ESCANEAR REDES",
            command=self._start_scan_thread,
            font=("Segoe UI", 15, "bold"), height=45, width=200)
        self.btn_scan.grid(row=0, column=0, padx=8)

        self.btn_export_csv = ctk.CTkButton(
            btn_frame, text="EXPORTAR CSV",
            command=lambda: self._export("csv"),
            font=("Segoe UI", 15), height=45, width=160,
            fg_color="gray40", hover_color="gray30", state="disabled")
        self.btn_export_csv.grid(row=0, column=1, padx=8)

        self.btn_export_json = ctk.CTkButton(
            btn_frame, text="EXPORTAR JSON",
            command=lambda: self._export("json"),
            font=("Segoe UI", 15), height=45, width=160,
            fg_color="gray40", hover_color="gray30", state="disabled")
        self.btn_export_json.grid(row=0, column=2, padx=8)

        # --- Barra de progreso (indeterminada durante el escaneo) ---
        self.progress_bar = ctk.CTkProgressBar(self, width=760, height=18)
        self.progress_bar.pack(pady=15)
        self.progress_bar.set(0)

        self.lbl_status = ctk.CTkLabel(
            self, text="Listo para escanear", font=("Segoe UI", 13))
        self.lbl_status.pack(pady=5)

        # --- Lista desplazable de resultados ---
        self.scroll_frame = ctk.CTkScrollableFrame(
            self, width=760, height=340, label_text="Redes Wi-Fi encontradas")
        self.scroll_frame.pack(pady=10, padx=20)

        # Placeholder inicial
        self._placeholder = ctk.CTkLabel(
            self.scroll_frame,
            text="Pulsa ESCANEAR REDES para comenzar",
            font=("Segoe UI", 13), text_color="gray")
        self._placeholder.pack(pady=40)

        # --- Footer ---
        self.lbl_creator = ctk.CTkLabel(
            self,
            text="Creado por: Infoductiva\nVersión 1.0.0 | Windows 10/11",
            font=("Segoe UI", 10), text_color="gray")
        self.lbl_creator.pack(side="bottom", pady=10)

    # ============================================================
    # [BLOQUE 5] LANZADOR DEL HILO DE ESCANEO
    # ============================================================
    def _start_scan_thread(self):
        if self.is_scanning:
            return

        self.is_scanning = True
        self.btn_scan.configure(state="disabled", text="ESCANEANDO...")
        self.btn_export_csv.configure(state="disabled")
        self.btn_export_json.configure(state="disabled")
        self.progress_bar.set(0)
        self.progress_bar.start()  # Modo indeterminado mientras dura
        self.lbl_status.configure(text="Buscando perfiles Wi-Fi...")

        # Limpiar resultados anteriores
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self.wifi_data = []

        thread = threading.Thread(target=self._scan_thread)
        thread.daemon = True
        thread.start()

    # ============================================================
    # [BLOQUE 6] LÓGICA DE ESCANEO (EN HILO)
    #
    # SECUENCIA:
    # 1) Listar perfiles con: netsh wlan show profiles
    # 2) Para cada perfil, obtener detalles con:
    #    netsh wlan show profile name="<SSID>" key=clear
    # 3) Parsear SSID y contraseña con regex multilenguaje.
    # 4) Almacenar en self.wifi_data.
    # ============================================================
    def _scan_thread(self):
        try:
            profiles = self._get_profiles()
            total = len(profiles)

            if total == 0:
                self.after(0, self._finish_scan, "No se encontraron perfiles Wi-Fi guardados.")
                return

            for i, ssid in enumerate(profiles):
                self.after(0, self._set_status, f"Procesando: {ssid}")
                password = self._get_password_for_profile(ssid)
                self.wifi_data.append({"ssid": ssid, "password": password})
                # Pequeña pausa para no saturar netsh en equipos lentos
                time.sleep(0.05)

            self.after(0, self._render_results)
            self.after(0, self._finish_scan, f"Escaneo completado: {total} redes")

        except Exception as e:
            self.after(0, self._finish_scan, f"Error: {e}")

    # ============================================================
    # [BLOQUE 7] OBTENER LISTA DE PERFILES
    #
    # Usamos subprocess.run con:
    #   - stdin=subprocess.DEVNULL: FIX para PyInstaller --windowed
    #     (evita WinError 6 "handle is invalid").[reference:3]
    #   - text=True, encoding='gbk': Windows devuelve GBK en
    #     consolas en español/inglés; UTF-8 daría caracteres raros.[reference:4]
    #   - capture_output=True: recogemos stdout sin mostrar consola.
    # ============================================================
    def _get_profiles(self):
        """
        Devuelve la lista de SSIDs guardados en el sistema.
        
        Diagnóstico integrado:
        - Si netsh devuelve vacío, guardamos stdout, stderr, returncode
          y los primeros bytes en hex en exports/_debug_netsh.txt.
        - El orden es SIEMPRE: ejecutar → asignar output → parsear.
          Así nunca puede aparecer un UnboundLocalError sobre output.
        """
        debug_path = os.path.join(self.export_dir, "_debug_netsh.txt")
        debug_lines = []

        try:
            # --- 1. Ejecutar el comando ---
            result = subprocess.run(
                ["netsh", "wlan", "show", "profiles"],
                capture_output=True,
                stdin=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

            # --- 2. Diagnóstico (sin tocar aún la variable output) ---
            debug_lines.append(f"RETURNCODE: {result.returncode}")
            debug_lines.append(f"STDOUT LEN: {len(result.stdout)} bytes")
            debug_lines.append(f"STDERR LEN: {len(result.stderr)} bytes")

            # --- 3. Asignar output ANTES de cualquier uso ---
            # Si algo falla aquí, caerá al except y se registrará abajo.
            output = decode_netsh_output(result.stdout)
            error_output = decode_netsh_output(result.stderr)

            # --- 4. Volcado completo para diagnóstico ---
            debug_lines.append("--- STDOUT (primeros 500 bytes en hex) ---")
            debug_lines.append(result.stdout[:500].hex())
            debug_lines.append("--- STDOUT (decodificado) ---")
            debug_lines.append(output)
            debug_lines.append("--- STDERR (decodificado) ---")
            debug_lines.append(error_output)

            # --- 5. Parseo ---
            profiles = []
            for line in output.splitlines():
                if ':' not in line:
                    continue
                line_lower = line.lower()
                if 'perfil' not in line_lower and 'profile' not in line_lower:
                    continue
                if any(bad in line_lower for bad in INVALID_PROFILE_LINES):
                    continue
                ssid = line.split(':', 1)[1].strip()
                if not ssid or ssid.startswith('<'):
                    continue
                profiles.append(ssid)

            debug_lines.append(f"PROFILES ENCONTRADOS: {len(profiles)}")
            return profiles

        except Exception as e:
            # Si algo falla, guardamos el error junto con lo que tengamos
            debug_lines.append(f"EXCEPTION: {type(e).__name__}: {e}")
            return []

        finally:
            # El finally GARANTIZA que el debug se escribe siempre,
            # tanto si hubo éxito como si hubo excepción.
            if DEBUG_NETSH:
                try:
                    with open(debug_path, "w", encoding="utf-8") as f:
                        f.write("\n".join(debug_lines))
                except Exception:
                    pass

    # ============================================================
    # [BLOQUE 8] OBTENER CONTRASEÑA DE UN PERFIL
    #
    # Comando: netsh wlan show profile name="<SSID>" key=clear
    # El flag key=clear es OBLIGATORIO para que Windows muestre
    # la contraseña en texto plano. Sin él, aparece vacía.[reference:5]
    #
    # IMPORTANTE: pasamos los argumentos como LISTA, no como
    # cadena concatenada. Así los SSID con espacios o caracteres
    # especiales (tildes, emojis, etc.) se escapan correctamente.[reference:6]
    # ============================================================
    def _get_password_for_profile(self, ssid):
        """
        Obtiene la contraseña en texto plano de un SSID concreto.
        
        - key=clear es OBLIGATORIO: sin él, Windows devuelve el campo vacío.
        - Los argumentos se pasan como lista para escapar SSID con
          espacios, tildes o caracteres especiales.
        - Usamos el mismo helper de decodificación que en _get_profiles.
        """
        try:
            result = subprocess.run(
                ["netsh", "wlan", "show", "profile", f"name={ssid}", "key=clear"],
                capture_output=True,
                stdin=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            if result.returncode != 0:
                return "(no disponible)"

            output = decode_netsh_output(result.stdout)

            for line in output.splitlines():
                for pattern in PASSWORD_PATTERNS:
                    m = re.search(pattern, line)
                    if m:
                        pwd = m.group(1).strip()
                        return pwd if pwd else "(vacía)"

            return "(sin contraseña guardada)"

        except Exception:
            return "(error)"

    # ============================================================
    # [BLOQUE 9] RENDERIZADO DE RESULTADOS EN LA GUI
    #
    # Cada red se muestra en una tarjeta con:
    #   - SSID en negrita
    #   - Contraseña en fuente monoespaciada
    #   - Botón "Copiar" para llevar la contraseña al portapapeles
    # ============================================================
    def _render_results(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        if not self.wifi_data:
            ctk.CTkLabel(
                self.scroll_frame,
                text="No se encontraron redes Wi-Fi.",
                font=("Segoe UI", 13), text_color="gray"
            ).pack(pady=40)
            return

        for item in self.wifi_data:
            card = ctk.CTkFrame(self.scroll_frame)
            card.pack(fill="x", padx=5, pady=4)

            ctk.CTkLabel(
                card, text=item["ssid"],
                font=("Segoe UI", 14, "bold"), anchor="w"
            ).pack(side="left", padx=12, pady=8)

            ctk.CTkLabel(
                card, text=item["password"],
                font=("Consolas", 13), text_color="#2CC985", anchor="w"
            ).pack(side="left", padx=8, pady=8)

            ctk.CTkButton(
                card, text="Copiar", width=80,
                command=lambda p=item["password"]: self._copy_to_clipboard(p)
            ).pack(side="right", padx=10, pady=6)

    def _copy_to_clipboard(self, text):
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.lbl_status.configure(text="Contraseña copiada al portapapeles")
        except Exception:
            pass

    # ============================================================
    # [BLOQUE 10] EXPORTACIÓN A CSV / JSON
    #
    # Guardamos en la carpeta "exports/" junto al .exe/.py.
    # El nombre incluye timestamp para no sobrescribir.
    # ============================================================
    def _export(self, fmt):
        if not self.wifi_data:
            messagebox.showwarning("Sin datos", "Primero escanea las redes Wi-Fi.")
            return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"wifi_passwords_{timestamp}.{fmt}"
        path = os.path.join(self.export_dir, filename)

        try:
            if fmt == "csv":
                with open(path, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(["SSID", "Contraseña"])
                    for item in self.wifi_data:
                        writer.writerow([item["ssid"], item["password"]])
            else:  # json
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(self.wifi_data, f, indent=2, ensure_ascii=False)

            self._last_export_path = path
            messagebox.showinfo(
                "Exportación completada",
                f"Archivo guardado en:\n{path}"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar: {e}")

    # ============================================================
    # [BLOQUE 11] FINALIZACIÓN DEL ESCANEO
    # ============================================================
    def _finish_scan(self, message):
        self.is_scanning = False
        self.progress_bar.stop()
        self.progress_bar.set(1.0)
        self.lbl_status.configure(text=message)
        self.btn_scan.configure(state="normal", text="ESCANEAR REDES")

        has_data = bool(self.wifi_data)
        self.btn_export_csv.configure(state="normal" if has_data else "disabled")
        self.btn_export_json.configure(state="normal" if has_data else "disabled")

    def _set_status(self, text):
        self.lbl_status.configure(text=text)


if __name__ == "__main__":
    app = WifiPasswordExporterApp()
    app.mainloop()