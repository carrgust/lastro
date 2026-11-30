> **Dados sintéticos de exemplo.** Não há imóvel, produtor ou profissional reais. Este rascunho foi redigido por um modelo de linguagem somente a partir do pacote do motor determinístico. Todos os números da análise do talhão vêm do motor. A IA não decide.

# Rascunho de laudo de monitoramento por talhão

## Finalidade

Segundo o enquadramento regulatório informado para este rascunho, o monitoramento por satélite é obrigatório no crédito rural acima de 300 ha desde março de 2026, conforme a Resolução CMN 5.267. Falta um laudo padronizado e auditável por talhão, com responsabilidade profissional formalizada por Anotação de Responsabilidade Técnica (ART).

O laudo foi concebido para acompanhar a CPR registrada (B3/CERC) e servir de apoio à análise do credor, da securitizadora e da seguradora. **O laudo não é lastro jurídico da CPR e não constitui garantia.**

## Identificação do talhão

`TALHAO-DEMO-001` · Talhão Norte (exemplo sintético) · Rio Verde do Cerrado, GO (município sintético). Área de **12,4 ha**, cultivada com soja de ciclo médio em solo de textura média. Plantio declarado em **2025-11-08**, safra **2025/2026**.

## Resultados do motor

- `L-CAR-01` · `ok` · CAR. O polígono está contido no perímetro sintético do imóvel. A fração fora do perímetro é 0,0.
- `L-CAR-02` · `ok` · CAR. O cadastro sintético registra 0,0 ha de sobreposição com Área de Preservação Permanente (APP) e 0,0 ha com Reserva Legal.
- `L-MB-01` · `ok` · MapBiomas. A classe predominante em 2024, `agricultura_anual`, é compatível com a cultura declarada.
- `L-MB-02` · `ok` · MapBiomas. O histórico sintético mantém a classe `agricultura_anual`, sem mudança registrada.
- `L-S2-01` · `ok` · Sentinel. A série de NDVI tem 7 cenas válidas de 8, com mínimo exigido de 4. Entre 2025-10-15 e 2026-01-29, a média foi 0,5514 e o pico foi 0,74.
- `L-S2-02` · `ok` · Sentinel. O motor classificou a curva como compatível com o estabelecimento da cultura. O pico de 0,74 superou o limiar de 0,6 adotado na demo.
- `L-S2-03` · `ok` · Sentinel. O motor considerou suficiente a qualidade da observação, com 7 cenas válidas.
- `L-ZARC-01` · `ok` · ZARC. O plantio declarado em 2025-11-08 está dentro da janela sintética de 2025-10-01 a 2025-12-15.
- `L-ZARC-02` · `ok` · ZARC. Classe sintética de risco climático 20, a menor da demo.
- `L-INT-01` · `ok` · Integração. As regras individuais não apontaram alerta nem lacuna.

O pacote registra **10 de 10 regras concluídas**.

## Produtividade e risco

**Produtividade (`calculado`).** O motor aplica `base + fator_ndvi × NDVI de pico`, com recorte entre o mínimo e o máximo. Com base 18,0, fator 48,0 e pico 0,74, o valor bruto foi **53,52 sc/ha**. O recorte de 15,0 a 75,0 sc/ha manteve o resultado. A produção total estimada foi **663,65 sc**.

**Risco.** A pontuação registrada corresponde à soma das contribuições até o teto de 100 pontos. A única contribuição é a classe 20 do ZARC, com **10 pontos**. O motor classificou o risco como **baixo**, faixa `[0, 25)`.

A produtividade e a pontuação de risco são hipóteses de engenharia da demo, sem valor de coeficiente agronômico oficial, garantia de safra, rating de crédito ou prêmio de seguro.

## Rastreabilidade e responsabilidade

Token significa unidade de evidência, não criptoativo.

`hash_pacote` `0061f7955ef070c2f2057d06754bbe04fbc3e404c50a5c5fac647358bf21a1ff`

Na operação real, a emissão da ART cabe a um engenheiro agrônomo com registro no CREA. Nesta demo, qualquer assinatura é simulada.
