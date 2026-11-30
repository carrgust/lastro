# Lastro

Demo do Hack Brasil 2026, trilha Pagamentos e finanças: um laudo de safra padronizado, auditável por talhão, com motor de evidências determinístico e responsabilidade profissional via ART (nesta demo, simulada). O laudo é pensado para acompanhar a CPR registrada (B3/CERC) e servir a credor, securitizadora e seguradora.

**Este laudo não é lastro jurídico da CPR.** Ninguém deve ler esta demo como se o documento já fosse aceito, por si, como garantia ou lastro do título.

## O problema que a demo ataca

O monitoramento por satélite já é obrigatório no crédito rural acima de 300 hectares desde março de 2026, nos termos da Resolução CMN nº 5.267, de 28 de novembro de 2025 (vigência em 1º de março de 2026), que atualizou a Seção 7 do Capítulo 2 do Manual de Crédito Rural. A norma recai sobre operações de custeio ou investimento contratadas a partir dessa data, quando a área total do empreendimento é superior a 300 ha.

O que ainda falta, neste recorte, é um laudo padronizado e auditável por talhão, no qual cada afirmação aponta para uma regra, uma fonte e um resultado, e no qual um agrônomo com registro no CREA assume responsabilidade técnica por meio da ART. Já existem no mercado laudos agronômicos com assinatura e CREA (por exemplo, soluções como a da TerraMagna). O Lastro não inventa a figura do laudo assinado. O que ele propõe é um motor determinístico próprio, visível, que cruza MapBiomas, Sentinel (NDVI), CAR e ZARC, deixa a IA de linguagem só redigir a partir das evidências, e empacota o resultado para acompanhar a CPR registrada.

Token, neste projeto, é uma unidade estruturada de evidência (regra, fonte, data e resultado). Não é criptoativo e não serve para captar recursos.

## O que você vê na demo

1. Dois talhões **sintéticos de exemplo** (soja com regras ok e milho com alertas). Nada ali é um imóvel, um produtor ou um profissional reais.
2. O **grafo de evidências** ligando CAR, MapBiomas, Sentinel/NDVI e ZARC às regras e às conclusões.
3. A **projeção de produtividade e o risco**, calculados em Python puro, com fórmula visível. São hipóteses de engenharia da demo, não coeficiente oficial nem rating de crédito.
4. O **rascunho do laudo**, gravado em arquivo. A demo pública não chama API de linguagem. Todos os números vêm do motor.
5. O fluxo do **agrônomo com CREA**, que revisa e assina uma ART **simulada**.

## Como rodar localmente

Não há login. O serviço escuta só em `127.0.0.1:8788`.

```bash
cd ~/github/lastro
./run.sh
```

Depois abra [http://127.0.0.1:8788/](http://127.0.0.1:8788/). A versão estática, usada no GitHub Pages, fica em `docs/` e não depende do servidor Python.

```bash
.venv/bin/pytest -q
.venv/bin/python scripts/exportar_docs.py
```

## Links desta edição

- Repositório: https://github.com/carrgust/lastro
- Demo pública (GitHub Pages, sem login): https://carrgust.github.io/lastro/
- Vídeo (cerca de 2 minutos e 12 segundos): https://carrgust.github.io/lastro/video/lastro-demo.mp4

## Licença

MIT. Ver [LICENSE](LICENSE).
