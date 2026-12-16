"""UI-objeto: partitura de orquestra — o maestro rege os naipes
(Namespace, ConfigMap, Deployment...) até o cluster afinar com o Git."""
import json

from .core import ENTRADA_DEMO


def pagina_html():
    demo = json.dumps(ENTRADA_DEMO, ensure_ascii=False)
    return """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>ARA 770 — GitOps Studio</title>
<style>
 body{margin:0;background:#241b12;color:#2b2118;font-family:Georgia,serif}
 header{padding:20px 30px 4px;color:#f7f0dc} h1{margin:0;font-size:28px}
 .sub{color:#c9b896;font-style:italic}
 .partitura{margin:16px 30px;background:#f7f0dc;border-radius:6px;padding:24px 28px;
   box-shadow:0 10px 40px #000;position:relative}
 .partitura h2{text-align:center;margin:0 0 2px;font-size:21px}
 .revisao{text-align:center;color:#6b5b45;font-style:italic;margin-bottom:14px}
 .naipe{display:flex;align-items:center;gap:14px;margin:12px 0}
 .naipe .nome{width:150px;text-align:right;font-weight:bold}
 .pauta{flex:1;height:34px;position:relative;
   background:repeating-linear-gradient(180deg,#b8a888 0 1px,transparent 1px 8px)}
 .nota{position:absolute;top:6px;transform:translateX(-50%);text-align:center;transition:left 1s}
 .nota .cabeca{width:24px;height:17px;border-radius:50%;transform:rotate(-18deg);margin:0 auto;position:relative}
 .nota .cabeca::after{content:"";position:absolute;right:1px;bottom:8px;width:2px;height:30px;background:inherit}
 .nota .rotulo{font-family:monospace;font-size:11px;margin-top:16px;white-space:nowrap}
 .criar .cabeca{background:#2e7d5b}.atualizar .cabeca{background:#d97706}
 .excluir .cabeca{background:#b3261e}.orfao .cabeca{background:#7c5cbf}.ok .cabeca{background:#3f6212}
 .maestro{text-align:center;margin:6px 30px}
 .batuta{display:inline-block;width:5px;height:92px;background:#e8dcc0;border-radius:3px;
   transform-origin:bottom center;transition:transform .35s;vertical-align:bottom;margin-right:20px}
 .batuta.regendo{transform:rotate(-34deg)}
 button{background:#6b4226;color:#f7f0dc;border:2px solid #c9a44a;border-radius:8px;
   padding:12px 24px;font-size:17px;cursor:pointer;font-family:inherit}
 button:hover{background:#85552f}
 .legenda{text-align:center;color:#c9b896;font-size:14px;margin-top:8px}
 #resultado{white-space:pre-wrap;background:#171008;color:#e8dcc0;border:1px solid #6b4226;
   border-radius:8px;padding:16px;margin:16px 30px 30px;font-family:monospace;font-size:14px}
</style></head><body>
<header><h1>ARA 770 · GitOps Studio</h1>
<div class="sub">o maestro rege: a infra declarada no Git entra em cena sozinha · 127.0.0.1:7700</div></header>
<div class="partitura"><h2>Sinfonia da Reconciliação</h2>
<div class="revisao" id="revisao">partitura carregando…</div><div id="naipes"></div></div>
<div class="maestro"><span class="batuta" id="batuta"></span>
<button id="btnSync">🎼 Reger a sincronização</button>
<div class="legenda">verde = criar · âmbar = atualizar (drift) · vermelho = excluir · verde-escuro = afinado</div></div>
<div id="resultado">Aperte a batuta: o plano sai na ordem em que os naipes entram.</div>
<script>
const entrada = __DEMO__;
let rel = null;
async function carregar(){
  const r = await fetch("/api/reconciliar",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify(entrada)});
  rel = await r.json();
  document.getElementById("revisao").textContent =
    "revisão " + rel.revisao_git + " · saúde " + rel.saude_pct + "% · drift em " + rel.drift + " recurso(s)";
  const naipes = [...new Set(rel.acoes.map(a=>a.tipo))];
  document.getElementById("naipes").innerHTML = naipes.map(naipe => {
    const notas = rel.acoes.filter(a=>a.tipo===naipe);
    return '<div class="naipe"><div class="nome">'+naipe+'</div><div class="pauta">' +
      notas.map((a,i)=>'<div class="nota '+a.acao+'" style="left:'+(12+i*26)+'%"><div class="cabeca"></div>'+
        '<div class="rotulo">'+a.recurso.split("/").pop()+" · "+a.acao+"</div></div>").join("") +
      "</div></div>";
  }).join("");
}
carregar();
document.getElementById("btnSync").onclick = () => {
  const batuta = document.getElementById("batuta");
  let i = 0;
  const linhas = ["Plano do maestro ("+rel.plano.length+" passos, ~"+rel.estimativa_segundos+" s):"];
  document.getElementById("resultado").textContent = linhas.join("\\n");
  const timer = setInterval(() => {
    batuta.classList.toggle("regendo");
    if (i >= rel.plano.length) {
      clearInterval(timer); batuta.classList.remove("regendo");
      document.getElementById("resultado").textContent += "\\n\\nCluster afinado com o Git. 🎼";
      return;
    }
    const a = rel.plano[i++];
    const diff = a.diffs.length ? " ["+a.diffs.map(d=>d.campo+": "+d.de+" → "+d.para).join(", ")+"]" : "";
    document.getElementById("resultado").textContent +=
      "\\n  "+a.passo+". "+a.acao.toUpperCase()+" "+a.recurso+diff+" — "+a.motivo;
  }, 650);
};
</script></body></html>""".replace("__DEMO__", demo)
