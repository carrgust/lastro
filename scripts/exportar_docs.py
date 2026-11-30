#!/usr/bin/env python3
"""Gera a pasta docs/ (GitHub Pages) com o resultado pré-calculado do motor."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
sys.path.insert(0, str(APP))

from app import montar_resultado  # noqa: E402
from motor import AVISO_SINTETICO, assinar_art  # noqa: E402


def main() -> None:
    docs = ROOT / "docs"
    (docs / "data").mkdir(parents=True, exist_ok=True)
    (docs / "static").mkdir(parents=True, exist_ok=True)
    (docs / "video").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(APP / "templates" / "index.html", docs / "index.html")
    shutil.copyfile(APP / "static" / "style.css", docs / "static" / "style.css")
    shutil.copyfile(APP / "static" / "app.js", docs / "static" / "app.js")

    bruto = json.loads((APP / "data" / "talhoes_sinteticos.json").read_text(encoding="utf-8"))
    itens = []
    for item in bruto["talhoes"]:
        bloco = montar_resultado(item["chave"])
        bloco["lastro_simulado"] = assinar_art(
            bloco["avaliacao"],
            nome="Ana Souza (agrônoma sintético)",
            crea="CREA-GO 000000/D (sintético)",
            parecer=(
                "Revisei o pacote de evidências sintéticas deste talhão de exemplo "
                "e concordo com o registro das regras, apenas para esta demonstração."
            ),
            data_assinatura="2026-11-30",
        )
        itens.append(bloco)
    saida = {
        "aviso_sintetico": AVISO_SINTETICO,
        "padrao": bruto.get("padrao"),
        "resultados": itens,
    }
    caminho = docs / "data" / "resultado.json"
    caminho.write_text(json.dumps(saida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"exportado {caminho} ({caminho.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
