import argparse
import configparser
import hashlib
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

import requests
from bs4 import BeautifulSoup


def download(config_path):
    config = configparser.ConfigParser(interpolation=None)
    if not config.read(config_path, encoding="utf-8"):
        raise ValueError(f"No se encontró {config_path}")
    cfg = config["download"]
    url = cfg["url"].strip()
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("La URL debe ser HTTP o HTTPS")
    pattern = re.compile(cfg["link_pattern"])
    extensions = {x.strip().lower().lstrip(".") for x in cfg["extensions"].split(",")}
    output = Path(config_path).resolve().parent / cfg["output_dir"]
    timeout = cfg.getfloat("timeout", 30)
    delay = cfg.getfloat("delay", 1)
    limit = cfg.getint("max_mb", 50) * 1024 * 1024
    if timeout <= 0 or delay < 0 or limit <= 0:
        raise ValueError("Configuración de límites inválida")
    output.mkdir(parents=True, exist_ok=True)
    downloaded = skipped = failed = 0
    with requests.Session() as session:
        session.headers["User-Agent"] = "DocumentDownloader/1.0"
        with session.get(url, timeout=timeout) as response:
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")
            links = list(dict.fromkeys(
                urljoin(response.url, a["href"]).split("#")[0]
                for a in soup.select("a[href]")
            ))
        links = [u for u in links if urlsplit(u).scheme in ("http", "https")
                 and pattern.search(u)]
        print(f"Enlaces encontrados: {len(links)}")
        for link in links:
            raw = unquote(urlsplit(link).path.rsplit("/", 1)[-1])
            name = re.sub(r"[^a-zA-Z0-9._-]", "_", raw).strip(".") or "document"
            ext = Path(name).suffix.lower().lstrip(".")
            if ext not in extensions:
                if len(extensions) != 1:
                    print(f"Omitido: extensión desconocida: {link}")
                    skipped += 1
                    continue
                ext = next(iter(extensions))
                name += "." + ext
            digest = hashlib.sha256(link.encode()).hexdigest()[:12]
            target = output / f"{Path(name).stem[:100]}_{digest}.{ext}"
            temp = target.with_suffix(target.suffix + ".part")
            if target.exists():
                skipped += 1
                continue
            try:
                time.sleep(delay)
                with session.get(link, timeout=timeout, stream=True) as res:
                    res.raise_for_status()
                    if "text/html" in res.headers.get("Content-Type", "").lower():
                        raise ValueError("La respuesta es HTML")
                    size = 0
                    with temp.open("wb") as file:
                        for chunk in res.iter_content(65536):
                            size += len(chunk)
                            if size > limit:
                                raise ValueError("Archivo supera el límite")
                            file.write(chunk)
                    with temp.open("rb") as file:
                        header = file.read(1024)
                    if not size or (ext == "pdf" and b"%PDF-" not in header):
                        raise ValueError("Documento vacío o PDF inválido")
                    temp.replace(target)
                downloaded += 1
                print(f"Descargado: {target.name}")
            except (requests.RequestException, OSError, ValueError) as exc:
                temp.unlink(missing_ok=True)
                failed += 1
                print(f"Error: {link}: {exc}")
    print(f"Descargados: {downloaded} | Omitidos: {skipped} | Errores: {failed}")
    return int(failed > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Descargador configurable de documentos web")
    parser.add_argument("--config", default="config.txt")
    args = parser.parse_args()
    try:
        raise SystemExit(download(args.config))
    except (requests.RequestException, OSError, ValueError, KeyError, configparser.Error, re.error) as exc:
        parser.exit(1, f"Error: {exc}\n")
