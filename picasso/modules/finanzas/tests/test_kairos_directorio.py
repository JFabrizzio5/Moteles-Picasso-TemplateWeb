# ruff: noqa: E501  (el HTML de ejemplo copia la forma de la página tal cual)
"""Dirección vigente de cada Kairos (los moteles tienen IP dinámica).

El HTML copia la forma de la página de ventas de los moteles; las direcciones
son inventadas (rangos de documentación, RFC 5737).
"""

from __future__ import annotations

import httpx
import pytest

from modules.finanzas.models import FuenteKairos
from modules.finanzas.services.kairos_directorio import (
    actualizar_direcciones,
    leer_directorio,
    nombre_llave,
)

DIRECTORIO = "http://directorio.ejemplo/ventas"

PAGINA = """
<div data-role="collapsible-set" data-theme="b" id="set">
  <div data-role="collapsible" id="set1" data-collapsed="true">
    <h3>CIRCUITO  &nbsp; &nbsp; <span class="numero">30</span>   &nbsp; &nbsp;      VENTAS  &nbsp; &nbsp;</h3>
    <table width="100%">
      <tr><td colspan="3"><a href="http://192.0.2.10:1000/kairos" data-role="button" data-icon="home">Visitar Sitio</a></td></tr>
      <tr><td width="180px">HOTEL SUITE</td><td width="80px" align="right">10</td><td></td></tr>
    </table>
  </div>
  <div data-role="collapsible" id="set5" data-collapsed="true">
    <h3>TLAHUAC  &nbsp; &nbsp; <span class="numero">29</span>   &nbsp; &nbsp;      VENTAS</h3>
    <table width="100%">
      <tr><td colspan="3"><a href="http://198.51.100.7:2000/kairos" data-role="button">Visitar Sitio</a></td></tr>
    </table>
  </div>
  <div data-role="collapsible" id="set6"><h3>SIN SITIO &nbsp; <span class="numero">0</span></h3><table></table></div>
</div>
<div id="two">
  <h3>TLAHUAC  &nbsp; <span class="numero">31</span></h3>
  <a href="http://203.0.113.99:2000/kairos">Visitar Sitio</a>
</div>
"""


def _fuente(clave: str, nombre: str, url: str) -> FuenteKairos:
    return FuenteKairos(sucursal_clave=clave, nombre_kairos=nombre, url_base=url)


def _red(*, vivos: set[str], directorio: str | None = PAGINA) -> httpx.MockTransport:
    def responder(request: httpx.Request) -> httpx.Response:
        if str(request.url) == DIRECTORIO:
            if directorio is None:
                raise httpx.ConnectTimeout("sin red", request=request)
            return httpx.Response(200, text=directorio)
        base = f"{request.url.scheme}://{request.url.netloc.decode()}"
        if base in vivos:
            return httpx.Response(500, text="Kairos vivo")  # cualquier código cuenta
        raise httpx.ConnectTimeout("no responde", request=request)

    return httpx.MockTransport(responder)


def test_lee_la_direccion_de_cada_motel_y_se_queda_con_la_primera() -> None:
    assert leer_directorio(PAGINA) == {
        "CIRCUITO": "http://192.0.2.10:1000",
        "TLAHUAC": "http://198.51.100.7:2000",
    }


def test_nombres_sin_acentos_ni_mayusculas() -> None:
    assert nombre_llave(" Tláhuac ") == "TLAHUAC"


@pytest.mark.asyncio
async def test_cambia_solo_la_que_cambio_y_responde() -> None:
    tla = _fuente("PER", "Tláhuac", "http://198.51.100.1:2000")
    cir = _fuente("CIR", "Circuito", "http://192.0.2.10:1000/")
    otro = _fuente("VAQ", "Vaqueritos", "http://192.0.2.50:1000")
    cambios = await actualizar_direcciones(
        [tla, cir, otro],
        directorio_url=DIRECTORIO,
        transporte=_red(vivos={"http://198.51.100.7:2000"}),
    )
    assert [(c.clave, c.antes, c.despues) for c in cambios] == [
        ("PER", "http://198.51.100.1:2000", "http://198.51.100.7:2000")
    ]
    assert tla.url_base == "http://198.51.100.7:2000"
    assert cir.url_base == "http://192.0.2.10:1000/"  # igual: no se toca
    assert otro.url_base == "http://192.0.2.50:1000"  # no está en el directorio


@pytest.mark.asyncio
async def test_si_la_nueva_no_responde_se_queda_la_que_habia() -> None:
    tla = _fuente("PER", "Tláhuac", "http://198.51.100.1:2000")
    cambios = await actualizar_direcciones(
        [tla], directorio_url=DIRECTORIO, transporte=_red(vivos=set())
    )
    assert cambios == []
    assert tla.url_base == "http://198.51.100.1:2000"


@pytest.mark.asyncio
async def test_sin_directorio_o_sin_red_no_cambia_nada() -> None:
    tla = _fuente("PER", "Tláhuac", "http://198.51.100.1:2000")
    vivos = {"http://198.51.100.7:2000"}
    assert (
        await actualizar_direcciones([tla], directorio_url="", transporte=_red(vivos=vivos)) == []
    )
    caido = _red(vivos=vivos, directorio=None)
    assert await actualizar_direcciones([tla], directorio_url=DIRECTORIO, transporte=caido) == []
    assert tla.url_base == "http://198.51.100.1:2000"
