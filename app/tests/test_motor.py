from copy import deepcopy
import json
from pathlib import Path

import pytest

from motor import (
    FATORES_PRODUTIVIDADE,
    assinar_art,
    avaliar,
    cenas_validas,
    hash_canonico,
    regra_zarc_01,
)


DADOS = Path(__file__).resolve().parents[1] / "data" / "talhoes_sinteticos.json"


def _talhoes():
    pacote = json.loads(DADOS.read_text(encoding="utf-8"))
    return {item["chave"]: item for item in pacote["talhoes"]}


def test_soja_ok_regras_e_numeros():
    resultado = avaliar(_talhoes()["soja-ok"])
    status = {r["id"]: r["status"] for r in resultado["regras"]}
    assert status == {
        "L-CAR-01": "ok",
        "L-CAR-02": "ok",
        "L-MB-01": "ok",
        "L-MB-02": "ok",
        "L-S2-01": "ok",
        "L-S2-02": "ok",
        "L-S2-03": "ok",
        "L-ZARC-01": "ok",
        "L-ZARC-02": "ok",
        "L-INT-01": "ok",
    }
    fatores = FATORES_PRODUTIVIDADE["soja"]
    esperado = round(fatores["base"] + fatores["fator_ndvi"] * 0.74, 2)
    assert resultado["produtividade"]["ndvi_pico"] == 0.74
    assert resultado["produtividade"]["produtividade_sc_ha"] == esperado
    assert esperado == 53.52
    assert resultado["produtividade"]["producao_total_sc"] == 663.65
    assert resultado["risco"]["pontos"] == 10
    assert resultado["risco"]["classe"] == "baixo"
    assert resultado["completude"]["regras_concluidas"] == 10


def test_milho_alerta_regras_e_produtividade_baixa():
    resultado = avaliar(_talhoes()["milho-alerta"])
    status = {r["id"]: r["status"] for r in resultado["regras"]}
    assert status["L-CAR-01"] == "atencao"
    assert status["L-CAR-02"] == "atencao"
    assert status["L-MB-01"] == "alerta"
    assert status["L-MB-02"] == "atencao"
    assert status["L-S2-01"] == "ok"
    assert status["L-S2-02"] == "alerta"
    assert status["L-S2-03"] == "atencao"
    assert status["L-ZARC-01"] == "alerta"
    assert status["L-ZARC-02"] == "alerta"
    assert status["L-INT-01"] == "alerta"
    fatores = FATORES_PRODUTIVIDADE["milho"]
    esperado = round(fatores["base"] + fatores["fator_ndvi"] * 0.27, 2)
    assert resultado["produtividade"]["ndvi_pico"] == 0.27
    assert resultado["produtividade"]["produtividade_sc_ha"] == esperado
    assert esperado == 33.6
    assert resultado["risco"]["pontos"] == 100
    assert resultado["risco"]["classe"] == "alto"
    assert resultado["regras"][-1]["valor_observado"]["conflito_zarc_ok_ndvi_alerta"] is False


def test_motor_e_deterministico():
    talhao = _talhoes()["soja-ok"]
    a = avaliar(talhao)
    b = avaliar(talhao)
    assert a["hash_pacote"] == b["hash_pacote"]
    assert [t["hash"] for t in a["tokens"]] == [t["hash"] for t in b["tokens"]]


def test_nuvem_alta_nao_entra_na_serie():
    talhao = _talhoes()["soja-ok"]
    validas = cenas_validas(talhao["sentinel"])
    assert all(c["nuvem"] <= 0.30 for c in validas)
    assert all(c["ndvi"] is not None for c in validas)
    assert len(validas) == 7


def test_plantio_fora_da_janela_gera_alerta():
    talhao = deepcopy(_talhoes()["soja-ok"])
    talhao["data_plantio"] = "2026-01-20"
    regra = regra_zarc_01(talhao)
    assert regra.status == "alerta"


def test_sem_cenas_validas_produtividade_inconclusiva():
    talhao = deepcopy(_talhoes()["soja-ok"])
    for cena in talhao["sentinel"]["cenas"]:
        cena["valida"] = False
        cena["ndvi"] = None
        cena["nuvem"] = 0.9
    resultado = avaliar(talhao)
    assert resultado["produtividade"]["status"] == "inconclusivo"
    assert resultado["produtividade"]["produtividade_sc_ha"] is None
    status = {r["id"]: r["status"] for r in resultado["regras"]}
    assert status["L-S2-01"] == "inconclusivo"
    assert status["L-S2-03"] == "inconclusivo"


def test_conversao_nativa_gera_alerta_mapbiomas():
    talhao = deepcopy(_talhoes()["soja-ok"])
    talhao["mapbiomas"]["historico"] = [
        {"ano": 2022, "classe": "vegetacao_nativa"},
        {"ano": 2023, "classe": "agricultura_anual"},
        {"ano": 2024, "classe": "agricultura_anual"},
    ]
    resultado = avaliar(talhao)
    status = {r["id"]: r["status"] for r in resultado["regras"]}
    assert status["L-MB-02"] == "alerta"
    assert status["L-INT-01"] == "alerta"


def test_tokens_nao_sao_cripto_e_art_vira_lastro():
    pacote = avaliar(_talhoes()["soja-ok"])
    assert pacote["tokens"]
    for token in pacote["tokens"]:
        assert token["tipo"] == "unidade_de_evidencia"
        assert "não é criptoativo" in token["aviso"].lower() or "Nao é criptoativo" in token["aviso"] or "Não é criptoativo" in token["aviso"]
        assert token["hash"] == hash_canonico({
            "tipo": "unidade_de_evidencia",
            "aviso": token["aviso"],
            "talhao_id": token["talhao_id"],
            "regra": token["regra"],
            "fonte": token["fonte"],
            "status": token["status"],
            "valor_observado": token["valor_observado"],
            "versao_regras": token["versao_regras"],
        })
    lastro = assinar_art(
        pacote,
        nome="Ana Souza (agrônoma sintético)",
        crea="CREA-GO 000000/D (sintético)",
        parecer="Revisei o pacote de evidências sintéticas e concordo com o registro das regras, para fins desta demo.",
        data_assinatura="2026-11-30",
    )
    assert lastro["nao_e_criptoativo"] is True
    assert lastro["art"]["simulada"] is True
    assert lastro["hash_lastro"]
    outro = assinar_art(
        pacote,
        nome="Ana Souza (agrônoma sintético)",
        crea="CREA-GO 000000/D (sintético)",
        parecer="Revisei o pacote de evidências sintéticas e concordo com o registro das regras, para fins desta demo.",
        data_assinatura="2026-11-30",
    )
    assert lastro["hash_lastro"] == outro["hash_lastro"]


def test_grafo_liga_fontes_a_conclusoes():
    grafo = avaliar(_talhoes()["soja-ok"])["grafo"]
    ids = {n["id"] for n in grafo["nos"]}
    assert {"src-car", "src-mapbiomas", "src-sentinel", "src-zarc", "conc-prod", "conc-risco", "conc-lastro"} <= ids
    pares = {(a["de"], a["para"]) for a in grafo["arestas"]}
    assert ("src-zarc", "reg-L-ZARC-01") in pares
    assert ("reg-L-S2-01", "conc-prod") in pares
    assert ("conc-prod", "conc-lastro") in pares


def test_parecer_vazio_nao_assina():
    pacote = avaliar(_talhoes()["soja-ok"])
    with pytest.raises(ValueError):
        assinar_art(pacote, nome="X", crea="Y", parecer="   ", data_assinatura="2026-11-30")
