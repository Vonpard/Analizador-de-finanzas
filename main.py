import logging
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

import finanzas_core as fc

logging.basicConfig(level=logging.INFO)

app = FastAPI()
fc.init_db()


class TextoGasto(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)


def verificar_origen(request: Request):
    """Bloquea peticiones enviadas desde otras páginas web (CSRF).
    El navegador siempre manda Origin en un POST con JSON; si viene, debe
    ser el mismo host que sirve la app."""
    origen = request.headers.get("origin")
    if origen and urlparse(origen).netloc != request.headers.get("host"):
        raise HTTPException(status_code=403, detail="Origen no permitido.")


@app.get("/", response_class=HTMLResponse)
def index():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()


@app.post("/registrar")
def registrar(datos: TextoGasto, request: Request):
    # Recibir JSON (no un formulario) obliga a otros sitios a pasar por CORS,
    # que esta app no habilita; verificar_origen cubre el resto.
    verificar_origen(request)
    try:
        guardados, omitidos = fc.registrar_gastos(datos.texto.strip())
    except fc.ErrorIA as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"gastos_guardados": guardados, "omitidos": omitidos}


@app.get("/gastos")
def gastos(limite: int = 50):
    return {"gastos": fc.listar_gastos(limite)}


@app.get("/resumen/categoria")
def resumen_categoria():
    return {"resumen": fc.resumen_por_categoria()}


@app.get("/resumen/mes")
def resumen_mes():
    return {"resumen": fc.resumen_por_mes()}
