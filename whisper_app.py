"""
Whisper Transcription App
Desktop application for audio/video transcription using OpenAI Whisper.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import queue
import datetime

# ---------------------------------------------------------------------------
# Colour palette & font constants
# ---------------------------------------------------------------------------
BG_DARK       = "#0d1117"
BG_PANEL      = "#161b22"
BG_WIDGET     = "#21262d"
BG_HOVER      = "#30363d"
GREEN_MAIN    = "#238636"
GREEN_HOVER   = "#2ea043"
GREEN_LIGHT   = "#3fb950"
TEXT_PRIMARY  = "#e6edf3"
TEXT_MUTED    = "#8b949e"
TEXT_CODE     = "#79c0ff"
ACCENT_BORDER = "#30363d"
PROGRESS_BG   = "#161b22"
PROGRESS_FG   = "#238636"

FONT_MONO     = ("Courier New", 10)
FONT_MONO_SM  = ("Courier New", 9)
FONT_UI       = ("Segoe UI", 10)
FONT_UI_BOLD  = ("Segoe UI", 10, "bold")
FONT_TITLE    = ("Segoe UI", 14, "bold")
FONT_CAPTION  = ("Segoe UI", 8)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_whisper():
    """Import whisper lazily so the GUI loads instantly."""
    try:
        import whisper  # openai-whisper
        return whisper
    except ImportError:
        return None


def _check_ffmpeg() -> bool:
    """Return True if ffmpeg is reachable on PATH."""
    import shutil
    return shutil.which("ffmpeg") is not None


def _whisper_install_hint() -> str:
    """Return the exact pip command for the current Python executable."""
    import sys
    exe = sys.executable
    return (
        f"Intenta instalar ejecutando este comando exacto en tu terminal:\n\n"
        f"  {exe} -m pip install openai-whisper\n\n"
        f"(Python activo: {exe})"
    )


def _classify_transcribe_error(exc: Exception) -> str:
    """Return a human-friendly explanation for common transcription errors."""
    msg = str(exc)
    # WinError 2 = file/executable not found → almost always missing ffmpeg
    if "WinError 2" in msg or "No such file or directory" in msg:
        return (
            "ffmpeg no encontrado.\n\n"
            "Whisper necesita ffmpeg para leer archivos de audio y video.\n\n"
            "Cómo instalarlo en Windows:\n"
            "  1. Descarga ffmpeg desde  https://www.gyan.dev/ffmpeg/builds/\n"
            "     (elige 'ffmpeg-release-essentials.zip')\n"
            "  2. Extrae el ZIP y copia la carpeta a  C:\\ffmpeg\\\n"
            "  3. Añade  C:\\ffmpeg\\bin  al PATH del sistema:\n"
            "     Panel de control → Variables de entorno → PATH → Editar → Nuevo\n"
            "  4. Reinicia el terminal y vuelve a ejecutar la app.\n\n"
            "Alternativa rápida (con winget):\n"
            "  winget install ffmpeg\n\n"
            f"Error original: {msg}"
        )
    if "Invalid data found" in msg or "Invalid argument" in msg:
        return f"El archivo está dañado o tiene un formato no soportado.\n\n{msg}"
    return msg


def _format_timestamp() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------

class WhisperApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Whisper Transcription")
        self.geometry("1100x680")
        self.minsize(800, 520)
        self.configure(bg=BG_DARK)

        # State
        self._files: list[str] = []          # uploaded file paths
        self._transcription: str = ""        # accumulated text
        self._processing = False
        self._msg_queue: queue.Queue = queue.Queue()

        self._build_ui()
        self._poll_queue()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        # ── Top bar ───────────────────────────────────────────────────
        topbar = tk.Frame(self, bg=BG_DARK, height=52)
        topbar.pack(fill="x", padx=0, pady=0)
        topbar.pack_propagate(False)

        tk.Label(
            topbar, text="◈  WHISPER TRANSCRIPTION",
            bg=BG_DARK, fg=GREEN_LIGHT,
            font=FONT_TITLE
        ).pack(side="left", padx=20, pady=12)

        tk.Label(
            topbar, text="OpenAI Whisper · Auto language detection",
            bg=BG_DARK, fg=TEXT_MUTED, font=FONT_CAPTION
        ).pack(side="left", padx=4, pady=12)

        # ── Separator ─────────────────────────────────────────────────
        tk.Frame(self, bg=ACCENT_BORDER, height=1).pack(fill="x")

        # ── Main body ─────────────────────────────────────────────────
        body = tk.Frame(self, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=12, pady=12)

        # Left panel (1/3)
        self._left = tk.Frame(body, bg=BG_PANEL, bd=0, relief="flat")
        self._left.pack(side="left", fill="both", expand=False,
                        padx=(0, 8), ipadx=8, ipady=8)
        self._left.pack_propagate(True)

        # Right panel (2/3)
        self._right = tk.Frame(body, bg=BG_PANEL, bd=0, relief="flat")
        self._right.pack(side="left", fill="both", expand=True,
                         padx=(0, 0), ipadx=8, ipady=8)

        self._build_left_panel()
        self._build_right_panel()

        # ── Status bar ────────────────────────────────────────────────
        tk.Frame(self, bg=ACCENT_BORDER, height=1).pack(fill="x")
        statusbar = tk.Frame(self, bg=BG_DARK, height=26)
        statusbar.pack(fill="x")
        statusbar.pack_propagate(False)

        self._status_var = tk.StringVar(value="Listo · Sube archivos para comenzar")
        tk.Label(
            statusbar, textvariable=self._status_var,
            bg=BG_DARK, fg=TEXT_MUTED, font=FONT_CAPTION, anchor="w"
        ).pack(side="left", padx=12)

    def _build_left_panel(self):
        p = self._left

        # Section title
        tk.Label(p, text="ARCHIVOS", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=("Segoe UI", 8, "bold"), anchor="w"
                 ).pack(fill="x", padx=12, pady=(14, 4))

        # Upload button
        self._btn_upload = _GreenButton(
            p, text="＋  Subir archivos",
            command=self._on_upload,
            color=BG_WIDGET, hover=BG_HOVER, fg=TEXT_PRIMARY
        )
        self._btn_upload.pack(fill="x", padx=12, pady=(0, 8))

        # File list frame with scrollbar
        list_frame = tk.Frame(p, bg=BG_WIDGET, bd=1, relief="flat",
                              highlightbackground=ACCENT_BORDER,
                              highlightthickness=1)
        list_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        scrollbar = tk.Scrollbar(list_frame, bg=BG_WIDGET,
                                 troughcolor=BG_DARK, relief="flat",
                                 activebackground=BG_HOVER)
        scrollbar.pack(side="right", fill="y")

        self._file_listbox = tk.Listbox(
            list_frame,
            bg=BG_WIDGET, fg=TEXT_PRIMARY,
            selectbackground=GREEN_MAIN, selectforeground=TEXT_PRIMARY,
            font=FONT_MONO_SM, bd=0, relief="flat",
            highlightthickness=0,
            yscrollcommand=scrollbar.set,
            activestyle="none",
            cursor="arrow"
        )
        self._file_listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self._file_listbox.yview)

        # Clear list button
        self._btn_clear = _GreenButton(
            p, text="✕  Limpiar lista",
            command=self._on_clear_files,
            color=BG_WIDGET, hover="#3d1515", fg="#f85149"
        )
        self._btn_clear.pack(fill="x", padx=12, pady=(0, 10))

        # Separator
        tk.Frame(p, bg=ACCENT_BORDER, height=1).pack(fill="x", padx=12, pady=4)

        # Model selector
        tk.Label(p, text="MODELO WHISPER", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=("Segoe UI", 8, "bold"), anchor="w"
                 ).pack(fill="x", padx=12, pady=(8, 2))

        self._model_var = tk.StringVar(value="base")
        model_frame = tk.Frame(p, bg=BG_PANEL)
        model_frame.pack(fill="x", padx=12, pady=(0, 8))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TCombobox",
                        fieldbackground=BG_WIDGET,
                        background=BG_WIDGET,
                        foreground=TEXT_PRIMARY,
                        selectbackground=BG_WIDGET,
                        selectforeground=TEXT_PRIMARY,
                        arrowcolor=TEXT_MUTED,
                        bordercolor=ACCENT_BORDER,
                        lightcolor=BG_WIDGET,
                        darkcolor=BG_WIDGET)
        style.map("Dark.TCombobox",
                  fieldbackground=[("readonly", BG_WIDGET)],
                  selectbackground=[("readonly", BG_WIDGET)])

        self._model_combo = ttk.Combobox(
            model_frame, textvariable=self._model_var,
            values=["tiny", "base", "small", "medium", "large"],
            state="readonly", style="Dark.TCombobox",
            font=FONT_MONO_SM
        )
        self._model_combo.pack(fill="x")

        # Progress bar
        tk.Label(p, text="PROGRESO", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=("Segoe UI", 8, "bold"), anchor="w"
                 ).pack(fill="x", padx=12, pady=(6, 2))

        style.configure("Green.Horizontal.TProgressbar",
                        troughcolor=BG_WIDGET,
                        background=GREEN_MAIN,
                        lightcolor=GREEN_MAIN,
                        darkcolor=GREEN_MAIN,
                        bordercolor=BG_WIDGET)

        self._progress = ttk.Progressbar(
            p, style="Green.Horizontal.TProgressbar",
            mode="determinate", maximum=100
        )
        self._progress.pack(fill="x", padx=12, pady=(0, 8))

        self._progress_label = tk.Label(
            p, text="—", bg=BG_PANEL, fg=TEXT_MUTED,
            font=FONT_CAPTION, anchor="w"
        )
        self._progress_label.pack(fill="x", padx=12)

        # Spacer
        tk.Frame(p, bg=BG_PANEL).pack(fill="both", expand=True)

        # Main action button
        self._btn_whisper = _GreenButton(
            p, text="▶  WHISPER",
            command=self._on_transcribe,
            color=GREEN_MAIN, hover=GREEN_HOVER, fg="#ffffff",
            font=("Segoe UI", 12, "bold"), height=42
        )
        self._btn_whisper.pack(fill="x", padx=12, pady=(4, 14))

    def _build_right_panel(self):
        p = self._right

        # Top toolbar
        toolbar = tk.Frame(p, bg=BG_PANEL)
        toolbar.pack(fill="x", padx=12, pady=(14, 6))

        tk.Label(toolbar, text="TRANSCRIPCIÓN", bg=BG_PANEL, fg=TEXT_MUTED,
                 font=("Segoe UI", 8, "bold"), anchor="w"
                 ).pack(side="left")

        self._word_count_var = tk.StringVar(value="0 palabras · 0 chars")
        tk.Label(toolbar, textvariable=self._word_count_var,
                 bg=BG_PANEL, fg=TEXT_MUTED,
                 font=FONT_CAPTION).pack(side="right", padx=(0, 4))

        # Copy button
        self._btn_copy = _GreenButton(
            toolbar, text="⧉  Copiar todo",
            command=self._on_copy,
            color=BG_WIDGET, hover=BG_HOVER, fg=TEXT_PRIMARY,
            padx=10, pady=4
        )
        self._btn_copy.pack(side="right", padx=(6, 4))

        # Text area
        text_frame = tk.Frame(p, bg=BG_WIDGET, bd=1, relief="flat",
                              highlightbackground=ACCENT_BORDER,
                              highlightthickness=1)
        text_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        vscroll = tk.Scrollbar(text_frame, bg=BG_WIDGET,
                               troughcolor=BG_DARK, relief="flat",
                               activebackground=BG_HOVER)
        vscroll.pack(side="right", fill="y")

        hscroll = tk.Scrollbar(text_frame, orient="horizontal",
                               bg=BG_WIDGET, troughcolor=BG_DARK,
                               relief="flat", activebackground=BG_HOVER)
        hscroll.pack(side="bottom", fill="x")

        self._text_output = tk.Text(
            text_frame,
            bg=BG_WIDGET, fg=TEXT_PRIMARY,
            insertbackground=GREEN_LIGHT,
            selectbackground=GREEN_MAIN, selectforeground=TEXT_PRIMARY,
            font=FONT_MONO, bd=0, relief="flat",
            wrap="word", padx=12, pady=10,
            highlightthickness=0,
            yscrollcommand=vscroll.set,
            xscrollcommand=hscroll.set
        )
        self._text_output.pack(fill="both", expand=True)
        vscroll.config(command=self._text_output.yview)
        hscroll.config(command=self._text_output.xview)

        # Placeholder
        self._set_placeholder()

        # Bottom toolbar
        bot = tk.Frame(p, bg=BG_PANEL)
        bot.pack(fill="x", padx=12, pady=(0, 14))

        self._btn_download = _GreenButton(
            bot, text="↓  Descargar .txt",
            command=self._on_download,
            color=GREEN_MAIN, hover=GREEN_HOVER, fg="#ffffff",
            font=("Segoe UI", 10, "bold")
        )
        self._btn_download.pack(side="left")

        self._btn_clear_text = _GreenButton(
            bot, text="✕  Limpiar texto",
            command=self._on_clear_text,
            color=BG_WIDGET, hover="#3d1515", fg="#f85149",
            padx=10
        )
        self._btn_clear_text.pack(side="right")

    # ------------------------------------------------------------------
    # Placeholder helpers
    # ------------------------------------------------------------------

    def _set_placeholder(self):
        self._text_output.config(state="normal")
        self._text_output.delete("1.0", "end")
        self._text_output.insert("1.0",
            "// La transcripción aparecerá aquí...\n\n"
            "  1. Sube uno o varios archivos de audio / video\n"
            "  2. Selecciona el modelo Whisper\n"
            "  3. Pulsa  ▶  WHISPER\n"
        )
        self._text_output.config(fg=TEXT_MUTED, state="disabled")

    def _clear_placeholder(self):
        self._text_output.config(state="normal", fg=TEXT_PRIMARY)
        self._text_output.delete("1.0", "end")

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_upload(self):
        paths = filedialog.askopenfilenames(
            title="Selecciona archivos de audio / video",
            filetypes=[
                ("Audio / Video", "*.mp3 *.wav *.m4a *.ogg *.flac *.aac "
                                  "*.mp4 *.mov *.avi *.mkv *.webm *.wmv"),
                ("Audio", "*.mp3 *.wav *.m4a *.ogg *.flac *.aac"),
                ("Video", "*.mp4 *.mov *.avi *.mkv *.webm *.wmv"),
                ("Todos", "*.*"),
            ]
        )
        for p in paths:
            if p not in self._files:
                self._files.append(p)
                self._file_listbox.insert("end", f"  {os.path.basename(p)}")

        if paths:
            self._set_status(f"{len(self._files)} archivo(s) en cola")

    def _on_clear_files(self):
        self._files.clear()
        self._file_listbox.delete(0, "end")
        self._set_status("Lista de archivos limpiada")

    def _on_clear_text(self):
        self._transcription = ""
        self._set_placeholder()
        self._update_word_count()

    def _on_copy(self):
        text = self._text_output.get("1.0", "end").strip()
        if not text or text.startswith("// La transcripción"):
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self._set_status("Texto copiado al portapapeles ✓")

    def _on_download(self):
        text = self._transcription.strip()
        if not text:
            messagebox.showwarning("Sin contenido",
                                   "No hay transcripción para guardar.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")],
            initialfile=f"transcripcion_{datetime.date.today()}.txt"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
                self._set_status(f"Guardado en {os.path.basename(path)} ✓")
            except OSError as exc:
                messagebox.showerror("Error al guardar", str(exc))

    def _on_transcribe(self):
        if self._processing:
            return
        if not self._files:
            messagebox.showwarning("Sin archivos",
                                   "Sube al menos un archivo antes de transcribir.")
            return

        whisper = _load_whisper()
        if whisper is None:
            messagebox.showerror(
                "Whisper no encontrado",
                "No se encontró la librería openai-whisper.\n\n"
                + _whisper_install_hint()
            )
            return

        if not _check_ffmpeg():
            messagebox.showerror(
                "ffmpeg no encontrado",
                "Whisper necesita ffmpeg para leer audio y video,\n"
                "pero no está instalado o no está en el PATH.\n\n"
                "Cómo instalarlo en Windows:\n"
                "  · winget install ffmpeg\n"
                "    (abre una terminal y ejecuta ese comando)\n\n"
                "O descárgalo manualmente:\n"
                "  1. https://www.gyan.dev/ffmpeg/builds/\n"
                "     → 'ffmpeg-release-essentials.zip'\n"
                "  2. Extrae a C:\\ffmpeg\\\n"
                "  3. Añade C:\\ffmpeg\\bin al PATH del sistema\n"
                "  4. Reinicia la app"
            )
            return

        self._processing = True
        self._btn_whisper.set_enabled(False)
        self._btn_upload.set_enabled(False)
        self._clear_placeholder()
        self._transcription = ""
        self._progress["value"] = 0

        thread = threading.Thread(
            target=self._transcribe_worker,
            args=(whisper, list(self._files), self._model_var.get()),
            daemon=True
        )
        thread.start()

    # ------------------------------------------------------------------
    # Background worker
    # ------------------------------------------------------------------

    def _transcribe_worker(self, whisper, files: list[str], model_name: str):
        total = len(files)
        try:
            self._msg_queue.put(("status", f"Cargando modelo '{model_name}'…"))
            model = whisper.load_model(model_name)

            for idx, filepath in enumerate(files):
                basename = os.path.basename(filepath)
                self._msg_queue.put(("status",
                    f"[{idx + 1}/{total}] Transcribiendo {basename}…"))
                self._msg_queue.put(("progress",
                    int((idx / total) * 100)))
                self._msg_queue.put(("progress_label",
                    f"{idx + 1} / {total}  ·  {basename}"))

                try:
                    result = model.transcribe(filepath, verbose=False)
                    lang   = result.get("language", "?").upper()
                    text   = result.get("text", "").strip()

                    header = (
                        f"\n{'─' * 60}\n"
                        f"  Archivo : {basename}\n"
                        f"  Idioma  : {lang}\n"
                        f"  Fecha   : {_format_timestamp()}\n"
                        f"{'─' * 60}\n\n"
                    )
                    self._msg_queue.put(("append", header + text + "\n"))

                except Exception as exc:  # noqa: BLE001
                    friendly = _classify_transcribe_error(exc)
                    error_block = (
                        f"\n{'─' * 60}\n"
                        f"  ERROR: {basename}\n"
                        f"  {friendly}\n"
                        f"{'─' * 60}\n\n"
                    )
                    self._msg_queue.put(("append_error", error_block))

            self._msg_queue.put(("progress", 100))
            self._msg_queue.put(("progress_label",
                f"Completado · {total} archivo(s)"))
            self._msg_queue.put(("status",
                f"Transcripción completada · {total} archivo(s) ✓"))

        except Exception as exc:  # noqa: BLE001
            self._msg_queue.put(("error", str(exc)))
        finally:
            self._msg_queue.put(("done", None))

    # ------------------------------------------------------------------
    # Queue polling (runs on main thread)
    # ------------------------------------------------------------------

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self._msg_queue.get_nowait()
                if kind == "append":
                    self._append_text(payload, error=False)
                elif kind == "append_error":
                    self._append_text(payload, error=True)
                elif kind == "status":
                    self._set_status(payload)
                elif kind == "progress":
                    self._progress["value"] = payload
                elif kind == "progress_label":
                    self._progress_label.config(text=payload)
                elif kind == "error":
                    messagebox.showerror("Error de transcripción", payload)
                elif kind == "done":
                    self._processing = False
                    self._btn_whisper.set_enabled(True)
                    self._btn_upload.set_enabled(True)
        except queue.Empty:
            pass
        self.after(80, self._poll_queue)

    # ------------------------------------------------------------------
    # Text helpers
    # ------------------------------------------------------------------

    def _append_text(self, text: str, error: bool = False):
        self._text_output.config(state="normal")
        if error:
            start = self._text_output.index("end-1c")
            self._text_output.insert("end", text)
            end = self._text_output.index("end-1c")
            self._text_output.tag_add("error", start, end)
            self._text_output.tag_config("error", foreground="#f85149")
        else:
            self._text_output.insert("end", text)
        self._text_output.config(state="disabled")
        self._text_output.see("end")
        self._transcription += text
        self._update_word_count()

    def _update_word_count(self):
        text = self._transcription
        words = len(text.split()) if text.strip() else 0
        chars = len(text)
        self._word_count_var.set(f"{words} palabras · {chars} chars")

    def _set_status(self, msg: str):
        self._status_var.set(f"[{_format_timestamp()}]  {msg}")


# ---------------------------------------------------------------------------
# Custom button widget
# ---------------------------------------------------------------------------

class _GreenButton(tk.Frame):
    """A flat styled button with hover effect."""

    def __init__(self, parent, text, command,
                 color=GREEN_MAIN, hover=GREEN_HOVER, fg="#ffffff",
                 font=FONT_UI, height=32, padx=12, pady=0, **kwargs):
        super().__init__(parent, bg=color, cursor="hand2",
                         highlightbackground=ACCENT_BORDER,
                         highlightthickness=1)
        self._color  = color
        self._hover  = hover
        self._enabled = True

        self._label = tk.Label(
            self, text=text, bg=color, fg=fg, font=font,
            padx=padx, pady=pady or (height // 2 - 8)
        )
        self._label.pack(fill="both", expand=True)

        for widget in (self, self._label):
            widget.bind("<Enter>",  self._on_enter)
            widget.bind("<Leave>",  self._on_leave)
            widget.bind("<Button-1>", lambda e, cmd=command: self._on_click(cmd))

    def _on_enter(self, _event=None):
        if self._enabled:
            self.config(bg=self._hover)
            self._label.config(bg=self._hover)

    def _on_leave(self, _event=None):
        self.config(bg=self._color)
        self._label.config(bg=self._color)

    def _on_click(self, cmd):
        if self._enabled:
            cmd()

    def set_enabled(self, value: bool):
        self._enabled = value
        state_fg = TEXT_PRIMARY if value else TEXT_MUTED
        self._label.config(fg=state_fg)
        self.config(cursor="hand2" if value else "arrow")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = WhisperApp()
    app.mainloop()
