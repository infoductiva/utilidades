"""
silent_installer.py — Instalador masivo de aplicaciones con winget
Autor:       Infoductiva
YouTube:     https://www.youtube.com/@INFODUCTIVA2
TikTok:      https://www.tiktok.com/@infoductiva
Versión:     1.0
Descripción: Lee una lista de IDs de winget desde apps.txt, las instala
             silenciosamente y permite exportar las aplicaciones instaladas.
             Incluye casilla para decidir si actualizar a la última versión
             las apps que ya estén instaladas (modo idempotente).
"""

import os
import sys
import json
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

# ============================================================
# [BLOQUE 1] CONFIGURACIÓN VISUAL GLOBAL
# ============================================================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ============================================================
# [BLOQUE 2] CÓDIGOS DE SALIDA DE WINGET
#
# winget NO usa solo "0 = éxito". Devuelve códigos específicos
# cuando el estado deseado YA se cumple (por ejemplo, la app ya
# está instalada o ya está en la última versión). Si solo
# comprobamos "== 0", marcaríamos como fallo algo que en
# realidad está perfecto.
#
# Los códigos son HRESULTs negativos. Los documentamos aquí para
# que el código sea autoexplicativo:
# ============================================================
WINGET_OK                     = 0
WINGET_ALREADY_INSTALLED      = -1978335135  # 0x8A150061 → "ya instalada" (con --no-upgrade)
WINGET_NO_UPGRADE_AVAILABLE   = -1978335189  # 0x8A15002B → "no hay actualización aplicable"

# Conjunto de códigos que consideramos "éxito" en ambos modos.
# Tratarlos como éxito hace que el instalador sea IDEMPOTENTE:
# ejecutarlo N veces deja el sistema en el mismo estado.
WINGET_SUCCESS_CODES = (
    WINGET_OK,
    WINGET_ALREADY_INSTALLED,
    WINGET_NO_UPGRADE_AVAILABLE,
)


# ============================================================
# [BLOQUE 3] HELPER PARA OBTENER LA CARPETA REAL DEL EJECUTABLE
#
# ¿Por qué es necesario este helper?
# - Ejecutando como .py:  __file__ apunta al script. ✅
# - Ejecutando como .exe (--onefile de PyInstaller):
#     PyInstaller descomprime el código en una carpeta TEMPORAL
#     (%TEMP%\_MEIxxxxx) y ejecuta desde ahí. Por tanto __file__
#     apunta a esa carpeta temporal, NO a donde está el .exe.
#     Para obtener la ruta real hay que usar sys.executable.
#
# sys.frozen es True cuando el script está empaquetado.
# ============================================================
def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


class SilentInstallerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Silent Installer — Instalador masivo con winget")
        self.geometry("780x660")
        self.resizable(False, False)

        # --- Rutas de trabajo (mismo directorio que el .exe/.py) ---
        self.base_dir = get_base_dir()
        self.apps_file = os.path.join(self.base_dir, "apps.txt")

        # --- Variables de estado ---
        self.is_installing = False
        self.is_exporting = False
        self.total_apps = 0
        self.installed_ok = 0
        self.installed_fail = 0
        self.start_time = 0

        # Variable vinculada a la casilla "Actualizar".
        # tk.BooleanVar() es un booleano reactivo: si el usuario
        # cambia la casilla, este valor cambia automáticamente.
        # Por defecto: False → modo seguro (no actualizar).
        self.update_all_var = tk.BooleanVar(value=False)

        self._create_widgets()
        self._load_apps_file()

    # ============================================================
    # [BLOQUE 4] CONSTRUCCIÓN DE LA INTERFAZ
    # ============================================================
    def _create_widgets(self):
        self.lbl_title = ctk.CTkLabel(self, text="Instalador Silencioso con winget",
                                      font=("Segoe UI", 24, "bold"))
        self.lbl_title.pack(pady=(20, 5))

        self.lbl_path = ctk.CTkLabel(self, text=f"Lista: {self.apps_file}",
                                     font=("Segoe UI", 12), text_color="gray")
        self.lbl_path.pack(pady=(0, 15))

        # Frame con información de tiempos
        self.info_frame = ctk.CTkFrame(self)
        self.info_frame.pack(pady=5, padx=20, fill="x")

        self.lbl_elapsed = ctk.CTkLabel(self.info_frame, text="Tiempo transcurrido: 00:00",
                                        font=("Segoe UI", 14))
        self.lbl_elapsed.grid(row=0, column=0, padx=20, pady=10, sticky="w")

        self.lbl_remaining = ctk.CTkLabel(self.info_frame, text="Tiempo restante: --:--",
                                          font=("Segoe UI", 14))
        self.lbl_remaining.grid(row=0, column=1, padx=20, pady=10, sticky="e")

        # Barra de progreso
        self.progress_bar = ctk.CTkProgressBar(self, width=650, height=20)
        self.progress_bar.pack(pady=15)
        self.progress_bar.set(0)

        self.lbl_status = ctk.CTkLabel(self, text="Listo para instalar", font=("Segoe UI", 14))
        self.lbl_status.pack(pady=5)

        # Contador de resultados
        self.lbl_counters = ctk.CTkLabel(self, text="Instaladas: 0  |  Fallidas: 0",
                                         font=("Segoe UI", 16, "bold"), text_color="#2CC985")
        self.lbl_counters.pack(pady=8)

        # ========================================================
        # [BLOQUE 5] CASILLA "ACTUALIZAR A LA ÚLTIMA VERSIÓN"
        #
        # Variable self.update_all_var controla el comportamiento:
        #   - Desmarcada → se añade --no-upgrade al comando winget.
        #                  Solo instala las apps que falten.
        #   - Marcada    → SIN --no-upgrade. winget actualizará
        #                  las apps que ya estén instaladas si hay
        #                  una versión nueva disponible.
        #
        # El `variable=` vincula la casilla al BooleanVar, de modo
        # que self.update_all_var.get() devuelve siempre su estado.
        # ========================================================
        self.chk_update = ctk.CTkCheckBox(
            self,
            text="Actualizar a la última versión las apps ya instaladas",
            variable=self.update_all_var,
            font=("Segoe UI", 13),
            checkbox_width=22,
            checkbox_height=22,
            border_width=2
        )
        self.chk_update.pack(pady=(5, 15))

        # Botones
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=10)

        self.btn_install = ctk.CTkButton(btn_frame, text="INSTALAR TODO",
                                         command=self.start_installation_thread,
                                         font=("Segoe UI", 16, "bold"), height=45, width=220)
        self.btn_install.grid(row=0, column=0, padx=10)

        self.btn_export = ctk.CTkButton(btn_frame, text="EXPORTAR INSTALADAS",
                                        command=self.export_installed_apps,
                                        font=("Segoe UI", 16), height=45, width=220,
                                        fg_color="gray40", hover_color="gray30")
        self.btn_export.grid(row=0, column=1, padx=10)

        # Footer
        self.lbl_creator = ctk.CTkLabel(self,
                                        text="Creado por: Infoductiva\nVersión 1.0 | Windows 10/11 | Usa winget",
                                        font=("Segoe UI", 10), text_color="gray")
        self.lbl_creator.pack(side="bottom", pady=10)

    # ============================================================
    # [BLOQUE 6] CARGA DEL ARCHIVO apps.txt
    # Ignora líneas vacías y comentarios que empiezan por '#'
    # ============================================================
    def _load_apps_file(self):
        if not os.path.exists(self.apps_file):
            with open(self.apps_file, "w", encoding="utf-8") as f:
                f.write("# Escribe un ID de winget por línea. Ejemplo:\n")
                f.write("# Google.Chrome\n")
                f.write("# Microsoft.VisualStudioCode\n")
            return

        with open(self.apps_file, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
        self.total_apps = len(lines)

    # ============================================================
    # [BLOQUE 7] LANZADOR DEL HILO DE INSTALACIÓN
    # ============================================================
    def start_installation_thread(self):
        if self.is_installing or self.is_exporting:
            return

        self._load_apps_file()
        if self.total_apps == 0:
            messagebox.showwarning("Lista vacía", "No hay aplicaciones en apps.txt")
            return

        self.is_installing = True
        self.btn_install.configure(state="disabled", text="INSTALANDO...")
        self.btn_export.configure(state="disabled")
        self.chk_update.configure(state="disabled")   # Evitar cambios a mitad
        self.progress_bar.set(0)
        self.installed_ok = 0
        self.installed_fail = 0
        self.start_time = time.time()

        thread = threading.Thread(target=self._install_apps)
        thread.daemon = True
        thread.start()

    # ============================================================
    # [BLOQUE 8] LÓGICA PRINCIPAL DE INSTALACIÓN (EN HILO)
    # ============================================================
    def _install_apps(self):
        with open(self.apps_file, "r", encoding="utf-8") as f:
            apps = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]

        total = len(apps)
        # Capturamos el estado de la casilla UNA VEZ al inicio.
        # Así, si el usuario la cambiara (no puede, la bloqueamos,
        # pero por seguridad), no afectaría a mitad del proceso.
        update_mode = self.update_all_var.get()

        for i, app_id in enumerate(apps):
            if not self.is_installing:
                break

            success = self._install_single_app(app_id, update_mode)

            if success:
                self.installed_ok += 1
            else:
                self.installed_fail += 1

            progress = (i + 1) / total
            self._update_progress_gui(progress, app_id, success, update_mode)

            elapsed = time.time() - self.start_time
            if progress > 0:
                total_est = elapsed / progress
                remaining = total_est - elapsed
                self.after(0, self._update_time_labels, elapsed, remaining)

        self.after(0, self._finish_installation)

    # ============================================================
    # [BLOQUE 9] INSTALACIÓN DE UNA SOLA APLICACIÓN
    #
    # El flag --no-upgrade marca la diferencia entre los dos modos:
    #   - Modo "no actualizar" (por defecto):
    #       winget install --no-upgrade ...
    #       Si ya está instalada, sale con WINGET_ALREADY_INSTALLED
    #       y NO la toca. Perfecto para un PC en producción.
    #
    #   - Modo "actualizar":
    #       winget install ...
    #       Si ya está instalada, intenta actualizarla a la última.
    #       Si no hay actualización, sale con WINGET_NO_UPGRADE_AVAILABLE.
    #
    # En ambos casos, los códigos de "ya está en el estado deseado"
    # se tratan como ÉXITO, no como fallo.
    # ============================================================
    def _install_single_app(self, package_id, update_mode):
        cmd = [
            "winget", "install",
            "--id", package_id,
            "-e",
            "--silent",
            "--accept-package-agreements",
            "--accept-source-agreements",
            "--disable-interactivity",
        ]

        # Solo añadimos --no-upgrade si NO queremos actualizar.
        # NOTA: --no-upgrade requiere winget >= 1.4. En versiones
        # muy antiguas (Windows 10 1809 con winget 1.0) podría no
        # existir; en Windows 11 moderno está garantizado.
        if not update_mode:
            cmd.append("--no-upgrade")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=600
            )
            # Éxito si el código está en la lista de códigos OK
            return result.returncode in WINGET_SUCCESS_CODES

        except subprocess.TimeoutExpired:
            return False
        except Exception:
            return False

    # ============================================================
    # [BLOQUE 10] ACTUALIZACIÓN SEGURA DE LA GUI DESDE EL HILO
    # ============================================================
    def _update_progress_gui(self, progress, current_app, success, update_mode):
        self.after(0, self._set_progress, progress, current_app, success, update_mode)

    def _set_progress(self, progress, current_app, success, update_mode):
        self.progress_bar.set(progress)
        estado = "✅ OK" if success else "❌ Falló"
        modo = "actualizando" if update_mode else "instalando"
        self.lbl_status.configure(
            text=f"{modo.capitalize()}: {current_app}  →  {estado}"
        )
        self.lbl_counters.configure(
            text=f"Instaladas: {self.installed_ok}  |  Fallidas: {self.installed_fail}"
        )

    def _update_time_labels(self, elapsed, remaining):
        self.lbl_elapsed.configure(text=f"Tiempo transcurrido: {self._format_time(elapsed)}")
        if remaining > 0:
            self.lbl_remaining.configure(text=f"Tiempo restante: {self._format_time(remaining)}")
        else:
            self.lbl_remaining.configure(text="Tiempo restante: --:--")

    @staticmethod
    def _format_time(seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m:02d}:{s:02d}"

    # ============================================================
    # [BLOQUE 11] FINALIZACIÓN
    # ============================================================
    def _finish_installation(self):
        self.is_installing = False
        self.btn_install.configure(state="normal", text="INSTALAR TODO")
        self.btn_export.configure(state="normal")
        self.chk_update.configure(state="normal")
        self.progress_bar.set(1.0)
        self.lbl_status.configure(text="Proceso completado")
        self.lbl_remaining.configure(text="Tiempo restante: 00:00")
        messagebox.showinfo(
            "Instalación finalizada",
            f"Aplicaciones instaladas correctamente: {self.installed_ok}\n"
            f"Aplicaciones fallidas: {self.installed_fail}"
        )

    # ============================================================
    # [BLOQUE 12] EXPORTAR APLICACIONES INSTALADAS A apps.txt
    # En hilo separado con barra indeterminada para dar feedback.
    # ============================================================
    def export_installed_apps(self):
        if self.is_installing or self.is_exporting:
            messagebox.showwarning("Ocupado", "Espera a que termine el proceso actual.")
            return

        self.is_exporting = True
        self.btn_export.configure(state="disabled", text="EXPORTANDO...")
        self.btn_install.configure(state="disabled")
        self.chk_update.configure(state="disabled")
        self.lbl_status.configure(text="Ejecutando winget export...")
        self.lbl_elapsed.configure(text="Tiempo transcurrido: 00:00")
        self.lbl_remaining.configure(text="Tiempo restante: --:--")

        # Barra indeterminada: se anima sola mientras dura el proceso.
        self.progress_bar.set(0)
        self.progress_bar.start()

        self._export_start_time = time.time()

        thread = threading.Thread(target=self._export_thread)
        thread.daemon = True
        thread.start()

    def _export_thread(self):
        json_path = os.path.join(self.base_dir, "_temp_export.json")

        try:
            self.after(0, self._set_status, "Ejecutando winget export (puede tardar 1-2 min)...")

            cmd = [
                "winget", "export",
                "-o", json_path,
                "--accept-source-agreements",
                "--disable-interactivity"
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=180
            )

            if result.returncode != 0 or not os.path.exists(json_path):
                self.after(0, self._export_failed,
                           "winget export falló. ¿Tienes winget actualizado?")
                return

            self.after(0, self._set_status, "Parseando resultados...")

            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            ids = set()
            for source in data.get("Sources", []):
                for pkg in source.get("Packages", []):
                    pid = pkg.get("PackageIdentifier")
                    if pid:
                        ids.add(pid)

            if not ids:
                self.after(0, self._export_failed,
                           "No se encontraron IDs exportables en winget.")
                return

            self.after(0, self._set_status, f"Guardando {len(ids)} apps en apps.txt...")

            with open(self.apps_file, "w", encoding="utf-8") as f:
                f.write("# Lista generada por Silent Installer (winget export)\n")
                f.write(f"# Fecha: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"# Total: {len(ids)} aplicaciones\n\n")
                for pid in sorted(ids):
                    f.write(pid + "\n")

            self.after(0, self._export_finished, len(ids))

        except subprocess.TimeoutExpired:
            self.after(0, self._export_failed, "winget export tardó más de 3 minutos.")
        except Exception as e:
            self.after(0, self._export_failed, f"Error inesperado: {e}")
        finally:
            if os.path.exists(json_path):
                try:
                    os.remove(json_path)
                except OSError:
                    pass

    def _export_finished(self, count):
        self.is_exporting = False
        self.progress_bar.stop()
        self.progress_bar.set(1.0)
        elapsed = time.time() - self._export_start_time
        self.lbl_elapsed.configure(text=f"Tiempo transcurrido: {self._format_time(elapsed)}")
        self.lbl_remaining.configure(text="Tiempo restante: 00:00")
        self.lbl_status.configure(text=f"Exportación completada: {count} apps")

        self.btn_export.configure(state="normal", text="EXPORTAR INSTALADAS")
        self.btn_install.configure(state="normal")
        self.chk_update.configure(state="normal")

        self._load_apps_file()
        messagebox.showinfo("Exportación completada",
                            f"Se guardaron {count} aplicaciones en:\n{self.apps_file}")

    def _export_failed(self, message):
        self.is_exporting = False
        self.progress_bar.stop()
        self.progress_bar.set(0)
        self.lbl_status.configure(text="Error en la exportación")
        self.btn_export.configure(state="normal", text="EXPORTAR INSTALADAS")
        self.btn_install.configure(state="normal")
        self.chk_update.configure(state="normal")
        messagebox.showerror("Error", message)

    def _set_status(self, text):
        self.lbl_status.configure(text=text)


if __name__ == "__main__":
    app = SilentInstallerApp()
    app.mainloop()