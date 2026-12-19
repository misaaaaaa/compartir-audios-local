#!/usr/bin/env python3
"""
Servidor local para compartir archivos en una red sin internet.

Uso:
    python servidor_archivos.py                 # guarda en ./compartidos
    python servidor_archivos.py "C:/ruta/a/Mi unidad/Compartidos"   # carpeta de Drive
    python servidor_archivos.py ./compartidos 8080                  # carpeta y puerto

Solo usa la biblioteca estándar de Python (3.8+). No necesita internet.
"""
import html
import json
import os
import re
import socket
import sys
import threading
import unicodedata
from datetime import datetime
from email.parser import BytesParser
from email.policy import default as email_policy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote

CARPETA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "compartidos")
PUERTO = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
MAX_MB = 500  # tamaño máximo por subida
META = os.path.join(CARPETA, ".registro.json")
lock = threading.Lock()


def cargar_meta():
    try:
        with open(META, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def guardar_meta(meta):
    tmp = META + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    os.replace(tmp, META)


def nombre_seguro(nombre):
    nombre = os.path.basename(nombre.replace("\\", "/")).strip()
    nombre = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", nombre)
    return nombre.lstrip(".") or "archivo"


def simplificar(nombre):
    """Quita tildes y cambia espacios/guiones por un solo guion: 'Canción - año 2.mp3' -> 'Cancion-ano-2.mp3'."""
    base, ext = os.path.splitext(nombre_seguro(nombre))
    def limpiar(texto):
        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(c for c in texto if not unicodedata.combining(c))
        return re.sub(r"[\s\-\u2010-\u2015]+", "-", texto).strip("-")
    base, ext = limpiar(base), re.sub(r"\s+", "", limpiar(ext))
    return (base or "archivo") + ext


def nombre_libre(nombre):
    base, ext = os.path.splitext(nombre)
    candidato, n = nombre, 1
    while os.path.exists(os.path.join(CARPETA, candidato)):
        n += 1
        candidato = f"{base}-{n}{ext}"
    return candidato


def nombre_archivo(parte):
    """Lee el filename del encabezado crudo como UTF-8 (así lo envían los navegadores)."""
    crudo = parte.get("Content-Disposition", "")
    texto = str(crudo).encode("utf-8", "surrogateescape").decode("utf-8", "replace")
    m = re.search(r'filename="((?:[^"\\]|\\.)*)"', texto) or re.search(r"filename=([^;]+)", texto)
    return m.group(1).strip() if m else None


def tamano_legible(b):
    for u in ["B", "KB", "MB", "GB"]:
        if b < 1024:
            return f"{b:.0f} {u}" if u == "B" else f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.1f} TB"


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no envía nada, solo elige la interfaz
        return s.getsockname()[0]
    except OSError:
        return socket.gethostbyname(socket.gethostname())
    finally:
        s.close()


PAGINA = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Archivos compartidos</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:820px;margin:0 auto;padding:16px;background:#f6f6f4;color:#222}}
 h1{{font-size:1.4rem}} form{{background:#fff;padding:16px;border-radius:10px;border:1px solid #ddd;display:grid;gap:10px}}
 input,button{{font-size:1rem;padding:8px}} button{{background:#2b6cb0;color:#fff;border:0;border-radius:6px;cursor:pointer}}
 table{{width:100%;border-collapse:collapse;margin-top:20px;background:#fff;border-radius:10px;overflow:hidden}}
 th,td{{padding:10px;border-bottom:1px solid #eee;text-align:left;font-size:.95rem;word-break:break-word}}
 th{{background:#eef2f7}} .msg{{padding:10px;border-radius:6px;background:#e6f4ea;margin-bottom:12px}}
 .err{{background:#fde8e8}} .vacio{{color:#777;margin-top:20px}}
</style></head><body>
<h1>Archivos compartidos</h1>
{mensaje}
<form method="post" action="/subir" enctype="multipart/form-data">
 <label>Tu nombre <input name="nombre" required maxlength="60"></label>
 <label>Archivo(s) <input type="file" name="archivo" multiple required></label>
 <button type="submit">Subir</button>
</form>
{tabla}
</body></html>"""


class Manejador(BaseHTTPRequestHandler):
    def responder(self, codigo, cuerpo, tipo="text/html; charset=utf-8"):
        datos = cuerpo.encode("utf-8") if isinstance(cuerpo, str) else cuerpo
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def pagina(self, mensaje="", error=False):
        meta = cargar_meta()
        archivos = [f for f in os.listdir(CARPETA)
                    if not f.startswith(".") and os.path.isfile(os.path.join(CARPETA, f))]
        archivos.sort(key=lambda f: os.path.getmtime(os.path.join(CARPETA, f)), reverse=True)
        if archivos:
            filas = []
            for f in archivos:
                info = meta.get(f, {})
                ruta = os.path.join(CARPETA, f)
                filas.append(
                    f'<tr><td><a href="/ver/{quote(f)}" target="_blank">{html.escape(f)}</a></td>'
                    f'<td>{html.escape(info.get("subido_por", "—"))}</td>'
                    f'<td>{html.escape(info.get("fecha", "—"))}</td>'
                    f'<td>{tamano_legible(os.path.getsize(ruta))}</td>'
                    f'<td><a href="/bajar/{quote(f)}">Descargar</a></td></tr>')
            tabla = ("<table><tr><th>Archivo</th><th>Subido por</th><th>Fecha</th>"
                     "<th>Tamaño</th><th></th></tr>" + "".join(filas) + "</table>")
        else:
            tabla = '<p class="vacio">Todavía no hay archivos.</p>'
        msg = f'<div class="msg{" err" if error else ""}">{html.escape(mensaje)}</div>' if mensaje else ""
        return PAGINA.format(mensaje=msg, tabla=tabla)

    def do_GET(self):
        ruta = unquote(self.path.split("?")[0])
        if ruta == "/":
            return self.responder(200, self.pagina())
        for prefijo, adjunto in (("/ver/", False), ("/bajar/", True)):
            if ruta.startswith(prefijo):
                return self.enviar_archivo(ruta[len(prefijo):], adjunto)
        self.responder(404, "No encontrado", "text/plain; charset=utf-8")

    def enviar_archivo(self, nombre, adjunto):
        nombre = nombre_seguro(nombre)
        ruta = os.path.join(CARPETA, nombre)
        if not os.path.isfile(ruta):
            return self.responder(404, "No encontrado", "text/plain; charset=utf-8")
        import mimetypes
        tipo = mimetypes.guess_type(nombre)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(os.path.getsize(ruta)))
        disp = "attachment" if adjunto else "inline"
        self.send_header("Content-Disposition", f"{disp}; filename*=UTF-8''{quote(nombre)}")
        self.end_headers()
        with open(ruta, "rb") as f:
            while bloque := f.read(1024 * 1024):
                self.wfile.write(bloque)

    def do_POST(self):
        if self.path != "/subir":
            return self.responder(404, "No encontrado", "text/plain; charset=utf-8")
        largo = int(self.headers.get("Content-Length", 0))
        if largo > MAX_MB * 1024 * 1024:
            return self.responder(413, self.pagina(f"El archivo supera {MAX_MB} MB.", True))
        cuerpo = self.rfile.read(largo)
        ctype = self.headers.get("Content-Type", "")
        msg = BytesParser(policy=email_policy).parsebytes(
            b"Content-Type: " + ctype.encode("latin-1") + b"\r\n\r\n" + cuerpo)
        if not msg.is_multipart():
            return self.responder(400, self.pagina("Formulario inválido.", True))

        nombre_persona, subidos = "", []
        partes = list(msg.iter_parts())
        for p in partes:
            if p.get_param("name", header="content-disposition") == "nombre":
                nombre_persona = (p.get_payload(decode=True) or b"").decode("utf-8", "replace").strip()[:60]
        if not nombre_persona:
            return self.responder(400, self.pagina("Falta tu nombre.", True))

        with lock:
            meta = cargar_meta()
            for p in partes:
                if p.get_param("name", header="content-disposition") != "archivo":
                    continue
                original = nombre_archivo(p)
                datos = p.get_payload(decode=True) or b""
                if not original:
                    continue
                final = nombre_libre(simplificar(original))
                with open(os.path.join(CARPETA, final), "wb") as f:
                    f.write(datos)
                meta[final] = {"subido_por": nombre_persona,
                               "fecha": datetime.now().strftime("%d-%m-%Y %H:%M")}
                subidos.append(final)
            guardar_meta(meta)

        if not subidos:
            return self.responder(400, self.pagina("No llegó ningún archivo.", True))
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, fmt, *args):
        print(f"[{datetime.now():%H:%M:%S}] {self.client_address[0]} {fmt % args}")


if __name__ == "__main__":
    os.makedirs(CARPETA, exist_ok=True)
    servidor = ThreadingHTTPServer(("0.0.0.0", PUERTO), Manejador)
    print(f"Guardando archivos en: {CARPETA}")
    print(f"Comparte esta dirección:  http://{ip_local()}:{PUERTO}")
    print("Ctrl+C para detener.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
