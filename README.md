# Compartir archivos en red local

Una página web sencilla para compartir archivos entre personas conectadas a la **misma red (Wi‑Fi o cable)**, sin internet.

Cada persona entra desde el navegador, escribe su nombre, sube sus archivos y puede ver y descargar lo que subieron los demás.

- Un solo archivo de Python, **sin instalar nada más**.
- Funciona en Windows, Mac y Linux.
- Muestra quién subió cada archivo y cuándo.
- Simplifica los nombres al guardar: quita tildes y cambia espacios y guiones por un solo guion (`Canción - año.mp3` → `Cancion-ano.mp3`).
- Si se repite un nombre de archivo, no se borra el anterior: el nuevo queda como `archivo-2.pdf`.

---

## Para quien hace de servidor (una sola persona)

### 1. Tener Python

Necesitas Python 3.8 o superior. Para comprobarlo, abre una terminal y escribe `python --version` (o `python3 --version` en Mac/Linux).

Si no lo tienes, descárgalo de [python.org](https://www.python.org/downloads/) **antes de quedarte sin internet**. En Windows, durante la instalación marca la casilla **"Add Python to PATH"**.

### 2. Descargar esta herramienta

Botón verde **Code → Download ZIP** en esta página, y descomprime la carpeta.

### 3. Iniciar el servidor

- **Windows:** doble clic en `iniciar_windows.bat`
- **Mac:** doble clic en `iniciar_mac.command` (la primera vez quizás debas hacer clic derecho → Abrir)
- **Linux:** en una terminal, `python3 servidor_archivos.py`

Se abre una ventana que muestra algo como:

```
Guardando archivos en: C:\Users\tu_nombre\compartir-audios-local\compartidos
Comparte esta dirección:  http://192.168.1.5:8000
```

**Esa dirección es la que le das a los demás.** No cierres la ventana mientras la usen.

### 4. Si Windows pregunta por el firewall

Haz clic en **Permitir acceso** y marca **Redes privadas**. Si no aceptas, los demás no van a poder entrar.

---

## Para todos los demás

1. Conéctate a la misma red Wi‑Fi que el servidor.
2. Abre el navegador (computador o celular) y escribe la dirección que te dieron, por ejemplo `http://192.168.1.5:8000`.
3. Escribe tu nombre, elige uno o varios archivos y presiona **Subir**.
4. Para bajar algo, haz clic en **Descargar**. Si haces clic en el nombre, se abre en el navegador.

---

## Opciones

Guardar los archivos en otra carpeta (por ejemplo, una carpeta sincronizada con Google Drive, para que se suban solos cuando vuelva internet):

```
python servidor_archivos.py "C:\Users\tu_nombre\Google Drive\Compartidos"
```

Usar otro puerto (por defecto es 8000):

```
python servidor_archivos.py compartidos 8080
```

El tamaño máximo por subida es de 500 MB. Se cambia en la línea `MAX_MB = 500` dentro de `servidor_archivos.py`.

---

## Problemas comunes

| Problema | Solución |
|---|---|
| Los demás no pueden abrir la página | Revisa que estén en la misma red y que hayas aceptado el firewall. Prueba primero desde tu propio celular. |
| Antes funcionaba y ahora no | El computador servidor se suspendió o cambió de red. Desactiva la suspensión mientras lo usen. |
| `python` no se reconoce | Reinstala Python marcando "Add Python to PATH", o usa `py servidor_archivos.py`. |
| La dirección cambió | Si el computador se reconecta, la IP puede cambiar. Vuelve a mirar la ventana del servidor. |

---

## Seguridad

No tiene contraseñas: **cualquiera conectado a la red puede subir y descargar**, y el nombre lo escribe cada persona sin verificación. Está pensado para grupos de confianza. No lo uses en redes públicas o con desconocidos.

Los archivos subidos se guardan en la carpeta `compartidos`, junto a un archivo oculto `.registro.json` con quién subió cada cosa.
