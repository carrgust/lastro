"""Lastro: demo local do laudo de safra para crédito rural (FastAPI)."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from motor import AVISO_SINTETICO, assinar_art, avaliar

ROOT = Path(__file__).resolve().parent
DADOS_PATH = ROOT / "data" / "talhoes_sinteticos.json"
LAUDOS_DIR = ROOT / "data" / "laudos"

app = FastAPI(
    title="Lastro",
    description="Laudo de safra que vira lastro de crédito rural. Demo com dados sintéticos.",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class PedidoArt(BaseModel):
    talhao: str = "soja-ok"
    nome: str = Field(min_length=3, max_length=120)
    crea: str = Field(min_length=3, max_length=80)
    parecer: str = Field(min_length=8, max_length=2000)
    data_assinatura: str | None = None


def _pacote_bruto() -> dict:
    return json.loads(DADOS_PATH.read_text(encoding="utf-8"))


def _talhao(chave: str) -> dict:
    pacote = _pacote_bruto()
    for item in pacote["talhoes"]:
        if item["chave"] == chave or item["id"] == chave:
            return item
    raise HTTPException(status_code=404, detail=f"Talhão de exemplo '{chave}' não encontrado.")


def _laudo_arquivo(chave: str) -> dict:
    caminho = LAUDOS_DIR / f"{chave}.md"
    if not caminho.exists():
        caminho = LAUDOS_DIR / "soja-ok.md"
    if not caminho.exists():
        return {
            "chave": chave,
            "origem": "ausente",
            "aviso": "O rascunho da IA ainda não foi gravado em arquivo.",
            "texto": "",
        }
    return {
        "chave": chave,
        "arquivo": str(caminho.name),
        "origem": "arquivo_estatico",
        "aviso": (
            "Este texto foi redigido previamente por um modelo de linguagem a partir "
            "do pacote de evidências do motor determinístico e gravado em arquivo. "
            "A demo não chama API de linguagem. Todos os números vêm do motor."
        ),
        "texto": caminho.read_text(encoding="utf-8"),
    }


def montar_resultado(chave: str) -> dict:
    talhao = _talhao(chave)
    avaliado = avaliar(talhao)
    bruto = _pacote_bruto()
    return {
        "aviso_sintetico": AVISO_SINTETICO,
        "padrao": bruto.get("padrao"),
        "talhoes_disponiveis": [
            {
                "chave": item["chave"],
                "id": item["id"],
                "nome": item["nome"],
                "cultura": item["cultura"],
            }
            for item in bruto["talhoes"]
        ],
        "avaliacao": avaliado,
        "laudo": _laudo_arquivo(chave),
    }


@app.get("/", response_class=HTMLResponse)
def inicio() -> str:
    return (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


@app.get("/api/saude")
def saude() -> dict:
    return {"ok": True, "servico": "lastro", "aviso": AVISO_SINTETICO}


@app.get("/api/resultado")
def resultado(talhao: str = "soja-ok") -> JSONResponse:
    return JSONResponse(montar_resultado(talhao))


@app.post("/api/art/assinar")
def assinar(pedido: PedidoArt) -> JSONResponse:
    avaliado = avaliar(_talhao(pedido.talhao))
    data = pedido.data_assinatura or date.today().isoformat()
    try:
        lastro = assinar_art(
            avaliado,
            nome=pedido.nome,
            crea=pedido.crea,
            parecer=pedido.parecer,
            data_assinatura=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return JSONResponse({"avaliacao": avaliado, "lastro": lastro})


@app.get("/api/exportar")
def exportar() -> JSONResponse:
    """Pacote completo usado também pela versão estática."""
    bruto = _pacote_bruto()
    itens = []
    for item in bruto["talhoes"]:
        bloco = montar_resultado(item["chave"])
        lastro = assinar_art(
            bloco["avaliacao"],
            nome="Ana Souza (agrônoma sintético)",
            crea="CREA-GO 000000/D (sintético)",
            parecer=(
                "Revisei o pacote de evidências sintéticas deste talhão de exemplo "
                "e concordo com o registro das regras, apenas para esta demonstração."
            ),
            data_assinatura="2026-11-30",
        )
        bloco["lastro_simulado"] = lastro
        itens.append(bloco)
    return JSONResponse({
        "aviso_sintetico": AVISO_SINTETICO,
        "padrao": bruto.get("padrao"),
        "resultados": itens,
    })
