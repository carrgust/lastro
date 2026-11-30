> **Dados sintéticos de exemplo.** Não há imóvel, produtor ou profissional reais. Este rascunho foi redigido por um modelo de linguagem somente a partir do pacote do motor determinístico. Todos os números da análise do talhão vêm do motor. A IA não decide.

# Rascunho de laudo de monitoramento por talhão

## Finalidade

Segundo o enquadramento regulatório informado para este rascunho, o monitoramento por satélite é obrigatório no crédito rural acima de 300 ha desde março de 2026, conforme a Resolução CMN 5.267. Falta um laudo padronizado e auditável por talhão, com responsabilidade profissional formalizada por Anotação de Responsabilidade Técnica (ART).

O laudo foi concebido para acompanhar a CPR registrada (B3/CERC) e servir de apoio à análise do credor, da securitizadora e da seguradora. **O laudo não é lastro jurídico da CPR e não constitui garantia.**

## Identificação do talhão

`TALHAO-DEMO-002` · Talhão Ribeirão (exemplo sintético com alertas) · Santa Luz do Vale, MT (município sintético). Área de **8,0 ha**, cultivada com milho safrinha em solo de textura arenosa. Plantio declarado em **2026-03-20**, safra **2025/2026**.

## Resultados do motor

- `L-CAR-01` · `atencao` · CAR. Uma fração de 0,015 do talhão fica fora do perímetro sintético do imóvel. O campo `contido_no_imovel` consta como `true`.
- `L-CAR-02` · `atencao` · CAR. O cadastro sintético registra 0,6 ha de sobreposição com Área de Preservação Permanente (APP) e 0,0 ha com Reserva Legal. O motor registra a sobreposição sem emitir juízo jurídico.
- `L-MB-01` · `alerta` · MapBiomas. Em 2024, a classe predominante foi `pastagem`. A classe esperada para a cultura declarada era `agricultura_anual`.
- `L-MB-02` · `atencao` · MapBiomas. O histórico sintético registra mudança de `vegetacao_nativa` para `pastagem` em 2023. A regra não detectou conversão de vegetação nativa para agricultura.
- `L-S2-01` · `ok` · Sentinel. A série de NDVI tem 4 cenas válidas de 5, atingindo o mínimo exigido de 4. Entre 2026-03-22 e 2026-05-09, a média foi 0,235 e o pico foi 0,27.
- `L-S2-02` · `alerta` · Sentinel. O pico de NDVI de 0,27 ficou abaixo do limiar de estabelecimento de 0,4 adotado na demo.
- `L-S2-03` · `atencao` · Sentinel. A qualidade de observação ficou no limite, com 4 cenas válidas, exatamente o mínimo exigido.
- `L-ZARC-01` · `alerta` · ZARC. O plantio declarado em 2026-03-20 está fora da janela sintética de 2026-01-15 a 2026-02-28.
- `L-ZARC-02` · `alerta` · ZARC. Classe sintética de risco climático 40, a mais alta da demo.
- `L-INT-01` · `alerta` · Integração. A checagem cruzada identificou alertas nas regras individuais. A contagem registra 1 `ok`, 4 `atencao`, 4 `alerta` e 0 `inconclusivo`.

O pacote registra **10 de 10 regras concluídas**.

## Produtividade e risco

**Produtividade (`calculado`).** O motor aplica `base + fator_ndvi × NDVI de pico`, com recorte entre o mínimo e o máximo. Com base 12,0, fator 80,0 e pico 0,27, o valor bruto foi **33,6 sc/ha**. O recorte de 8,0 a 140,0 sc/ha manteve o resultado. A produção total estimada foi **268,8 sc**.

**Risco.** A pontuação registrada corresponde à soma das contribuições até o teto de 100 pontos. A classe 40 do ZARC contribui com 45 pontos. As regras `L-CAR-01`, `L-CAR-02`, `L-MB-02` e `L-S2-03` contribuem com 8 pontos cada. As regras `L-MB-01`, `L-S2-02`, `L-ZARC-01` e `L-ZARC-02` contribuem com 20 pontos cada. O motor registrou **100 pontos**, classe **alto**, faixa `[50, 100]`.

A produtividade e a pontuação de risco são hipóteses de engenharia da demo, sem valor de coeficiente agronômico oficial, garantia de safra, rating de crédito ou prêmio de seguro.

## Rastreabilidade e responsabilidade

Token significa unidade de evidência, não criptoativo.

`hash_pacote` `50d7f7f3e5c2ebe95ea718e7ce4fbff50b98f5c2ac9e150009c14aff13aabb75`

Na operação real, a emissão da ART cabe a um engenheiro agrônomo com registro no CREA. Nesta demo, qualquer assinatura é simulada.
