"""
clean_temp.py - Limpiador de archivos temporales para Windows 10/11
Autor:          Infoductiva
YouTube:        https://www.youtube.com/@INFODUCTIVA2
TikTok:         https://www.tiktok.com/@infoductiva
Versión:        1.0
Descripción:    Elimina archivos temporales del usuario y calcula el espacio liberado
                con una interfaz gráfica moderna usando CustomTkinter.
"""

import os
import shutil
import threading
import time
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

# ============================================================
# [BLOQUE 1] CONFIGURACIÓN DE APARIENCIA
# Aquí definimos el look & feel global de la app.
# "System" hace que detecte automáticamente el modo claro/oscuro
# del sistema operativo Windows. El tema "blue" da los colores
# corporativos a los botones y barras.
# ============================================================
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ============================================================
# [BLOQUE 2] CLASE PRINCIPAL DE LA APLICACIÓN
# Toda la GUI hereda de ctk.CTk (que a su vez es un Tk de Tkinter
# pero con estilos modernos). Aquí definimos los atributos de
# estado que necesitamos ir actualizando mientras limpiamos.
# ============================================================
class TempCleanerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Configuración de la ventana ---
        self.title("Clean Temp - Limpiador de Archivos Temporales")
        self.geometry("700x550")
        self.resizable(False, False)

        # --- Variables de estado (importantes para la lógica) ---
        self.is_cleaning = False       # Bandera para evitar doble ejecución
        self.total_freed_bytes = 0     # Acumulador de bytes liberados
        self.files_deleted = 0         # Contador de archivos borrados
        self.start_time = 0            # Marca temporal de inicio

        # ====================================================
        # [BLOQUE 3] RUTA SEGURA DE TEMPORALES
        # Usamos la variable de entorno TEMP del usuario actual.
        # NUNCA apuntamos a C:\Windows\Temp para evitar romper
        # el sistema operativo o borrar archivos en uso.
        # ====================================================
        self.temp_dir = os.environ.get('TEMP', os.path.expanduser("~\\AppData\\Local\\Temp"))

        # Construimos la interfaz
        self._create_widgets()

    # ============================================================
    # [BLOQUE 4] CONSTRUCCIÓN DE LA INTERFAZ
    # Cada widget se va "empaquetando" con pack() de arriba a abajo.
    # Los frames permiten agrupar visualmente la información.
    # ============================================================
    def _create_widgets(self):
        # Título principal
        self.lbl_title = ctk.CTkLabel(self, text="Limpieza de Archivos Temporales",
                                      font=("Segoe UI", 24, "bold"))
        self.lbl_title.pack(pady=(20, 5))

        # Ruta objetivo (informativa)
        self.lbl_path = ctk.CTkLabel(self, text=f"Ruta objetivo: {self.temp_dir}",
                                     font=("Segoe UI", 12), text_color="gray")
        self.lbl_path.pack(pady=(0, 20))

        # Frame con tiempos (transcurrido / restante)
        self.info_frame = ctk.CTkFrame(self)
        self.info_frame.pack(pady=10, padx=20, fill="x")

        self.lbl_elapsed = ctk.CTkLabel(self.info_frame, text="Tiempo transcurrido: 00:00",
                                        font=("Segoe UI", 14))
        self.lbl_elapsed.grid(row=0, column=0, padx=20, pady=10, sticky="w")

        self.lbl_remaining = ctk.CTkLabel(self.info_frame, text="Tiempo restante: Calculando...",
                                          font=("Segoe UI", 14))
        self.lbl_remaining.grid(row=0, column=1, padx=20, pady=10, sticky="e")

        # ====================================================
        # [BLOQUE 5] BARRA DE PROGRESO
        # El valor va de 0.0 a 1.0. La actualizaremos desde el hilo
        # de limpieza mediante after() para no tocar la GUI directamente.
        # ====================================================
        self.progress_bar = ctk.CTkProgressBar(self, width=600, height=20)
        self.progress_bar.pack(pady=20)
        self.progress_bar.set(0)

        # Etiqueta de estado (feedback textual)
        self.lbl_status = ctk.CTkLabel(self, text="Listo para limpiar", font=("Segoe UI", 14))
        self.lbl_status.pack(pady=5)

        # Contador de espacio liberado en tiempo real
        self.lbl_freed = ctk.CTkLabel(self, text="Espacio liberado: 0 MB",
                                      font=("Segoe UI", 18, "bold"), text_color="#2CC985")
        self.lbl_freed.pack(pady=10)

        # Botón de acción principal
        self.btn_start = ctk.CTkButton(self, text="INICIAR LIMPIEZA",
                                       command=self.start_cleaning_thread,
                                       font=("Segoe UI", 16, "bold"), height=50, width=250)
        self.btn_start.pack(pady=20)

        # Créditos del creador (footer)
        self.lbl_creator = ctk.CTkLabel(self,
                                        text="Creado por: Infoductiva\nVersión 1.0 | Compatible con Windows 10/11",
                                        font=("Segoe UI", 10), text_color="gray")
        self.lbl_creator.pack(side="bottom", pady=10)

    # ============================================================
    # [BLOQUE 6] LANZADOR DEL HILO DE LIMPIEZA
    # Este método SOLO se encarga de preparar el estado y lanzar
    # el hilo. La lógica pesada va en clean_temp_files().
    # ============================================================
    def start_cleaning_thread(self):
        if self.is_cleaning:
            return  # Evita doble clic

        self.is_cleaning = True
        self.btn_start.configure(state="disabled", text="LIMPIANDO...")
        self.progress_bar.set(0)
        self.total_freed_bytes = 0
        self.files_deleted = 0
        self.start_time = time.time()

        # ====================================================
        # [BLOQUE 7] THREADING: POR QUÉ ES CLAVE AQUÍ
        # Si limpiásemos en el hilo principal, la ventana se
        # congelaría y la barra de progreso nunca se movería.
        # daemon=True hace que el hilo muera si cerramos la app.
        # ====================================================
        thread = threading.Thread(target=self.clean_temp_files)
        thread.daemon = True
        thread.start()

    # ============================================================
    # [BLOQUE 8] LÓGICA PRINCIPAL DE LIMPIEZA
    # Estrategia: primero recorremos y listamos TODOS los archivos
    # para saber el total. Así podemos calcular un porcentaje real
    # de progreso (i / total_files) en lugar de ir a ciegas.
    # ============================================================
    def clean_temp_files(self):
        try:
            all_files = []
            for root, dirs, files in os.walk(self.temp_dir):
                for file in files:
                    all_files.append(os.path.join(root, file))

            total_files = len(all_files)
            if total_files == 0:
                self.after(0, self.finish_cleaning, "No se encontraron archivos temporales.")
                return

            # Recorremos uno a uno intentando eliminar
            for i, file_path in enumerate(all_files):
                if not self.is_cleaning:
                    break  # Cancelación (no implementada en UI, pero preparada)

                try:
                    file_size = os.path.getsize(file_path)  # Tamaño ANTES de borrar
                    os.remove(file_path)
                    self.total_freed_bytes += file_size
                    self.files_deleted += 1
                except (PermissionError, OSError):
                    # ============================================
                    # [BLOQUE 9] MANEJO DE ERRORES SILENCIOSO
                    # Archivos en uso por el sistema lanzan
                    # PermissionError. Los ignoramos: no queremos
                    # romper nada, solo limpiar lo que se pueda.
                    # ============================================
                    pass

                # Actualizamos la GUI cada 10 archivos para no saturarla
                if i % 10 == 0 or i == total_files - 1:
                    progress = (i + 1) / total_files
                    self.update_gui_progress(progress, self.total_freed_bytes)

                    # ========================================
                    # [BLOQUE 10] CÁLCULO DEL TIEMPO RESTANTE
                    # Regla de tres: si con "progress" he tardado
                    # "elapsed", con "1.0" tardaré elapsed/progress.
                    # Restamos elapsed para obtener lo que falta.
                    # ========================================
                    elapsed = time.time() - self.start_time
                    if progress > 0:
                        total_est = elapsed / progress
                        remaining = total_est - elapsed
                        self.after(0, self.update_time_labels, elapsed, remaining)

            msg = f"Limpieza completada. Se eliminaron {self.files_deleted} archivos."
            self.after(0, self.finish_cleaning, msg)

        except Exception as e:
            self.after(0, self.finish_cleaning, f"Error: {str(e)}")

    # ============================================================
    # [BLOQUE 11] ACTUALIZACIÓN SEGURA DE LA GUI
    # Ojo: los widgets de Tkinter NO son thread-safe. Por eso
    # desde el hilo usamos self.after(0, ...) para que la
    # actualización se ejecute en el hilo principal.
    # ============================================================
    def update_gui_progress(self, progress, bytes_freed):
        self.progress_bar.set(progress)

        # Formateo legible: KB → MB → GB
        if bytes_freed < 1024 * 1024:
            size_str = f"{bytes_freed / 1024:.1f} KB"
        elif bytes_freed < 1024 * 1024 * 1024:
            size_str = f"{bytes_freed / (1024 * 1024):.1f} MB"
        else:
            size_str = f"{bytes_freed / (1024 * 1024 * 1024):.2f} GB"

        self.lbl_freed.configure(text=f"Espacio liberado: {size_str}")
        self.lbl_status.configure(text=f"Procesando... ({self.files_deleted} archivos borrados)")

    def update_time_labels(self, elapsed, remaining):
        self.lbl_elapsed.configure(text=f"Tiempo transcurrido: {self.format_time(elapsed)}")
        if remaining > 0:
            self.lbl_remaining.configure(text=f"Tiempo restante: {self.format_time(remaining)}")
        else:
            self.lbl_remaining.configure(text="Tiempo restante: --:--")

    # ============================================================
    # [BLOQUE 12] CIERRE Y RESULTADO FINAL
    # Restauramos el botón, mostramos popup con el resumen
    # y ponemos la barra al 100%.
    # ============================================================
    def finish_cleaning(self, message):
        self.is_cleaning = False
        self.btn_start.configure(state="normal", text="INICIAR LIMPIEZA")
        self.lbl_status.configure(text=message)
        self.progress_bar.set(1.0)
        self.lbl_remaining.configure(text="Tiempo restante: 00:00")

        if self.files_deleted > 0:
            mb_freed = self.total_freed_bytes / (1024 * 1024)
            messagebox.showinfo("Limpieza Finalizada",
                                f"Se eliminaron {self.files_deleted} archivos.\n"
                                f"Espacio liberado: {mb_freed:.2f} MB")

    @staticmethod
    def format_time(seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m:02d}:{s:02d}"


if __name__ == "__main__":
    app = TempCleanerApp()
    app.mainloop()