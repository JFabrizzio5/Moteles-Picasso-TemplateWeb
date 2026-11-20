"""Dónde está hoy el Kairos de cada motel.

Kairos corre en una PC de cada motel detrás de un internet con IP dinámica: la
dirección cambia sin aviso (Toluca y Tláhuac cambiaron el 2026-11-20). La página
de ventas de los moteles que ya usa la empresa lleva, por motel, un botón
«Visitar Sitio» con la dirección vigente de su Kairos. Antes de leer, se consulta
esa página y, si un motel cambió de dirección y la nueva responde, se usa la nueva.

La dirección de esa página va solo en el entorno (`PICASSO_KAIROS_DIRECTORIO_URL`),
no en el repo. Sin ella, no se cambia nada.
"""

from __future__ import annotations

import logging
import os
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

import httpx

from ..models import FuenteKairos

log = logging.getLogger("picasso.finanzas")

VAR_DIRECTORIO = "PICASSO_KAIROS_DIRECTORIO_URL"
#: Segundos para la página y para probar cada dirección nueva.
ESPERA = 12.0

_MOTEL = re.compile(r"<h3[^>]*>\s*([^<&]+?)\s*(?:&nbsp;|<)", re.IGNORECASE)
_SITIO = re.compile(r'href="(https?://[^"/]+)/kairos/?"', re.IGNORECASE)


def nombre_llave(nombre: str) -> str:
    """«Tláhuac» y «TLAHUAC» son el mismo motel."""
    sin_acentos = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sin_acentos).strip().upper()


def leer_directorio(html: str) -> dict[str, str]:
    """Nombre del motel → dirección de su Kairos (`http://ip:puerto`).

    La página trae las ventas de hoy y las de ayer con los mismos moteles; se
    queda la primera dirección de cada uno.
    """
    direcciones: dict[str, str] = {}
    titulos = list(_MOTEL.finditer(html))
    for i, titulo in enumerate(titulos):
        fin = titulos[i + 1].start() if i + 1 < len(titulos) else len(html)
        sitio = _SITIO.search(html, titulo.end(), fin)
        nombre = nombre_llave(titulo.group(1))
        if sitio and nombre not in direcciones:
            direcciones[nombre] = sitio.group(1)
    return direcciones


@dataclass
class CambioDireccion:
    clave: str
    antes: str
    despues: str


async def _responde(http: httpx.AsyncClient, url_base: str) -> bool:
    """Hay un servidor contestando ahí (cualquier código HTTP cuenta)."""
    try:
        await http.get(f"{url_base.rstrip('/')}/kairos/Mobil.action")
    except httpx.HTTPError:
        return False
    return True


async def actualizar_direcciones(
    fuentes: Iterable[FuenteKairos],
    *,
    directorio_url: str | None = None,
    transporte: httpx.AsyncBaseTransport | None = None,
) -> list[CambioDireccion]:
    """Pone en cada fuente la dirección vigente, si cambió y la nueva responde.

    Nunca truena: si la página no responde o no trae a un motel, se queda la
    dirección que había. Regresa los cambios hechos (la sesión los guarda).
    """
    url = directorio_url if directorio_url is not None else os.environ.get(VAR_DIRECTORIO, "")
    if not url:
        return []
    cambios: list[CambioDireccion] = []
    http = httpx.AsyncClient(timeout=ESPERA, transport=transporte, follow_redirects=True)
    async with http:
        try:
            pagina = await http.get(url)
            pagina.raise_for_status()
        except httpx.HTTPError as e:
            log.warning("No se pudo leer el directorio de Kairos (%s).", type(e).__name__)
            return []
        vigentes = leer_directorio(pagina.text)
        for fuente in fuentes:
            nueva = vigentes.get(nombre_llave(fuente.nombre_kairos))
            antes = fuente.url_base.rstrip("/")
            if not nueva or nueva.rstrip("/") == antes:
                continue
            if not await _responde(http, nueva):
                log.warning("Kairos %s: %s no responde.", fuente.sucursal_clave, nueva)
                continue
            fuente.url_base = nueva.rstrip("/")
            cambios.append(CambioDireccion(fuente.sucursal_clave, antes, fuente.url_base))
            log.info("Kairos %s: %s → %s", fuente.sucursal_clave, antes, fuente.url_base)
    return cambios
