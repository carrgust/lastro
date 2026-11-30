(function () {
  const $ = (id) => document.getElementById(id);
  const seletor = $("seletor-talhao");
  let pacoteGlobal = null;
  let atual = null;

  function brNum(valor, casas) {
    if (valor === null || valor === undefined || Number.isNaN(valor)) return "—";
    return Number(valor).toLocaleString("pt-BR", {
      minimumFractionDigits: casas,
      maximumFractionDigits: casas,
    });
  }

  function rotuloStatus(status) {
    return { ok: "ok", atencao: "atenção", alerta: "alerta", inconclusivo: "inconclusivo" }[status] || status;
  }

  async function carregarFonte() {
    try {
      const r = await fetch("/api/exportar", { headers: { Accept: "application/json" } });
      if (r.ok) return r.json();
    } catch (e) { /* versão estática */ }
    const r2 = await fetch("data/resultado.json", { headers: { Accept: "application/json" } });
    if (!r2.ok) throw new Error("Não foi possível carregar os dados da demo.");
    return r2.json();
  }

  function resultadoDaChave(chave) {
    return pacoteGlobal.resultados.find((item) => {
      const t = item.avaliacao.talhao;
      return item.avaliacao && (t.id === chave || item.laudo.chave === chave || (item.talhoes_disponiveis || []).some(() => false));
    }) || pacoteGlobal.resultados.find((item) => {
      const disp = item.talhoes_disponiveis || pacoteGlobal.resultados.map((x) => ({ chave: x.laudo.chave }));
      return item.laudo.chave === chave || (item.avaliacao.talhao && chave === item.laudo.chave);
    }) || pacoteGlobal.resultados.find((item) => item.laudo.chave === chave || chaveFrom(item) === chave);
  }

  function chaveFrom(item) {
    const t = item.avaliacao.talhao;
    const lista = item.talhoes_disponiveis || [];
    const achado = lista.find((d) => d.id === t.id);
    return (achado && achado.chave) || item.laudo.chave;
  }

  function preencherSeletor() {
    const visto = new Set();
    seletor.innerHTML = "";
    for (const item of pacoteGlobal.resultados) {
      const chave = chaveFrom(item);
      if (visto.has(chave)) continue;
      visto.add(chave);
      const opt = document.createElement("option");
      opt.value = chave;
      opt.textContent = item.avaliacao.talhao.nome + " · " + item.avaliacao.talhao.cultura;
      seletor.appendChild(opt);
    }
    const padrao = pacoteGlobal.padrao || chaveFrom(pacoteGlobal.resultados[0]);
    seletor.value = padrao;
  }

  function desenharGrafo(grafo) {
    const el = $("grafo");
    const fontes = grafo.nos.filter((n) => n.tipo === "fonte");
    const regras = grafo.nos.filter((n) => n.tipo === "regra");
    const conclusoes = grafo.nos.filter((n) => n.tipo === "conclusao");
    const W = 1100, H = Math.max(520, 48 * regras.length + 40);
    const pos = {};
    fontes.forEach((n, i) => { pos[n.id] = { x: 120, y: 70 + i * ((H - 80) / Math.max(fontes.length, 1)) }; });
    regras.forEach((n, i) => { pos[n.id] = { x: 520, y: 28 + i * ((H - 36) / Math.max(regras.length, 1)) }; });
    conclusoes.forEach((n, i) => { pos[n.id] = { x: 940, y: 90 + i * ((H - 100) / Math.max(conclusoes.length, 1)) }; });
    const corStatus = { ok: "#1f6b45", atencao: "#b35c12", alerta: "#8f1d1d", inconclusivo: "#5c5a56" };
    const statusDe = Object.fromEntries(regras.map((n) => [n.id, n.status]));
    const linhas = grafo.arestas.map((a) => {
      const p = pos[a.de], q = pos[a.para];
      if (!p || !q) return "";
      const mx = (p.x + q.x) / 2;
      const cor = corStatus[statusDe[a.para] || statusDe[a.de]] || "#6b6254";
      return `<path class="aresta" d="M ${p.x} ${p.y} C ${mx} ${p.y}, ${mx} ${q.y}, ${q.x} ${q.y}" stroke="${cor}"></path>`;
    }).join("");
    function caixa(n, classe, w, h) {
      const p = pos[n.id];
      const fill = classe === "no-regra" ? "#f7f1e4" : null;
      const extra = classe === "no-regra" && n.status ? ` style="fill:${tint(n.status)}"` : "";
      const rotulo = n.rotulo.replace(/</g, "");
      return `<g>
        <rect class="${classe}" x="${p.x - w/2}" y="${p.y - h/2}" width="${w}" height="${h}" rx="4"${extra}></rect>
        <text class="rotulo-${n.tipo}" x="${p.x}" y="${p.y + 4}" text-anchor="middle">${rotulo}</text>
      </g>`;
    }
    function tint(status) {
      return { ok: "#dceee3", atencao: "#f6e4cc", alerta: "#f3d6d6", inconclusivo: "#e7e5e1" }[status] || "#f7f1e4";
    }
    const nosSvg = [
      ...fontes.map((n) => caixa(n, "no-fonte", 170, 42)),
      ...regras.map((n) => caixa(n, "no-regra", 150, 32)),
      ...conclusoes.map((n) => caixa(n, "no-conclusao", 200, 48)),
    ].join("");
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="presentation">${linhas}${nosSvg}</svg>`;
  }

  function mdSimples(texto) {
    const esc = texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    return esc
      .split(/\n{2,}/)
      .map((bloco) => {
        const linhas = bloco.split("\n");
        if (linhas[0].startsWith("### ")) return `<h3>${linhas[0].slice(4)}</h3><p>${linhas.slice(1).join("<br>")}</p>`;
        if (linhas[0].startsWith("## ")) return `<h2>${linhas[0].slice(3)}</h2><p>${linhas.slice(1).join("<br>")}</p>`;
        if (linhas[0].startsWith("# ")) return `<h1>${linhas[0].slice(2)}</h1><p>${linhas.slice(1).join("<br>")}</p>`;
        return `<p>${linhas.join("<br>")}</p>`;
      })
      .join("");
  }

  function render(item) {
    atual = item;
    const t = item.avaliacao.talhao;
    const prod = item.avaliacao.produtividade;
    const risco = item.avaliacao.risco;
    $("resumo-talhao").textContent =
      `${t.id} · ${t.municipio_sintetico}/${t.uf_sintetica} · ${brNum(t.area_ha, 1)} ha · ${t.cultura} ${t.ciclo} · plantio ${t.data_plantio} · safra ${t.safra} · exemplo sintético`;
    if (prod.produtividade_sc_ha == null) {
      $("cifra-prod").textContent = "Inconclusivo";
      $("apoio-prod").textContent = "Sem cenas válidas suficientes para projetar a produtividade.";
    } else {
      $("cifra-prod").textContent = brNum(prod.produtividade_sc_ha, 2) + " " + prod.unidade;
      $("apoio-prod").textContent = `Produção total projetada: ${brNum(prod.producao_total_sc, 2)} sc em ${brNum(prod.area_ha, 1)} ha. NDVI pico ${brNum(prod.ndvi_pico, 2)}.`;
    }
    $("cifra-risco").textContent = risco.pontos + " · " + risco.classe;
    $("apoio-risco").textContent = "Escala da demo (0 a 100). Não é rating de crédito nem prêmio de seguro.";
    $("card-risco").className = "cartao numero risco-" + risco.classe;
    const f = prod.parametros_hipotese || {};
    $("texto-formula").textContent =
      `${prod.formula}. Para ${t.cultura}: base ${f.base}, fator ${f.fator_ndvi}, recorte ${f.minimo} a ${f.maximo}.`;
    desenharGrafo(item.avaliacao.grafo);
    const corpo = document.querySelector("#tabela-regras tbody");
    corpo.innerHTML = "";
    const tokens = Object.fromEntries(item.avaliacao.tokens.map((tk) => [tk.regra, tk]));
    for (const regra of item.avaliacao.regras) {
      const tk = tokens[regra.id] || {};
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><strong>${regra.id}</strong><br>${regra.nome}</td>
        <td>${regra.fonte}</td>
        <td><span class="status status-${regra.status}">${rotuloStatus(regra.status)}</span></td>
        <td>${regra.detalhe}</td>
        <td class="token-hash">${(tk.id || "")}<br>${(tk.hash || "").slice(0, 16)}…</td>`;
      corpo.appendChild(tr);
    }
    $("aviso-laudo").textContent = item.laudo.aviso || "";
    $("laudo-texto").innerHTML = item.laudo.texto ? mdSimples(item.laudo.texto) : "<p>Rascunho ainda não gravado para este talhão.</p>";
    $("lastro-caixa").hidden = true;
  }

  function mostrarLastro(lastro) {
    $("lastro-caixa").hidden = false;
    $("lastro-mensagem").textContent = lastro.mensagem;
    $("lastro-dados").innerHTML = `
      <dt>Tipo</dt><dd>${lastro.tipo}</dd>
      <dt>É criptoativo?</dt><dd>Não</dd>
      <dt>É lastro jurídico da CPR?</dt><dd>Não</dd>
      <dt>ART (simulada)</dt><dd>${lastro.art.numero_sintetico} · ${lastro.art.profissional_sintetico} · ${lastro.art.crea_sintetico}</dd>
      <dt>Hash do pacote de evidências</dt><dd>${lastro.hash_pacote}</dd>
      <dt>Hash do laudo assinado</dt><dd>${lastro.hash_lastro}</dd>
      <dt>Tokens vinculados</dt><dd>${lastro.tokens.map((t) => t.id).join(", ")}</dd>`;
  }

  async function assinar(ev) {
    ev.preventDefault();
    const chave = seletor.value;
    const corpo = {
      talhao: chave,
      nome: $("art-nome").value,
      crea: $("art-crea").value,
      parecer: $("art-parecer").value,
      data_assinatura: "2026-11-30",
    };
    try {
      const r = await fetch("/api/art/assinar", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(corpo),
      });
      if (r.ok) {
        const dados = await r.json();
        mostrarLastro(dados.lastro);
        return;
      }
    } catch (e) { /* estático */ }
    if (atual && atual.lastro_simulado) {
      mostrarLastro(atual.lastro_simulado);
      return;
    }
    alert("Não foi possível assinar neste modo.");
  }

  seletor.addEventListener("change", () => {
    const item = pacoteGlobal.resultados.find((x) => chaveFrom(x) === seletor.value);
    if (item) render(item);
  });
  $("form-art").addEventListener("submit", assinar);

  carregarFonte()
    .then((dados) => {
      pacoteGlobal = dados;
      preencherSeletor();
      const params = new URLSearchParams(location.search);
      const chave = params.get("talhao") || seletor.value;
      if (chave) seletor.value = chave;
      const item = pacoteGlobal.resultados.find((x) => chaveFrom(x) === seletor.value) || pacoteGlobal.resultados[0];
      render(item);
      if (params.get("assinado") === "1" && item.lastro_simulado) mostrarLastro(item.lastro_simulado);
    })
    .catch((err) => {
      $("resumo-talhao").textContent = err.message;
    });
})();
