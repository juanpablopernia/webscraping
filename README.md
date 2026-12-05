# Configurable Document Downloader

Herramienta Python para descargar documentos enlazados en páginas HTML, sin depender de un sitio específico.

## Instalación (Python 3.9+)

    python -m pip install -r requirements.txt

## Uso

Edita config.txt y reemplaza la URL de ejemplo por una página real.
Ejecuta:

    python downloader.py

También puedes usar distintas configuraciones:

    python downloader.py --config otro_sitio.txt

## Configuración

- url: página de origen.
- link_pattern: expresión regular para filtrar URLs de enlaces.
- extensions: extensiones permitidas, separadas por comas.
- output_dir: directorio relativo al archivo de configuración (o ruta absoluta).
- timeout: espera de conexión/lectura en segundos.
- delay: pausa entre descargas en segundos.
- max_mb: límite por documento.

Para PDF y CSV, por ejemplo, usa link_pattern = (?i)\.(pdf|csv)(?:$|[?#]) y extensions = pdf,csv.
Para enlaces dinámicos de PDF, usa un patrón que identifique esos enlaces y extensions = pdf.
Los PDF se validan por su firma; otros formatos no tienen validación específica.

El programa evita sobreescribir archivos usando un hash de la URL. No ejecuta JavaScript, no recorre otras páginas ni evita autenticación, CAPTCHA o restricciones. Respeta las condiciones de uso y permisos del sitio; descarga responsablemente.
