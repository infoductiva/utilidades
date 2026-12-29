#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cleanup_gui.py
Herramienta gráfica para limpiar logs antiguos, archivos temporales y caché de APT en Linux.
Creador: infoductiva
Versión: 1.0.0
"""

import os
import subprocess
import threading
import time
import shutil
from datetime import datetime, timedelta
import customtkinter as ctk
from tkinter import messagebox

# ------------------- CONFIGURACIÓN GLOBAL -------------------
VERSION = "1.0.0"
CREATOR = "infoductiva"
# Días de antigüedad para considerar un log como "viejo"
DIAS_ANTIGUEDAD_LOGS = 30

# ------------------- DETECCIÓN DE TEMA DEL SISTEMA -------------------
def detectar_tema_sistema():
    """Detecta si el sistema operativo usa tema claro u oscuro.

    Devuelve 'light' o 'dark'.

    Estrategia en cascada (pensada para funcionar con sudo -E en Linux Mint
    con LXAppearance / GTK / XFCE / GNOME / Cinnamon):
      1. Variable de entorno GTK_THEME (la preserva sudo -E).
      2. Archivos de configuración GTK del usuario REAL (no de root).
      3. gsettings consultado como el usuario real.
      4. darkdetect (multiplataforma, viene con customtkinter).
      5. Fallback: 'light'.
    """
    import pwd

    # --- Localizar el HOME del usuario real (aunque se ejecute con sudo) ---
    home_real = os.path.expanduser("~")
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user and sudo_user != "root":
        try:
            home_real = pwd.getpwnam(sudo_user).pw_dir
        except KeyError:
            pass

    def _es_dark(texto):
        """True si el texto indica tema oscuro."""
        return "dark" in texto.lower()

    def _leer_archivo(ruta):
        """Lee un archivo de texto y devuelve su contenido, o '' si falla."""
        try:
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except OSError:
            return ""

    # --- 1) Variable de entorno GTK_THEME ---
    gtk_theme_env = os.environ.get("GTK_THEME", "")
    if gtk_theme_env:
        return "dark" if _es_dark(gtk_theme_env) else "light"

    # --- 2) Archivos de configuración GTK del usuario real ---
    # 2a) ~/.config/gtk-3.0/settings.ini
    contenido = _leer_archivo(os.path.join(home_real, ".config", "gtk-3.0", "settings.ini"))
    if contenido:
        compacto = contenido.replace(" ", "")
        if "gtk-application-prefer-dark-theme=1" in compacto:
            return "dark"
        if "gtk-application-prefer-dark-theme=0" in compacto:
            return "light"
        for linea in contenido.splitlines():
            if linea.strip().startswith("gtk-theme-name"):
                return "dark" if _es_dark(linea) else "light"

    # 2b) ~/.gtkrc-2.0 (GTK2, muy usado por LXAppearance)
    contenido = _leer_archivo(os.path.join(home_real, ".gtkrc-2.0"))
    if contenido:
        for linea in contenido.splitlines():
            if "gtk-theme-name" in linea:
                return "dark" if _es_dark(linea) else "light"

    # 2c) LXDE / LXAppearance desktop.conf
    for ruta_lxde in (
        os.path.join(home_real, ".config", "lxsession", "LXDE", "desktop.conf"),
        os.path.join(home_real, ".config", "lxsession", "LXDE-pi", "desktop.conf"),
    ):
        contenido = _leer_archivo(ruta_lxde)
        if contenido and "ThemeName" in contenido:
            for linea in contenido.splitlines():
                if "ThemeName" in linea:
                    return "dark" if _es_dark(linea) else "light"

    # --- 3) gsettings consultado como el usuario real ---
    # Evitamos 'sudo -u' anidado dentro de un proceso ya elevado.
    # Con 'sudo -E' las variables XDG_RUNTIME_DIR / DBUS_SESSION_BUS_ADDRESS
    # llegan al proceso; si no, saltamos este paso sin bloquear.
    try:
        if os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
            for schema, key in (
                ("org.cinnamon.desktop.interface", "color-scheme"),
                ("org.gnome.desktop.interface", "color-scheme"),
                ("org.gnome.desktop.interface", "gtk-theme"),
            ):
                res = subprocess.run(
                    ["gsettings", "get", schema, key],
                    capture_output=True, text=True, timeout=1
                )
                if res.returncode == 0 and res.stdout.strip():
                    salida = res.stdout.strip().strip("'\"").lower()
                    if "dark" in salida:
                        return "dark"
                    if "light" in salida or salida == "default":
                        return "light"
    except Exception:
        pass

    # --- 4) darkdetect (multiplataforma) ---
    try:
        import darkdetect
        tema = darkdetect.theme()
        if tema and tema.lower() in ("dark", "light"):
            return tema.lower()
    except Exception:
        pass

    # --- 5) Fallback ---
    return "light"

# ------------------- CLASE PRINCIPAL DE LA GUI -------------------
class CleanupApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Detectar tema del sistema ANTES de crear la ventana
        ctk.set_appearance_mode(detectar_tema_sistema())

        self.title(f"Cleanup GUI v{VERSION}")
        self.geometry("650x550")
        self.resizable(False, False)

        # Variables de control para los checkboxes
        self.var_logs = ctk.BooleanVar(value=True)
        self.var_tmp = ctk.BooleanVar(value=True)
        self.var_apt = ctk.BooleanVar(value=True)

        # Variables para el progreso y tiempos
        self.progreso = 0.0
        self.tiempo_inicio = None
        self.tiempo_total_estimado = 0.0
        self.en_ejecucion = False

        # Construir la interfaz (UNA sola vez)
        self._crear_widgets()

    def _crear_widgets(self):
        """Crea todos los elementos visuales de la ventana."""
        # Título
        titulo = ctk.CTkLabel(
            self,
            text="🧹 Limpieza del Sistema",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        titulo.pack(pady=(20, 5))

        # Subtítulo con versión y creador
        subtitulo = ctk.CTkLabel(
            self,
            text=f"Versión {VERSION}  |  Creado por {CREATOR}",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        subtitulo.pack(pady=(0, 15))

        # Frame para los checkboxes
        frame_opciones = ctk.CTkFrame(self)
        frame_opciones.pack(pady=10, padx=20, fill="x")

        # Cabecera del frame de opciones: etiqueta a la izquierda, selector de tema a la derecha
        frame_header = ctk.CTkFrame(frame_opciones, fg_color="transparent")
        frame_header.pack(fill="x", padx=10, pady=(10, 5))

        ctk.CTkLabel(
            frame_header,
            text="Selecciona qué limpiar:",
            font=ctk.CTkFont(weight="bold")
        ).pack(side="left")

        # Selector de tema (Sistema / Claro / Oscuro)
        self.selector_tema = ctk.CTkSegmentedButton(
            frame_header,
            values=["Sistema", "Claro", "Oscuro"],
            width=190,
            height=26,
            font=ctk.CTkFont(size=11)
        )
        self.selector_tema.set("Sistema")
        self.selector_tema.pack(side="right")
        self.selector_tema.configure(command=self._cambiar_tema)

        ctk.CTkCheckBox(frame_opciones, text="Logs antiguos (más de 30 días)", variable=self.var_logs).pack(anchor="w", padx=20, pady=3)
        ctk.CTkCheckBox(frame_opciones, text="Archivos temporales (/tmp)", variable=self.var_tmp).pack(anchor="w", padx=20, pady=3)
        ctk.CTkCheckBox(frame_opciones, text="Caché de APT", variable=self.var_apt).pack(anchor="w", padx=20, pady=(3, 10))

        # Barra de progreso
        self.barra_progreso = ctk.CTkProgressBar(self, width=500, height=20)
        self.barra_progreso.pack(pady=(20, 5))
        self.barra_progreso.set(0)

        # Etiquetas de tiempo y porcentaje
        frame_tiempos = ctk.CTkFrame(self, fg_color="transparent")
        frame_tiempos.pack(pady=5)

        self.lbl_porcentaje = ctk.CTkLabel(frame_tiempos, text="0%", font=ctk.CTkFont(size=14, weight="bold"))
        self.lbl_porcentaje.pack(side="left", padx=10)

        self.lbl_tiempo_transcurrido = ctk.CTkLabel(frame_tiempos, text="⏱️ Transcurrido: 00:00", font=ctk.CTkFont(size=12))
        self.lbl_tiempo_transcurrido.pack(side="left", padx=10)

        self.lbl_tiempo_restante = ctk.CTkLabel(frame_tiempos, text="⏳ Restante: --:--", font=ctk.CTkFont(size=12))
        self.lbl_tiempo_restante.pack(side="left", padx=10)

        # Área de información de uso
        self.txt_info = ctk.CTkTextbox(self, width=500, height=100, state="disabled")
        self.txt_info.pack(pady=10, padx=20)

        # Frame para botones
        frame_botones = ctk.CTkFrame(self, fg_color="transparent")
        frame_botones.pack(pady=15)

        self.btn_iniciar = ctk.CTkButton(
            frame_botones,
            text="▶ Iniciar Limpieza",
            command=self._iniciar_limpieza,
            width=180,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.btn_iniciar.pack(side="left", padx=10)

        self.btn_salir = ctk.CTkButton(
            frame_botones,
            text="✖ Salir",
            command=self.destroy,
            width=120,
            height=40,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.btn_salir.pack(side="left", padx=10)

    def _cambiar_tema(self, valor):
        """Aplica el tema seleccionado por el usuario.

        - 'Claro'   → fuerza tema claro
        - 'Oscuro'  → fuerza tema oscuro
        - 'Sistema' → vuelve a detectar el tema del sistema
        """
        if valor == "Claro":
            ctk.set_appearance_mode("light")
        elif valor == "Oscuro":
            ctk.set_appearance_mode("dark")
        else:  # "Sistema"
            ctk.set_appearance_mode(detectar_tema_sistema())

    def _agregar_info(self, mensaje):
        """Añade un mensaje al área de texto de información.

        Se ejecuta en el hilo principal vía after(0, ...) porque se invoca desde
        el hilo de limpieza y Tkinter no es thread-safe.
        """
        def _do():
            self.txt_info.configure(state="normal")
            self.txt_info.insert("end", mensaje + "\n")
            self.txt_info.see("end")
            self.txt_info.configure(state="disabled")
            # Forzar repintado: CTkTextbox a veces no refresca tras deshabilitar
            self.txt_info.update_idletasks()
            self.txt_info.update()

        self.after(0, _do)

    def _iniciar_limpieza(self):
        """Valida las opciones y lanza el hilo de limpieza."""
        if self.en_ejecucion:
            return

        # Verificar que al menos una opción esté seleccionada
        if not (self.var_logs.get() or self.var_tmp.get() or self.var_apt.get()):
            messagebox.showwarning("Sin selección", "Selecciona al menos una tarea de limpieza.")
            return

        # Verificar permisos de root (necesarios para /var/log y /var/cache/apt)
        if os.geteuid() != 0:
            messagebox.showerror(
                "Permisos insuficientes",
                "Este programa necesita ejecutarse como root.\nUsa: sudo ./cleanup_gui.py"
            )
            return

        self.en_ejecucion = True
        self.btn_iniciar.configure(state="disabled", text="⏳ Limpiando...")
        self.barra_progreso.set(0)
        self.lbl_porcentaje.configure(text="0%")
        self.txt_info.configure(state="normal")
        self.txt_info.delete("1.0", "end")
        self.txt_info.configure(state="disabled")

        # Iniciar hilo para no bloquear la GUI
        hilo = threading.Thread(target=self._ejecutar_limpieza, daemon=True)
        hilo.start()

    def _ejecutar_limpieza(self):
        """Ejecuta las tareas de limpieza en segundo plano y actualiza la GUI."""
        self.tiempo_inicio = time.time()

        # Lista de tareas seleccionadas
        tareas = []
        if self.var_logs.get():
            tareas.append(("logs", self._limpiar_logs))
        if self.var_tmp.get():
            tareas.append(("tmp", self._limpiar_tmp))
        if self.var_apt.get():
            tareas.append(("apt", self._limpiar_apt))

        total_tareas = len(tareas)
        if total_tareas == 0:
            self._finalizar_limpieza()
            return

        # Estimar tiempo total (simulación: 5 segundos por tarea)
        self.tiempo_total_estimado = total_tareas * 5.0

        for idx, (nombre, funcion) in enumerate(tareas):
            # Actualizar barra de progreso antes de cada tarea
            progreso_parcial = idx / total_tareas
            self._actualizar_progreso(progreso_parcial)

            self._agregar_info(f"🔄 Iniciando limpieza de {nombre}...")
            try:
                funcion()
                self._agregar_info(f"✅ Limpieza de {nombre} completada.")
            except Exception as e:
                self._agregar_info(f"❌ Error en {nombre}: {e}")

            # Simular tiempo de trabajo para que la barra avance visualmente
            time.sleep(2.0)
            progreso_parcial = (idx + 1) / total_tareas
            self._actualizar_progreso(progreso_parcial)

        self._finalizar_limpieza()

    def _actualizar_progreso(self, valor):
        """Actualiza la barra de progreso y las etiquetas de tiempo (thread-safe)."""
        def _do():
            self.progreso = valor
            self.barra_progreso.set(valor)
            self.lbl_porcentaje.configure(text=f"{int(valor * 100)}%")
            if self.tiempo_inicio:
                transcurrido = time.time() - self.tiempo_inicio
                self.lbl_tiempo_transcurrido.configure(
                    text=f"⏱️ Transcurrido: {self._formatear_tiempo(transcurrido)}"
                )
                restante = max(0, self.tiempo_total_estimado - transcurrido)
                self.lbl_tiempo_restante.configure(
                    text=f"⏳ Restante: {self._formatear_tiempo(restante)}"
                )

        self.after(0, _do)

    def _formatear_tiempo(self, segundos):
        """Convierte segundos a formato mm:ss."""
        minutos = int(segundos // 60)
        segundos = int(segundos % 60)
        return f"{minutos:02d}:{segundos:02d}"

    def _finalizar_limpieza(self):
        """Restaura la interfaz cuando termina la limpieza (thread-safe)."""
        def _do():
            self.en_ejecucion = False
            self.btn_iniciar.configure(state="normal", text="▶ Iniciar Limpieza")
            self.lbl_tiempo_restante.configure(text="⏳ Restante: --:--")
            self.txt_info.configure(state="normal")
            self.txt_info.insert("end", "🎉 Limpieza finalizada.\n")
            self.txt_info.see("end")
            self.txt_info.configure(state="disabled")
            # Refresco diferido: garantiza el repintado completo una vez
            # que el bucle de eventos haya procesado lo pendiente
            self.after(50, self._forzar_repintado_texto)

        self.after(0, _do)


    def _forzar_repintado_texto(self):
        """Fuerza un repintado completo del área de texto."""
        self.txt_info.see("end")
        self.txt_info.update_idletasks()
        self.txt_info.update()

    # ------------------- FUNCIONES DE LIMPIEZA -------------------

    def _limpiar_logs(self):
        """Elimina archivos de log antiguos en /var/log."""
        ruta_logs = "/var/log"
        fecha_limite = datetime.now() - timedelta(days=DIAS_ANTIGUEDAD_LOGS)
        eliminados = 0

        if not os.path.exists(ruta_logs):
            self._agregar_info(f"⚠️ La ruta {ruta_logs} no existe.")
            return

        for root, dirs, files in os.walk(ruta_logs):
            for archivo in files:
                ruta_completa = os.path.join(root, archivo)
                try:
                    # Obtener la fecha de modificación
                    mtime = datetime.fromtimestamp(os.path.getmtime(ruta_completa))
                    if mtime < fecha_limite:
                        os.remove(ruta_completa)
                        eliminados += 1
                except (OSError, PermissionError) as e:
                    # Ignorar archivos que no se puedan eliminar (permisos, en uso, etc.)
                    pass

        self._agregar_info(f"   → {eliminados} archivos de log antiguos eliminados.")

    def _limpiar_tmp(self):
        """Elimina el contenido de /tmp (archivos y directorios)."""
        ruta_tmp = "/tmp"
        if not os.path.exists(ruta_tmp):
            self._agregar_info(f"⚠️ La ruta {ruta_tmp} no existe.")
            return

        eliminados = 0
        for elemento in os.listdir(ruta_tmp):
            ruta_elemento = os.path.join(ruta_tmp, elemento)
            try:
                if os.path.isfile(ruta_elemento) or os.path.islink(ruta_elemento):
                    os.remove(ruta_elemento)
                    eliminados += 1
                elif os.path.isdir(ruta_elemento):
                    shutil.rmtree(ruta_elemento)
                    eliminados += 1
            except (OSError, PermissionError):
                pass

        self._agregar_info(f"   → {eliminados} elementos temporales eliminados.")

    def _limpiar_apt(self):
        """Limpia la caché de APT ejecutando 'apt-get clean'."""
        try:
            # Ejecutar apt-get clean de forma silenciosa
            resultado = subprocess.run(
                ["apt-get", "clean", "-y"],
                capture_output=True,
                text=True,
                check=False
            )
            if resultado.returncode == 0:
                self._agregar_info("   → Caché de APT limpiada correctamente.")
            else:
                self._agregar_info(f"   → Error al limpiar APT: {resultado.stderr}")
        except FileNotFoundError:
            self._agregar_info("   → apt-get no encontrado. ¿Estás en un sistema basado en Debian/Ubuntu?")
        except Exception as e:
            self._agregar_info(f"   → Error inesperado: {e}")


if __name__ == "__main__":
    app = CleanupApp()
    app.mainloop()
