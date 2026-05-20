# Whisper Transcription App

Aplicación de escritorio en Python para transcribir archivos de audio y video usando [OpenAI Whisper](https://github.com/openai/whisper).

## Captura de pantalla

```
┌─────────────────────────────────────────────────────────────────┐
│  ◈  WHISPER TRANSCRIPTION   OpenAI Whisper · Auto language      │
├─────────────────┬───────────────────────────────────────────────┤
│  ARCHIVOS       │  TRANSCRIPCIÓN          [⧉ Copiar todo]       │
│  [+ Subir]      │  ┌──────────────────────────────────────────┐ │
│  ┌───────────┐  │  │ ────────────────────────────────────── │ │
│  │ audio.mp3 │  │  │  Archivo : audio.mp3                   │ │
│  │ video.mp4 │  │  │  Idioma  : ES                          │ │
│  └───────────┘  │  │ ──────────────────────────────────────  │ │
│  [✕ Limpiar]    │  │                                        │ │
│                 │  │  Hola, esto es una transcripción de... │ │
│  MODELO         │  └──────────────────────────────────────────┘ │
│  [base     ▼]   │  [↓ Descargar .txt]          [✕ Limpiar texto]│
│  PROGRESO       │                                               │
│  [========]     │                                               │
│  1/2 · audio    │                                               │
│                 │                                               │
│  [▶ WHISPER]    │                                               │
└─────────────────┴───────────────────────────────────────────────┘
```

## Requisitos del sistema

- Python 3.10 o superior
- **ffmpeg** instalado y accesible en el PATH del sistema
- Las librerías listadas en `requirements.txt`

### Instalar ffmpeg

| Sistema | Comando |
|---------|---------|
| macOS   | `brew install ffmpeg` |
| Ubuntu  | `sudo apt install ffmpeg` |
| Windows | Descarga desde [ffmpeg.org](https://ffmpeg.org/download.html) y añade al PATH |

## Instalación

```bash
# 1. Clona el repositorio
git clone https://github.com/shadowsaway/whisper.git
cd whisper

# 2. Crea un entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 3. Instala las dependencias
pip install -r requirements.txt
```

> **Nota:** `openai-whisper` descargará automáticamente el modelo seleccionado la primera vez que se ejecute.

## Uso

```bash
python whisper_app.py
```

1. Haz clic en **＋ Subir archivos** y selecciona uno o varios archivos de audio/video.
2. Elige el **modelo Whisper** según la precisión y velocidad deseadas (ver tabla abajo).
3. Pulsa el botón verde **▶ WHISPER** para iniciar la transcripción.
4. La transcripción aparecerá en el panel derecho con el idioma detectado automáticamente.
5. Usa **⧉ Copiar todo** o **↓ Descargar .txt** para exportar el resultado.

## Modelos disponibles

| Modelo  | Tamaño | VRAM  | Velocidad | Precisión |
|---------|--------|-------|-----------|-----------|
| tiny    | 39 MB  | ~1 GB | Muy rápido | Básica   |
| base    | 74 MB  | ~1 GB | Rápido    | Buena     |
| small   | 244 MB | ~2 GB | Moderado  | Muy buena |
| medium  | 769 MB | ~5 GB | Lento     | Alta      |
| large   | 1.5 GB | ~10 GB| Muy lento | Máxima    |

## Formatos soportados

**Audio:** mp3, wav, m4a, ogg, flac, aac  
**Video:** mp4, mov, avi, mkv, webm, wmv

## Características

- Detección automática del idioma
- Procesamiento de múltiples archivos en secuencia
- Barra de progreso en tiempo real
- Tema oscuro y moderno con fuentes monoespaciadas
- Panel de transcripción editable, con copia y descarga
- Manejo de errores por archivo (un error no detiene el resto)
- Selector de modelo Whisper integrado

## Dependencias

```
openai-whisper   — Motor de transcripción de OpenAI
ffmpeg-python    — Binding Python para ffmpeg (decodificación de video)
tkinter          — GUI (incluido en la instalación estándar de Python)
```
