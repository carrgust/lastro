"""Motor determinístico de evidências do Lastro.

Todo número de produtividade e risco sai daqui, com regras e fórmulas
explícitas. A IA de linguagem não entra neste módulo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from hashlib import sha256
import json
from statistics import mean
from typing import Any, Iterable


VERSAO_MOTOR = "1.0.0"
VERSAO_REGRAS = "1.0.0"
AVISO_SINTETICO = (
    "DADOS SINTÉTICOS DE EXEMPLO. Não representam um imóvel, um produtor, "
    "um profissional ou uma operação de crédito reais."
)
AVISO_TOKEN = (
    "Token, neste sistema, é uma unidade estruturada de evidência "
    "(regra, fonte, data e resultado). Não é criptoativo e não serve "
    "para captar recursos."
)

# Hipótese de engenharia da demo, não é coeficiente agronômico oficial.
# produtividade_sc_ha = base + fator_ndvi * ndvi_pico, com recortes.
FATORES_PRODUTIVIDADE = {
    "soja": {"base": 18.0, "fator_ndvi": 48.0, "minimo": 15.0, "maximo": 75.0, "unidade": "sc/ha"},
    "milho": {"base": 12.0, "fator_ndvi": 80.0, "minimo": 8.0, "maximo": 140.0, "unidade": "sc/ha"},
}

# Hipótese da demo: após este número de dias, espera-se NDVI mínimo.
NDVI_ESPERADO = {
    "soja": {"dias_estabelecimento": 40, "ndvi_estabelecido": 0.45, "ndvi_pico_ok": 0.60},
    "milho": {"dias_estabelecimento": 35, "ndvi_estabelecido": 0.40, "ndvi_pico_ok": 0.55},
}

NUVEM_MAXIMA = 0.30
PESO_ALERTA = 20
PESO_ATENCAO = 8
PESO_INCONCLUSIVO = 15
PESO_ZARC = {"20": 10, "30": 25, "40": 45}


@dataclass
class ResultadoRegra:
    id: str
    nome: str
    fonte: str
    status: str
    valor_observado: Any
    limiar: Any
    detalhe: str
    evidencias: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "nome": self.nome,
            "fonte": self.fonte,
            "status": self.status,
            "valor_observado": self.valor_observado,
            "limiar": self.limiar,
            "detalhe": self.detalhe,
            "evidencias": list(self.evidencias),
        }


def _iso(valor: str) -> date:
    return date.fromisoformat(valor)


def _arred(valor: float, casas: int = 2) -> float:
    return round(float(valor) + 1e-12, casas)


def hash_canonico(payload: Any) -> str:
    texto = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(texto.encode("utf-8")).hexdigest()


def cenas_validas(sentinel: dict[str, Any]) -> list[dict[str, Any]]:
    validas = []
    for cena in sentinel.get("cenas", []):
        if not cena.get("valida"):
            continue
        if cena.get("ndvi") is None:
            continue
        if float(cena.get("nuvem", 1)) > NUVEM_MAXIMA:
            continue
        validas.append(cena)
    return validas


def regra_car_01(talhao: dict[str, Any]) -> ResultadoRegra:
    car = talhao["car"]
    fora = float(car.get("fracao_fora", 0))
    contido = bool(car.get("contido_no_imovel"))
    if contido and fora <= 0:
        status, detalhe = "ok", "O polígono do talhão está contido no perímetro sintético do imóvel no CAR."
    elif fora < 0.02:
        status, detalhe = "atencao", "Há uma fração pequena do talhão fora do perímetro sintético do imóvel."
    else:
        status, detalhe = "alerta", "Parte relevante do talhão cai fora do perímetro sintético do imóvel no CAR."
    return ResultadoRegra(
        id="L-CAR-01",
        nome="Contenção do talhão no imóvel",
        fonte="CAR",
        status=status,
        valor_observado={"contido_no_imovel": contido, "fracao_fora": _arred(fora, 4)},
        limiar={"fracao_fora_atencao": 0.0, "fracao_fora_alerta": 0.02},
        detalhe=detalhe,
        evidencias=[car.get("recibo_sintetico", "")],
    )


def regra_car_02(talhao: dict[str, Any]) -> ResultadoRegra:
    car = talhao["car"]
    app = float(car.get("sobreposicao_app_ha", 0))
    reserva = float(car.get("sobreposicao_reserva_legal_ha", 0))
    area = float(talhao["area_ha"])
    fracao = (app + reserva) / area if area else 0.0
    if app <= 0 and reserva <= 0:
        status = "ok"
        detalhe = "Não há sobreposição declarada com APP ou Reserva Legal no cadastro sintético."
    elif fracao > 0.10:
        status = "alerta"
        detalhe = "A sobreposição com temas ambientais sintéticos supera 10% da área do talhão. Isto não é juízo jurídico de regularidade."
    else:
        status = "atencao"
        detalhe = "Há sobreposição com tema ambiental no cadastro sintético. O motor apenas registra o fato, sem juízo jurídico."
    return ResultadoRegra(
        id="L-CAR-02",
        nome="Sobreposição com temas ambientais do CAR",
        fonte="CAR",
        status=status,
        valor_observado={
            "sobreposicao_app_ha": _arred(app, 4),
            "sobreposicao_reserva_legal_ha": _arred(reserva, 4),
            "fracao_sobreposta": _arred(fracao, 4),
        },
        limiar={"fracao_alerta": 0.10},
        detalhe=detalhe,
        evidencias=[car.get("recibo_sintetico", "")],
    )


def regra_mb_01(talhao: dict[str, Any]) -> ResultadoRegra:
    mb = talhao["mapbiomas"]
    observada = mb["classe_predominante"]
    esperada = mb["classe_esperada_cultura"]
    if observada == esperada:
        status = "ok"
        detalhe = f"A classe predominante ({observada}) é compatível com a cultura declarada."
    else:
        status = "alerta"
        detalhe = f"A classe predominante ({observada}) não é a esperada para a cultura ({esperada})."
    return ResultadoRegra(
        id="L-MB-01",
        nome="Classe de cobertura versus cultura declarada",
        fonte="MapBiomas",
        status=status,
        valor_observado={"classe_predominante": observada, "ano_recente": mb.get("ano_recente")},
        limiar={"classe_esperada": esperada},
        detalhe=detalhe,
        evidencias=[f"MapBiomas {mb.get('ano_recente')}"],
    )


def regra_mb_02(talhao: dict[str, Any]) -> ResultadoRegra:
    historico = talhao["mapbiomas"].get("historico", [])
    classes = [item["classe"] for item in historico]
    mudancas = [
        {"de": classes[i - 1], "para": classes[i], "ano": historico[i]["ano"]}
        for i in range(1, len(classes))
        if classes[i] != classes[i - 1]
    ]
    nativa_para_agricultura = any(
        m["de"].startswith("vegetacao") and "agricultura" in m["para"] for m in mudancas
    )
    if not mudancas:
        status = "ok"
        detalhe = "Não há mudança de classe no histórico sintético do MapBiomas."
    elif nativa_para_agricultura:
        status = "alerta"
        detalhe = "O histórico sintético registra conversão de vegetação nativa para agricultura."
    else:
        status = "atencao"
        detalhe = "Há mudança de classe no histórico sintético, sem conversão nativa-agricultura detectada pela regra."
    return ResultadoRegra(
        id="L-MB-02",
        nome="Mudança de cobertura no histórico",
        fonte="MapBiomas",
        status=status,
        valor_observado={"classes": classes, "mudancas": mudancas},
        limiar={"alerta": "conversao de vegetacao nativa para agricultura"},
        detalhe=detalhe,
        evidencias=[f"{item['ano']}:{item['classe']}" for item in historico],
    )


def _resumo_ndvi(talhao: dict[str, Any]) -> dict[str, Any]:
    sentinel = talhao["sentinel"]
    validas = cenas_validas(sentinel)
    ndvis = [float(c["ndvi"]) for c in validas]
    resumo = {
        "cenas_totais": len(sentinel.get("cenas", [])),
        "cenas_validas": len(validas),
        "minimo_exigido": int(sentinel.get("ndvi_minimo_cenas_validas", 4)),
        "ndvi_pico": _arred(max(ndvis), 4) if ndvis else None,
        "ndvi_medio": _arred(mean(ndvis), 4) if ndvis else None,
        "primeira_cena": validas[0]["data"] if validas else None,
        "ultima_cena": validas[-1]["data"] if validas else None,
        "serie": [{"data": c["data"], "ndvi": _arred(float(c["ndvi"]), 4)} for c in validas],
    }
    return resumo


def regra_s2_01(talhao: dict[str, Any]) -> ResultadoRegra:
    resumo = _resumo_ndvi(talhao)
    if resumo["cenas_validas"] >= resumo["minimo_exigido"]:
        status = "ok"
        detalhe = (
            f"Série NDVI com {resumo['cenas_validas']} cenas válidas "
            f"(mínimo {resumo['minimo_exigido']}). Pico {resumo['ndvi_pico']}."
        )
    else:
        status = "inconclusivo"
        detalhe = (
            f"Cenas válidas insuficientes ({resumo['cenas_validas']} de "
            f"{resumo['minimo_exigido']}). O motor não inventa vegetação."
        )
    return ResultadoRegra(
        id="L-S2-01",
        nome="Série NDVI da safra",
        fonte="Sentinel",
        status=status,
        valor_observado=resumo,
        limiar={"cenas_validas_minimas": resumo["minimo_exigido"], "nuvem_maxima": NUVEM_MAXIMA},
        detalhe=detalhe,
        evidencias=[f"{p['data']}:{p['ndvi']}" for p in resumo["serie"]],
    )


def regra_s2_02(talhao: dict[str, Any]) -> ResultadoRegra:
    cultura = talhao["cultura"]
    esperado = NDVI_ESPERADO[cultura]
    resumo = _resumo_ndvi(talhao)
    plantio = _iso(talhao["data_plantio"])
    if resumo["ndvi_pico"] is None:
        return ResultadoRegra(
            id="L-S2-02",
            nome="Consistência fenológica do NDVI",
            fonte="Sentinel",
            status="inconclusivo",
            valor_observado=resumo,
            limiar=esperado,
            detalhe="Sem cenas válidas para avaliar a curva fenológica.",
            evidencias=[],
        )
    pico = resumo["ndvi_pico"]
    ndvi_apos = []
    for ponto in resumo["serie"]:
        dias = (_iso(ponto["data"]) - plantio).days
        if dias >= esperado["dias_estabelecimento"]:
            ndvi_apos.append(ponto["ndvi"])
    estabelecido = max(ndvi_apos) if ndvi_apos else None
    if pico < esperado["ndvi_estabelecido"]:
        status = "alerta"
        detalhe = (
            f"O pico de NDVI ({pico}) ficou abaixo do mínimo de estabelecimento "
            f"({esperado['ndvi_estabelecido']}), hipótese da demo."
        )
    elif pico < esperado["ndvi_pico_ok"] or (estabelecido is not None and estabelecido < esperado["ndvi_estabelecido"]):
        status = "atencao"
        detalhe = (
            f"A curva é frágil: pico {pico} abaixo de {esperado['ndvi_pico_ok']} "
            "ou NDVI de estabelecimento abaixo do esperado (hipótese da demo)."
        )
    else:
        status = "ok"
        detalhe = (
            f"A curva é compatível com o estabelecimento da cultura: pico {pico}, "
            f"limiar de pico {esperado['ndvi_pico_ok']} (hipótese da demo)."
        )
    return ResultadoRegra(
        id="L-S2-02",
        nome="Consistência fenológica do NDVI",
        fonte="Sentinel",
        status=status,
        valor_observado={"ndvi_pico": pico, "ndvi_max_apos_estabelecimento": estabelecido, "dias_estabelecimento": esperado["dias_estabelecimento"]},
        limiar=esperado,
        detalhe=detalhe,
        evidencias=[f"{p['data']}:{p['ndvi']}" for p in resumo["serie"]],
    )


def regra_s2_03(talhao: dict[str, Any]) -> ResultadoRegra:
    resumo = _resumo_ndvi(talhao)
    n, minimo = resumo["cenas_validas"], resumo["minimo_exigido"]
    if n >= minimo + 2:
        status, detalhe = "ok", f"Qualidade de observação suficiente: {n} cenas válidas."
    elif n >= minimo:
        status, detalhe = "atencao", f"Qualidade no limite: {n} cenas válidas, mínimo {minimo}."
    else:
        status, detalhe = "inconclusivo", f"Observação insuficiente: {n} cenas válidas, mínimo {minimo}."
    return ResultadoRegra(
        id="L-S2-03",
        nome="Qualidade da observação (nuvem e lacunas)",
        fonte="Sentinel",
        status=status,
        valor_observado={"cenas_validas": n, "cenas_totais": resumo["cenas_totais"]},
        limiar={"minimo": minimo, "nuvem_maxima": NUVEM_MAXIMA},
        detalhe=detalhe,
        evidencias=[f"validas={n}", f"totais={resumo['cenas_totais']}"],
    )


def regra_zarc_01(talhao: dict[str, Any]) -> ResultadoRegra:
    zarc = talhao["zarc"]
    plantio = _iso(talhao["data_plantio"])
    inicio, fim = _iso(zarc["janela_inicio"]), _iso(zarc["janela_fim"])
    dentro = inicio <= plantio <= fim
    if dentro:
        status = "ok"
        detalhe = (
            f"A data de plantio declarada ({plantio.isoformat()}) está dentro da janela "
            f"sintética {inicio.isoformat()} a {fim.isoformat()}."
        )
    else:
        status = "alerta"
        detalhe = (
            f"A data de plantio declarada ({plantio.isoformat()}) está fora da janela "
            f"sintética {inicio.isoformat()} a {fim.isoformat()}."
        )
    return ResultadoRegra(
        id="L-ZARC-01",
        nome="Janela de plantio do ZARC",
        fonte="ZARC",
        status=status,
        valor_observado={"data_plantio": plantio.isoformat(), "dentro_da_janela": dentro},
        limiar={"janela_inicio": inicio.isoformat(), "janela_fim": fim.isoformat()},
        detalhe=detalhe,
        evidencias=[zarc.get("portaria_sintetica", "")],
    )


def regra_zarc_02(talhao: dict[str, Any]) -> ResultadoRegra:
    zarc = talhao["zarc"]
    classe = str(zarc["classe_risco"])
    if classe == "20":
        status, detalhe = "ok", "Classe de risco climático sintética 20 (menor entre as classes da demo)."
    elif classe == "30":
        status, detalhe = "atencao", "Classe de risco climático sintética 30 (intermediária na demo)."
    else:
        status, detalhe = "alerta", f"Classe de risco climático sintética {classe} (mais alta na demo)."
    return ResultadoRegra(
        id="L-ZARC-02",
        nome="Classe de risco climático do ZARC",
        fonte="ZARC",
        status=status,
        valor_observado={"classe_risco": classe},
        limiar={"classes_possiveis": zarc.get("classes_possiveis", ["20", "30", "40"])},
        detalhe=detalhe,
        evidencias=[zarc.get("portaria_sintetica", "")],
    )


def regra_int_01(regras: Iterable[ResultadoRegra]) -> ResultadoRegra:
    outras = [r for r in regras if r.id != "L-INT-01"]
    status_set = {r.status for r in outras}
    zarc_ok = any(r.id == "L-ZARC-01" and r.status == "ok" for r in outras)
    ndvi_alerta = any(r.id == "L-S2-02" and r.status == "alerta" for r in outras)
    conflito = zarc_ok and ndvi_alerta
    if "alerta" in status_set:
        status = "alerta"
        detalhe = "Há pelo menos um alerta em outra regra. O pacote não pode ser apresentado como monótono."
    elif "inconclusivo" in status_set:
        status = "inconclusivo"
        detalhe = "Há regra inconclusiva. O laudo deve declarar a lacuna."
    elif "atencao" in status_set:
        status = "atencao"
        detalhe = "Há pontos de atenção. O laudo deve listá-los."
    else:
        status = "ok"
        detalhe = "As regras individuais não apontaram alerta nem lacuna."
    if conflito:
        detalhe += " Conflito explícito: janela ZARC ok e curva NDVI em alerta."
    return ResultadoRegra(
        id="L-INT-01",
        nome="Consistência cruzada das evidências",
        fonte="Integração",
        status=status,
        valor_observado={
            "contagem": {
                "ok": sum(r.status == "ok" for r in outras),
                "atencao": sum(r.status == "atencao" for r in outras),
                "alerta": sum(r.status == "alerta" for r in outras),
                "inconclusivo": sum(r.status == "inconclusivo" for r in outras),
            },
            "conflito_zarc_ok_ndvi_alerta": conflito,
        },
        limiar=None,
        detalhe=detalhe,
        evidencias=[r.id for r in outras],
    )


def projetar_produtividade(talhao: dict[str, Any], regras: list[ResultadoRegra]) -> dict[str, Any]:
    cultura = talhao["cultura"]
    fatores = FATORES_PRODUTIVIDADE[cultura]
    resumo = _resumo_ndvi(talhao)
    s2_01 = next(r for r in regras if r.id == "L-S2-01")
    if resumo["ndvi_pico"] is None or s2_01.status == "inconclusivo":
        return {
            "status": "inconclusivo",
            "unidade": fatores["unidade"],
            "produtividade_sc_ha": None,
            "producao_total_sc": None,
            "area_ha": _arred(talhao["area_ha"], 4),
            "ndvi_pico": None,
            "formula": "produtividade_sc_ha = base + fator_ndvi * ndvi_pico, com recorte [minimo, maximo]",
            "parametros_hipotese": fatores,
            "aviso": "Hipótese de engenharia da demo. Sem cenas válidas suficientes, a produtividade não é calculada.",
        }
    bruto = fatores["base"] + fatores["fator_ndvi"] * float(resumo["ndvi_pico"])
    recortado = min(max(bruto, fatores["minimo"]), fatores["maximo"])
    produtividade = _arred(recortado, 2)
    total = _arred(produtividade * float(talhao["area_ha"]), 2)
    return {
        "status": "calculado",
        "unidade": fatores["unidade"],
        "produtividade_sc_ha": produtividade,
        "producao_total_sc": total,
        "area_ha": _arred(talhao["area_ha"], 4),
        "ndvi_pico": resumo["ndvi_pico"],
        "valor_bruto_antes_do_recorte": _arred(bruto, 4),
        "formula": "produtividade_sc_ha = base + fator_ndvi * ndvi_pico, com recorte [minimo, maximo]",
        "parametros_hipotese": fatores,
        "aviso": "Hipótese de engenharia da demo, não é coeficiente agronômico oficial nem garantia de safra.",
    }


def projetar_risco(talhao: dict[str, Any], regras: list[ResultadoRegra]) -> dict[str, Any]:
    classe = str(talhao["zarc"]["classe_risco"])
    pontos = int(PESO_ZARC.get(classe, 45))
    composicao = [{"origem": f"ZARC classe {classe}", "pontos": int(PESO_ZARC.get(classe, 45))}]
    for regra in regras:
        if regra.id == "L-INT-01":
            continue
        if regra.status == "alerta":
            pontos += PESO_ALERTA
            composicao.append({"origem": regra.id, "pontos": PESO_ALERTA, "status": regra.status})
        elif regra.status == "atencao":
            pontos += PESO_ATENCAO
            composicao.append({"origem": regra.id, "pontos": PESO_ATENCAO, "status": regra.status})
        elif regra.status == "inconclusivo":
            pontos += PESO_INCONCLUSIVO
            composicao.append({"origem": regra.id, "pontos": PESO_INCONCLUSIVO, "status": regra.status})
    pontos = max(0, min(100, pontos))
    if pontos < 25:
        classe_risco = "baixo"
    elif pontos < 50:
        classe_risco = "moderado"
    else:
        classe_risco = "alto"
    return {
        "pontos": pontos,
        "classe": classe_risco,
        "composicao": composicao,
        "faixas": {"baixo": "[0, 25)", "moderado": "[25, 50)", "alto": "[50, 100]"},
        "aviso": "Escala da demo, hipótese de engenharia. Não é rating de crédito nem prêmio de seguro.",
    }


def montar_tokens(talhao: dict[str, Any], regras: list[ResultadoRegra]) -> list[dict[str, Any]]:
    tokens = []
    for regra in regras:
        nucleo = {
            "tipo": "unidade_de_evidencia",
            "aviso": AVISO_TOKEN,
            "talhao_id": talhao["id"],
            "regra": regra.id,
            "fonte": regra.fonte,
            "status": regra.status,
            "valor_observado": regra.valor_observado,
            "versao_regras": VERSAO_REGRAS,
        }
        token = {
            **nucleo,
            "id": f"EVD-{talhao['id']}-{regra.id}",
            "detalhe": regra.detalhe,
            "hash": hash_canonico(nucleo),
        }
        tokens.append(token)
    return tokens


def montar_grafo(regras: list[ResultadoRegra]) -> dict[str, Any]:
    nos = [
        {"id": "src-car", "rotulo": "CAR / SICAR", "tipo": "fonte", "fonte": "CAR"},
        {"id": "src-mapbiomas", "rotulo": "MapBiomas", "tipo": "fonte", "fonte": "MapBiomas"},
        {"id": "src-sentinel", "rotulo": "Sentinel / NDVI", "tipo": "fonte", "fonte": "Sentinel"},
        {"id": "src-zarc", "rotulo": "ZARC", "tipo": "fonte", "fonte": "ZARC"},
    ]
    arestas = []
    for regra in regras:
        no_id = f"reg-{regra.id}"
        nos.append({
            "id": no_id,
            "rotulo": regra.id,
            "tipo": "regra",
            "fonte": regra.fonte,
            "status": regra.status,
            "nome": regra.nome,
        })
        origem = {
            "CAR": "src-car",
            "MapBiomas": "src-mapbiomas",
            "Sentinel": "src-sentinel",
            "ZARC": "src-zarc",
        }.get(regra.fonte)
        if origem:
            arestas.append({"de": origem, "para": no_id})
        elif regra.fonte == "Integração":
            for outra in regras:
                if outra.id != regra.id:
                    arestas.append({"de": f"reg-{outra.id}", "para": no_id})
    conclusoes = [
        {"id": "conc-prod", "rotulo": "Produtividade", "tipo": "conclusao"},
        {"id": "conc-risco", "rotulo": "Risco", "tipo": "conclusao"},
        {"id": "conc-lastro", "rotulo": "Laudo que acompanha a CPR", "tipo": "conclusao"},
    ]
    nos.extend(conclusoes)
    for regra in regras:
        if regra.id in {"L-S2-01", "L-S2-02", "L-S2-03"}:
            arestas.append({"de": f"reg-{regra.id}", "para": "conc-prod"})
        if regra.id in {"L-ZARC-01", "L-ZARC-02", "L-CAR-01", "L-CAR-02", "L-INT-01", "L-S2-02"}:
            arestas.append({"de": f"reg-{regra.id}", "para": "conc-risco"})
        arestas.append({"de": f"reg-{regra.id}", "para": "conc-lastro"})
    arestas.append({"de": "conc-prod", "para": "conc-lastro"})
    arestas.append({"de": "conc-risco", "para": "conc-lastro"})
    return {"nos": nos, "arestas": arestas}


def completar_regras(talhao: dict[str, Any]) -> list[ResultadoRegra]:
    regras = [
        regra_car_01(talhao),
        regra_car_02(talhao),
        regra_mb_01(talhao),
        regra_mb_02(talhao),
        regra_s2_01(talhao),
        regra_s2_02(talhao),
        regra_s2_03(talhao),
        regra_zarc_01(talhao),
        regra_zarc_02(talhao),
    ]
    regras.append(regra_int_01(regras))
    return regras


def avaliar(talhao: dict[str, Any]) -> dict[str, Any]:
    regras = completar_regras(talhao)
    produtividade = projetar_produtividade(talhao, regras)
    risco = projetar_risco(talhao, regras)
    tokens = montar_tokens(talhao, regras)
    concluidas = sum(1 for r in regras if r.status != "inconclusivo")
    pacote = {
        "aviso_sintetico": AVISO_SINTETICO,
        "aviso_token": AVISO_TOKEN,
        "versao_motor": VERSAO_MOTOR,
        "versao_regras": VERSAO_REGRAS,
        "talhao": {
            "id": talhao["id"],
            "nome": talhao["nome"],
            "municipio_sintetico": talhao["municipio_sintetico"],
            "uf_sintetica": talhao["uf_sintetica"],
            "area_ha": talhao["area_ha"],
            "cultura": talhao["cultura"],
            "ciclo": talhao["ciclo"],
            "solo_textura": talhao.get("solo_textura"),
            "data_plantio": talhao["data_plantio"],
            "safra": talhao["safra"],
        },
        "regras": [r.to_dict() for r in regras],
        "produtividade": produtividade,
        "risco": risco,
        "tokens": tokens,
        "grafo": montar_grafo(regras),
        "completude": {
            "regras_total": len(regras),
            "regras_concluidas": concluidas,
            "fracao": _arred(concluidas / len(regras), 4) if regras else 0,
        },
    }
    pacote["hash_pacote"] = hash_canonico({
        "versao_motor": pacote["versao_motor"],
        "versao_regras": pacote["versao_regras"],
        "talhao": pacote["talhao"],
        "regras": pacote["regras"],
        "produtividade": pacote["produtividade"],
        "risco": pacote["risco"],
        "tokens": [{"id": t["id"], "hash": t["hash"], "status": t["status"]} for t in tokens],
    })
    return pacote


def assinar_art(
    pacote: dict[str, Any],
    *,
    nome: str,
    crea: str,
    parecer: str,
    data_assinatura: str,
) -> dict[str, Any]:
    if not parecer.strip():
        raise ValueError("O parecer do agrônomo não pode ser vazio.")
    if pacote["completude"]["regras_concluidas"] == 0:
        raise ValueError("Não há regras concluídas para assinar.")
    art = {
        "aviso": "ART SIMULADA. Não há responsabilidade técnica real. Nome, CREA e número são fictícios.",
        "simulada": True,
        "numero_sintetico": f"ART-{pacote['talhao']['id']}-2026",
        "profissional_sintetico": nome,
        "crea_sintetico": crea,
        "parecer": parecer.strip(),
        "data_assinatura": data_assinatura,
        "hash_pacote": pacote["hash_pacote"],
    }
    lastro_nucleo = {
        "tipo": "laudo_que_acompanha_cpr",
        "nao_e_criptoativo": True,
        "nao_e_lastro_juridico": True,
        "aviso": AVISO_TOKEN + " O laudo acompanha a CPR registrada e não é lastro jurídico do título.",
        "talhao_id": pacote["talhao"]["id"],
        "hash_pacote": pacote["hash_pacote"],
        "tokens": [{"id": t["id"], "hash": t["hash"], "regra": t["regra"], "status": t["status"]} for t in pacote["tokens"]],
        "produtividade_sc_ha": pacote["produtividade"].get("produtividade_sc_ha"),
        "risco_pontos": pacote["risco"]["pontos"],
        "art": art,
    }
    return {
        **lastro_nucleo,
        "hash_lastro": hash_canonico(lastro_nucleo),
        "mensagem": (
            "Os tokens de evidência foram vinculados à ART simulada e passaram a "
            "compor um laudo padronizado e auditável, pensado para acompanhar a CPR "
            "registrada (B3/CERC) e servir a credor, securitizadora e seguradora. "
            "Este laudo não é lastro jurídico da CPR e não constitui garantia."
        ),
    }
