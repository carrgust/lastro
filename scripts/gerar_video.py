#!/usr/bin/env python3
"""Monta o vídeo da demo com slides, capturas de tela, say e ffmpeg."""

from __future__ import annotations

import json
import shutil
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "tmp-video"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BASE = "http://127.0.0.1:8788"
LARGURA, ALTURA = 1440, 900


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


def fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    candidatos = {
        "serif": [
            "/System/Library/Fonts/NewYork.ttf",
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
        ],
        "sans": [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ],
        "sans-bold": [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ],
    }
    for caminho in candidatos[nome]:
        p = Path(caminho)
        if p.exists():
            return ImageFont.truetype(str(p), tamanho)
    return ImageFont.load_default()


def slide(nome: str, titulo: str, linhas: list[str], rodape: str = "Dados sintéticos de exemplo") -> Path:
    img = Image.new("RGB", (LARGURA, ALTURA), "#10241a")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 820, LARGURA, ALTURA), fill="#1b3d2a")
    d.rectangle((0, 0, 18, ALTURA), fill="#b45a28")
    d.text((80, 80), "LASTRO", font=fonte("serif", 36), fill="#e3c49a")
    wrap_titulo = textwrap.wrap(titulo, width=28)
    y = 180
    for linha in wrap_titulo:
        d.text((80, y), linha, font=fonte("serif", 64), fill="#f7f1e4")
        y += 78
    y += 20
    for linha in linhas:
        for pedaco in textwrap.wrap(linha, width=48):
            d.text((80, y), pedaco, font=fonte("sans", 32), fill="#efe6d6")
            y += 44
        y += 10
    d.text((80, 850), rodape, font=fonte("sans", 22), fill="#f7f1e4")
    saida = TMP / nome
    img.save(saida, "PNG")
    return saida


def capturar() -> dict[str, Path]:
    from playwright.sync_api import sync_playwright

    alvos = {
        "visao.png": f"{BASE}/",
        "grafo.png": f"{BASE}/#grafo-sec",
        "regras.png": f"{BASE}/#regras-sec",
        "laudo.png": f"{BASE}/#laudo-sec",
        "art.png": f"{BASE}/?assinado=1#art-sec",
    }
    caminhos = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": LARGURA, "height": ALTURA})
        for nome, url in alvos.items():
            page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(800)
            ancora = url.rsplit("#", 1)
            if len(ancora) == 2:
                loc = page.locator("#" + ancora[1])
                if loc.count():
                    loc.first.scroll_into_view_if_needed()
                    page.wait_for_timeout(400)
            destino = TMP / nome
            page.screenshot(path=str(destino), full_page=False)
            caminhos[nome] = destino
        browser.close()
    return caminhos


def narrar(nome: str, texto: str) -> Path:
    aiff = TMP / f"{nome}.aiff"
    run(["say", "-v", "Luciana", "-r", "165", "-o", str(aiff), texto])
    return aiff


def clipe(nome: str, imagem: Path, audio: Path) -> Path:
    saida = TMP / f"{nome}.mp4"
    dur = duration(audio)
    # um pouco de margem para o áudio não cortar
    run([
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "25", "-i", str(imagem),
        "-i", str(audio),
        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
        "-vf", f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=decrease,pad={LARGURA}:{ALTURA}:(ow-iw)/2:(oh-ih)/2",
        "-c:a", "aac", "-b:a", "160k",
        "-t", f"{dur:.3f}",
        "-shortest",
        str(saida),
    ])
    return saida


def juntar(clipes: list[Path], destino: Path) -> Path:
    lista = TMP / "lista.txt"
    lista.write_text("".join(f"file '{p.resolve()}'\n" for p in clipes), encoding="utf-8")
    bruto = TMP / "bruto.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(bruto)])
    run([
        "ffmpeg", "-y", "-i", str(bruto),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
        str(destino),
    ])
    return destino


def main() -> None:
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)

    textos = {
        "s1": (
            "No crédito rural acima de trezentos hectares, o monitoramento por satélite já é obrigatório desde março de dois mil e vinte e seis, pela Resolução C M N cinco mil duzentos e sessenta e sete. "
            "O que ainda falta é um laudo padronizado, auditável por talhão, com responsabilidade profissional. "
            "Este laudo não é lastro jurídico da CPR. Ele acompanha o título registrado e serve a quem empresta, securitiza ou segura."
        ),
        "s2": (
            "O Lastro começa pelo motor determinístico. Em Python puro, ele cruza MapBiomas, imagens Sentinel com N D V I, o Cadastro Ambiental Rural e o zoneamento climático, o ZARC. "
            "Cada fonte liga-se a uma regra. Cada regra vira um token de evidência, com identificador, status e hash. "
            "Nesta demo, os dados são sintéticos. A produtividade e o risco saem de uma fórmula visível, não de um modelo de linguagem."
        ),
        "s3": (
            "A inteligência artificial só redige o laudo a partir desse pacote. Ela não decide e não inventa número. "
            "Quem revisa é um agrônomo com registro no CREA, que assina a ART. "
            "Nesta demonstração, a assinatura é simulada. Na operação real, a responsabilidade técnica é do profissional."
        ),
        "s4": (
            "Quando a ART é assinada, os tokens de evidência entram no laudo que acompanha a CPR registrada na B3 ou na CERC. "
            "Token, aqui, não é criptoativo e não capta recurso. É um fato datado, auditável, para credor, securitizadora e seguradora."
        ),
        "s5": (
            "Lastro: um laudo de safra padronizado, por talhão, para acompanhar a CPR. "
            "Abra a demo no navegador, sem login e sem instalar nada. Confira o motor, o grafo e o rascunho do laudo."
        ),
    }

    audios = {k: narrar(k, v) for k, v in textos.items()}
    durs = {k: duration(p) for k, p in audios.items()}
    total = sum(durs.values())
    print("duracoes", json.dumps(durs, indent=2), "total", total)
    if total > 175:
        raise SystemExit(f"narração longa demais: {total:.1f}s")

    caps = capturar()
    slides = {
        "s1": slide(
            "slide-problema.png",
            "O satélite já é obrigatório. Falta o laudo auditável.",
            [
                "Resolução CMN 5.267, crédito rural acima de 300 ha, desde março de 2026.",
                "O laudo acompanha a CPR registrada. Não é lastro jurídico do título.",
            ],
        ),
        "s5": slide(
            "slide-cta.png",
            "Abra a demo, sem login.",
            [
                "carrgust.github.io/lastro",
                "Dados sintéticos. Motor determinístico. ART simulada.",
            ],
            rodape="Hack Brasil 2026 · Pagamentos e finanças",
        ),
    }

    clipes = [
        clipe("c1", slides["s1"], audios["s1"]),
        clipe("c2", caps["grafo.png"], audios["s2"]),
        clipe("c3", caps["laudo.png"], audios["s3"]),
        clipe("c4", caps["art.png"], audios["s4"]),
        clipe("c5", slides["s5"], audios["s5"]),
    ]
    # também guarda a visão geral para arquivo, útil se precisar
    shutil.copy(caps["visao.png"], TMP / "captura-visao.png")
    shutil.copy(caps["regras.png"], TMP / "captura-regras.png")

    destino_repo = ROOT / "docs" / "video" / "lastro-demo.mp4"
    destino_repo.parent.mkdir(parents=True, exist_ok=True)
    juntar(clipes, destino_repo)
    destino_fomento = Path("/Users/gustavocarriconde/github/hackaton-ai/opportunities/lastro-2026/lastro-demo.mp4")
    shutil.copyfile(destino_repo, destino_fomento)
    tamanho = destino_repo.stat().st_size
    dur = duration(destino_repo)
    print(f"video {destino_repo} {dur:.2f}s {tamanho} bytes")
    if dur > 180:
        raise SystemExit("vídeo passou de 180 segundos")
    if tamanho > 50 * 1024 * 1024:
        print("acima de 50MB, recomprimindo")
        menor = TMP / "lastro-demo-leve.mp4"
        run([
            "ffmpeg", "-y", "-i", str(destino_repo),
            "-c:v", "libx264", "-crf", "28", "-preset", "medium",
            "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
            str(menor),
        ])
        shutil.copyfile(menor, destino_repo)
        shutil.copyfile(menor, destino_fomento)
        print("recomprimido", destino_repo.stat().st_size, "bytes", duration(destino_repo))


if __name__ == "__main__":
    main()
