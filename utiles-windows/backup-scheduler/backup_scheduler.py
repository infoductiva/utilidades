"""
backup_scheduler.py — Copia de seguridad automática con marca de tiempo
Autor: Infoductiva
Versión: 1.0.0
Descripción: Copia una carpeta de origen a un destino con carpeta con marca
             de tiempo, evitando sobrescribir backups anteriores. Guarda un
             log JSON con el resultado de cada operación.
"""

import os
import sys
import json
import shutil
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox
from datetime import datetime
import customtkinter as ctk

# ============================================================
# [BLOQUE 1] CONFIGURACIÓN VISUAL GLOBAL
# ============================================================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ============================================================
# [BLOQUE 2] HELPER PARA OBTENER LA CARPETA REAL DEL EJECUTABLE
#
# Mismo patrón que en los otros útiles del repo. Necesario porque
# con PyInstaller --onefile, __file__ apunta a %TEMP%\_MEIxxxxx,
# no a donde está el .exe. Con sys.frozen detectamos si estamos
# compilados y usamos sys.executable.
# ============================================================
def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


# ============================================================
# [BLOQUE 3] HELPERS DE FORMATEO
# Separar el formateo en funciones puras mejora la legibilidad
# y permite testearlas sin GUI.
# ============================================================
def format_bytes(n):
    if n < 1024:
        return f"{n} B"
    elif n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    elif n < 1024 * 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    else:
        return f"{n / (1024 * 1024 * 1024):.2f} GB"


def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


class BackupSchedulerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Backup Scheduler — Copia de seguridad con marca de tiempo")
        self.geometry("840x720")
        self.resizable(False, False)

        # --- Rutas de trabajo (junto al .exe/.py) ---
        self.base_dir = get_base_dir()
        self.config_file = os.path.join(self.base_dir, "config.json")
        self.logs_dir = os.path.join(self.base_dir, "logs")
        os.makedirs(self.logs_dir, exist_ok=True)

        # --- Variables de estado ---
        self.is_copying = False
        self.cancel_requested = False
        self.total_files = 0
        self.total_bytes = 0
        self.copied_files = 0
        self.copied_bytes = 0
        self.error_count = 0
        self.errors_list = []
        self.start_time = 0
        self.source_folder = ""
        self.dest_folder = ""
        self._last_log_file = None   # Ruta del último log escrito (para el resumen)

        self._create_widgets()
        self._load_config()   # Recupera las carpetas de la sesión anterior

    # ============================================================
    # [BLOQUE 4] CONSTRUCCIÓN DE LA INTERFAZ
    # ============================================================
    def _create_widgets(self):
        self.lbl_title = ctk.CTkLabel(self, text="Copia de Seguridad Automática",
                                      font=("Segoe UI", 24, "bold"))
        self.lbl_title.pack(pady=(20, 5))

        self.lbl_subtitle = ctk.CTkLabel(
            self, text="Copia una carpeta origen a un destino con marca de tiempo",
            font=("Segoe UI", 12), text_color="gray")
        self.lbl_subtitle.pack(pady=(0, 20))

        # --- Selector de carpeta de ORIGEN ---
        src_frame = ctk.CTkFrame(self)
        src_frame.pack(pady=5, padx=20, fill="x")
        self.lbl_source = ctk.CTkLabel(src_frame, text="Origen:  (sin seleccionar)",
                                       font=("Segoe UI", 13), anchor="w")
        self.lbl_source.pack(side="left", padx=15, pady=10, fill="x", expand=True)
        self.btn_source = ctk.CTkButton(src_frame, text="Elegir...", width=120,
                                        command=self._pick_source)
        self.btn_source.pack(side="right", padx=10, pady=10)

        # --- Selector de carpeta de DESTINO ---
        dst_frame = ctk.CTkFrame(self)
        dst_frame.pack(pady=5, padx=20, fill="x")
        self.lbl_dest = ctk.CTkLabel(dst_frame, text="Destino:  (sin seleccionar)",
                                     font=("Segoe UI", 13), anchor="w")
        self.lbl_dest.pack(side="left", padx=15, pady=10, fill="x", expand=True)
        self.btn_dest = ctk.CTkButton(dst_frame, text="Elegir...", width=120,
                                      command=self._pick_dest)
        self.btn_dest.pack(side="right", padx=10, pady=10)

        # --- Frame de información (tiempos, contadores) ---
        info_frame = ctk.CTkFrame(self)
        info_frame.pack(pady=10, padx=20, fill="x")
        self.lbl_elapsed = ctk.CTkLabel(info_frame, text="Tiempo transcurrido: 00:00",
                                        font=("Segoe UI", 13))
        self.lbl_elapsed.grid(row=0, column=0, padx=15, pady=8, sticky="w")
        self.lbl_remaining = ctk.CTkLabel(info_frame, text="Tiempo restante: --:--",
                                          font=("Segoe UI", 13))
        self.lbl_remaining.grid(row=0, column=1, padx=15, pady=8, sticky="e")
        self.lbl_counters = ctk.CTkLabel(
            info_frame, text="Archivos: 0 / 0   |   Copiado: 0 B",
            font=("Segoe UI", 13, "bold"), text_color="#2CC985")
        self.lbl_counters.grid(row=1, column=0, columnspan=2, padx=15, pady=(0, 8))

        # --- Barra de progreso ---
        self.progress_bar = ctk.CTkProgressBar(self, width=760, height=22)
        self.progress_bar.pack(pady=10)
        self.progress_bar.set(0)

        self.lbl_status = ctk.CTkLabel(self, text="Listo para copiar",
                                       font=("Segoe UI", 13))
        self.lbl_status.pack(pady=5)

        # --- Botones ---
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=15)
        self.btn_start = ctk.CTkButton(btn_frame, text="INICIAR COPIA",
                                       command=self._start_backup_thread,
                                       font=("Segoe UI", 15, "bold"), height=45, width=200)
        self.btn_start.grid(row=0, column=0, padx=8)
        self.btn_cancel = ctk.CTkButton(btn_frame, text="CANCELAR",
                                        command=self._request_cancel,
                                        font=("Segoe UI", 15), height=45, width=140,
                                        fg_color="gray40", hover_color="gray30",
                                        state="disabled")
        self.btn_cancel.grid(row=0, column=1, padx=8)
        self.btn_open_logs = ctk.CTkButton(btn_frame, text="ABRIR LOGS",
                                           command=self._open_logs_folder,
                                           font=("Segoe UI", 15), height=45, width=140,
                                           fg_color="gray40", hover_color="gray30")
        self.btn_open_logs.grid(row=0, column=2, padx=8)

        # --- Resumen de la última copia ---
        self.lbl_last_backup = ctk.CTkLabel(self, text="Última copia: (ninguna)",
                                            font=("Segoe UI", 11), text_color="gray")
        self.lbl_last_backup.pack(pady=5)

        # --- Footer ---
        self.lbl_creator = ctk.CTkLabel(
            self, text="Creado por: Infoductiva\nVersión 1.0.0 | Windows 10/11",
            font=("Segoe UI", 10), text_color="gray")
        self.lbl_creator.pack(side="bottom", pady=10)

    # ============================================================
    # [BLOQUE 5] SELECTORES DE CARPETA
    # filedialog.askdirectory abre el diálogo nativo de Windows.
    # Guardamos la elección en config.json para no re-seleccionar
    # cada vez que se abre el programa.
    # ============================================================
    def _pick_source(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta de origen")
        if folder:
            self.source_folder = folder
            self.lbl_source.configure(text=f"Origen:  {folder}")
            self._save_config()

    def _pick_dest(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta de destino")
        if folder:
            self.dest_folder = folder
            self.lbl_dest.configure(text=f"Destino:  {folder}")
            self._save_config()

    # ============================================================
    # [BLOQUE 6] PERSISTENCIA DE CONFIGURACIÓN (JSON)
    # Guardamos las rutas elegidas para que la próxima vez que el
    # usuario abra la app no tenga que volver a seleccionarlas.
    # Es un patrón idéntico al de las apps profesionales.
    # ============================================================
    def _save_config(self):
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump({
                    "source": self.source_folder,
                    "dest": self.dest_folder,
                }, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _load_config(self):
        if not os.path.exists(self.config_file):
            return
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.source_folder = data.get("source", "")
            self.dest_folder = data.get("dest", "")
            if self.source_folder:
                self.lbl_source.configure(text=f"Origen:  {self.source_folder}")
            if self.dest_folder:
                self.lbl_dest.configure(text=f"Destino:  {self.dest_folder}")
        except Exception:
            pass

    def _open_logs_folder(self):
        try:
            os.startfile(self.logs_dir)
        except Exception:
            messagebox.showinfo("Logs", f"Carpeta de logs:\n{self.logs_dir}")

    def _request_cancel(self):
        if self.is_copying:
            self.cancel_requested = True
            self.lbl_status.configure(text="Cancelando... (esperando al archivo actual)")

    # ============================================================
    # [BLOQUE 7] VALIDACIÓN Y LANZAMIENTO DEL HILO
    #
    # Validaciones de seguridad antes de copiar:
    # 1) Origen existe y es carpeta.
    # 2) Destino seleccionado.
    # 3) El destino NO está dentro del origen. Si no validásemos
    #    esto, la copia podría entrar en un bucle infinito al
    #    copiar la carpeta de backup dentro de sí misma.
    # ============================================================
    def _start_backup_thread(self):
        if self.is_copying:
            return
        if not self.source_folder or not os.path.isdir(self.source_folder):
            messagebox.showwarning("Origen inválido", "Selecciona una carpeta de origen válida.")
            return
        if not self.dest_folder:
            messagebox.showwarning("Destino inválido", "Selecciona una carpeta de destino.")
            return

        src_abs = os.path.abspath(self.source_folder)
        dst_abs = os.path.abspath(self.dest_folder)
        if dst_abs == src_abs or dst_abs.startswith(src_abs + os.sep):
            messagebox.showerror(
                "Rutas inválidas",
                "La carpeta de destino no puede estar dentro de la de origen.\n"
                "Eso provocaría un bucle infinito al copiar el backup dentro de sí mismo.")
            return

        self.is_copying = True
        self.cancel_requested = False
        self.btn_start.configure(state="disabled", text="COPIANDO...")
        self.btn_cancel.configure(state="normal")
        self.btn_source.configure(state="disabled")
        self.btn_dest.configure(state="disabled")
        self.progress_bar.set(0)
        self.copied_files = 0
        self.copied_bytes = 0
        self.error_count = 0
        self.errors_list = []
        self._last_log_file = None
        self.start_time = time.time()

        thread = threading.Thread(target=self._backup_thread)
        thread.daemon = True
        thread.start()

    # ============================================================
    # [BLOQUE 8] PRIMERA PASADA: ENUMERAR ARCHIVOS
    #
    # Recorremos toda la carpeta antes de copiar nada. ¿Por qué?
    # Porque necesitamos saber el TOTAL de archivos y bytes para
    # calcular un porcentaje de progreso REAL. Si copiásemos a
    # ciegas, la barra no podría avanzar con precisión.
    #
    # Es el mismo patrón que usamos en CleanTemp.
    # ============================================================
    def _enumerate_files(self):
        files = []
        total_bytes = 0
        for root, dirs, fnames in os.walk(self.source_folder):
            for fname in fnames:
                full_path = os.path.join(root, fname)
                try:
                    size = os.path.getsize(full_path)
                    files.append((full_path, size))
                    total_bytes += size
                except OSError:
                    continue
        return files, total_bytes

    # ============================================================
    # [BLOQUE 9] HILO PRINCIPAL DE COPIA
    #
    # Secuencia:
    # 1) Crear carpeta de destino con marca de tiempo.
    # 2) Enumerar archivos.
    # 3) Copiar uno a uno con shutil.copy2.
    # 4) Escribir log JSON.
    # 5) Notificar a la GUI.
    #
    # NOTA SOBRE shutil.copy2 vs shutil.copy:
    # - shutil.copy copia contenido y permisos.
    # - shutil.copy2 copia ADEMÁS los metadatos (mtime, atime...).
    # Para backups, copy2 es lo correcto: preserva la fecha real
    # de modificación de los archivos.
    # ============================================================
    def _backup_thread(self):
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            src_name = os.path.basename(self.source_folder.rstrip("\\/")) or "backup"
            backup_name = f"{src_name}_backup_{timestamp}"
            backup_path = os.path.join(self.dest_folder, backup_name)
            os.makedirs(backup_path, exist_ok=True)

            self.after(0, self._set_status, "Enumerando archivos...")
            files, total_bytes = self._enumerate_files()
            self.total_files = len(files)
            self.total_bytes = total_bytes

            if self.total_files == 0:
                self._write_log(backup_path, timestamp, cancelled=False)
                self.after(0, self._finish_backup, "La carpeta de origen está vacía.")
                return

            self.after(0, self._set_status,
                       f"Copiando {self.total_files} archivos ({format_bytes(total_bytes)})...")

            was_cancelled = False
            for i, (full_path, size) in enumerate(files):
                # Cancelación cooperativa: comprobamos la bandera
                # al inicio de CADA archivo. No podemos interrumpir
                # un shutil.copy2 a medias (sería peligroso para la
                # integridad del archivo copiado), así que esperamos
                # a que el archivo actual termine.
                if self.cancel_requested:
                    was_cancelled = True
                    break

                rel_path = os.path.relpath(full_path, self.source_folder)
                target = os.path.join(backup_path, rel_path)

                # ============================================
                # [BLOQUE 10] MANEJO DE ERRORES POR ARCHIVO
                #
                # Cada archivo se copia dentro de su propio try.
                # Si uno falla (permiso, archivo borrado a mitad,
                # disco lleno...), lo registramos y SEGUIMOS con
                # los demás. Un backup es más útil si copia el
                # 99% y avisa del 1% que si aborta al primer fallo.
                # ============================================
                try:
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    shutil.copy2(full_path, target)
                    self.copied_files += 1
                    self.copied_bytes += size
                except OSError as e:
                    self.error_count += 1
                    self.errors_list.append({"file": rel_path, "error": str(e)})

                # Actualizamos la GUI cada 20 archivos para no saturarla
                if i % 20 == 0 or i == self.total_files - 1:
                    progress = (i + 1) / self.total_files
                    elapsed = time.time() - self.start_time
                    remaining = 0
                    if progress > 0:
                        remaining = max(0, (elapsed / progress) - elapsed)
                    self.after(0, self._update_progress, progress, elapsed, remaining)

            self.after(0, self._set_status, "Escribiendo log...")
            self._write_log(backup_path, timestamp, cancelled=was_cancelled)

            if was_cancelled:
                self.after(0, self._finish_backup, "Copia cancelada", cancelled=True)
            else:
                self.after(0, self._finish_backup, f"Copia completada: {backup_path}")

        except Exception as e:
            self.after(0, self._finish_backup, f"Error: {e}")

    # ============================================================
    # [BLOQUE 11] ESCRITURA DEL LOG
    #
    # Guardamos el log en JSON estructurado, no en texto plano.
    # Ventajas:
    #  - Parseable por otras herramientas (scripts, dashboards).
    #  - Extensible sin romper el formato anterior.
    #  - Se puede consumir desde PowerShell con ConvertFrom-Json.
    #
    # El log se guarda SIEMPRE, incluso si la copia se cancela.
    # ============================================================
    def _write_log(self, backup_path, timestamp, cancelled=False):
        try:
            elapsed = time.time() - self.start_time
            log = {
                "timestamp": timestamp,
                "source": self.source_folder,
                "backup_path": backup_path,
                "total_files": self.total_files,
                "copied_files": self.copied_files,
                "errors": self.error_count,
                "total_bytes": self.total_bytes,
                "copied_bytes": self.copied_bytes,
                "duration_seconds": round(elapsed, 2),
                "cancelled": cancelled,
                "error_details": self.errors_list,
            }
            log_file = os.path.join(self.logs_dir, f"backup_{timestamp}.json")
            with open(log_file, "w", encoding="utf-8") as f:
                json.dump(log, f, indent=2, ensure_ascii=False)
            self._last_log_file = log_file
        except Exception:
            pass

    # ============================================================
    # [BLOQUE 12] ACTUALIZACIÓN SEGURA DE LA GUI DESDE EL HILO
    # ============================================================
    def _update_progress(self, progress, elapsed, remaining):
        self.progress_bar.set(progress)
        self.lbl_elapsed.configure(text=f"Tiempo transcurrido: {format_time(elapsed)}")
        self.lbl_remaining.configure(text=f"Tiempo restante: {format_time(remaining)}")
        self.lbl_counters.configure(
            text=f"Archivos: {self.copied_files} / {self.total_files}   |   "
                 f"Copiado: {format_bytes(self.copied_bytes)} / {format_bytes(self.total_bytes)}"
        )

    def _set_status(self, text):
        self.lbl_status.configure(text=text)

    # ============================================================
    # [BLOQUE 13] FINALIZACIÓN Y RESUMEN
    # ============================================================
    def _finish_backup(self, message, cancelled=False):
        self.is_copying = False
        self.btn_start.configure(state="normal", text="INICIAR COPIA")
        self.btn_cancel.configure(state="disabled")
        self.btn_source.configure(state="normal")
        self.btn_dest.configure(state="normal")

        if not cancelled:
            self.progress_bar.set(1.0)
        self.lbl_remaining.configure(text="Tiempo restante: 00:00")
        self.lbl_status.configure(text=message)

        if self._last_log_file and os.path.exists(self._last_log_file):
            self.lbl_last_backup.configure(
                text=f"Última copia: {os.path.basename(self._last_log_file)}  "
                     f"({self.copied_files} archivos, {self.error_count} errores)"
            )

        if not cancelled:
            msg = (f"Archivos copiados: {self.copied_files}\n"
                   f"Errores: {self.error_count}")
            if self.error_count > 0:
                msg += "\n\nRevisa los detalles en la carpeta logs/"
            messagebox.showinfo("Copia finalizada", msg)


if __name__ == "__main__":
    app = BackupSchedulerApp()
    app.mainloop()