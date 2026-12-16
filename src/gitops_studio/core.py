"""Núcleo do GitOps Studio: estado desejado (Git) × estado atual (cluster),
plano de reconciliação ordenado, drift e estimativa de sincronização."""
import json

# Ordem de aplicação: base primeiro, quem depende depois (como naipes entram).
ORDEM_TIPOS = ["Namespace", "ConfigMap", "Secret", "PersistentVolumeClaim",
               "Deployment", "StatefulSet", "DaemonSet", "Job", "Service", "Ingress"]


def _chave(r):
    return f"{r.get('tipo', '?')}/{r.get('nome', '?')}"


def _diffs(desejado, atual):
    """Diferenças campo a campo entre spec desejada e atual."""
    diffs = []
    campos = sorted(set(desejado) | set(atual))
    for campo in campos:
        if desejado.get(campo) != atual.get(campo):
            diffs.append({"campo": campo, "de": atual.get(campo), "para": desejado.get(campo)})
    return diffs


def reconciliar(entrada):
    desejados = {_chave(r): r for r in entrada.get("desejado", [])}
    atuais = {_chave(r): r for r in entrada.get("atual", [])}
    prune = bool(entrada.get("prune", True))
    acoes = []
    for chave, rec in desejados.items():
        if chave not in atuais:
            acoes.append({"acao": "criar", "recurso": chave, "tipo": rec.get("tipo"),
                          "diffs": [], "motivo": "declarado no Git, ausente no cluster"})
        else:
            diffs = _diffs(rec.get("spec", {}), atuais[chave].get("spec", {}))
            if diffs:
                acoes.append({"acao": "atualizar", "recurso": chave, "tipo": rec.get("tipo"),
                              "diffs": diffs, "motivo": "drift: cluster divergiu do Git"})
            else:
                acoes.append({"acao": "ok", "recurso": chave, "tipo": rec.get("tipo"),
                              "diffs": [], "motivo": "sincronizado"})
    for chave, rec in atuais.items():
        if chave not in desejados:
            acoes.append({"acao": "excluir" if prune else "orfao", "recurso": chave,
                          "tipo": rec.get("tipo"), "diffs": [],
                          "motivo": "existe no cluster, não está no Git" +
                                    ("" if prune else " (prune desligado: manter)")})

    def prioridade(a):
        tipo = a["tipo"] if a["tipo"] in ORDEM_TIPOS else "Service"
        # exclusões por último e em ordem inversa de dependência
        if a["acao"] in ("excluir", "orfao"):
            return (2, -ORDEM_TIPOS.index(tipo), a["recurso"])
        if a["acao"] == "ok":
            return (1, ORDEM_TIPOS.index(tipo), a["recurso"])
        return (0, ORDEM_TIPOS.index(tipo), a["recurso"])

    plano = sorted([a for a in acoes if a["acao"] != "ok"], key=prioridade)
    for i, a in enumerate(plano, 1):
        a["passo"] = i
    contagem = {k: sum(1 for a in acoes if a["acao"] == k)
                for k in ("criar", "atualizar", "excluir", "orfao", "ok")}
    total = len(acoes)
    sincronizados = contagem["ok"]
    return {
        "revisao_git": entrada.get("revisao", "HEAD"),
        "prune": prune,
        "total_recursos": total,
        "contagem": contagem,
        "drift": contagem["atualizar"] + contagem["excluir"] + contagem["orfao"],
        "saude_pct": round(100 * sincronizados / total) if total else 100,
        "sincronizado": len(plano) == 0,
        "plano": plano,
        "acoes": sorted(acoes, key=prioridade),
        "estimativa_segundos": sum({"criar": 8, "atualizar": 5, "excluir": 3, "orfao": 0}[a["acao"]]
                                   for a in plano),
    }


ENTRADA_DEMO = {
    "revisao": "a1b2c3d (main)", "prune": True,
    "desejado": [
        {"tipo": "Namespace", "nome": "loja", "spec": {"rotulo": "producao"}},
        {"tipo": "ConfigMap", "nome": "loja/config", "spec": {"tema": "claro", "limite": 100}},
        {"tipo": "Secret", "nome": "loja/db", "spec": {"versao": 3}},
        {"tipo": "Deployment", "nome": "loja/api", "spec": {"replicas": 3, "imagem": "api:1.5.0"}},
        {"tipo": "Deployment", "nome": "loja/worker", "spec": {"replicas": 2, "imagem": "worker:1.5.0"}},
        {"tipo": "Service", "nome": "loja/api", "spec": {"porta": 80}},
        {"tipo": "Ingress", "nome": "loja/web", "spec": {"host": "loja.exemplo"}},
    ],
    "atual": [
        {"tipo": "Namespace", "nome": "loja", "spec": {"rotulo": "producao"}},
        {"tipo": "ConfigMap", "nome": "loja/config", "spec": {"tema": "escuro", "limite": 100}},
        {"tipo": "Secret", "nome": "loja/db", "spec": {"versao": 3}},
        {"tipo": "Deployment", "nome": "loja/api", "spec": {"replicas": 2, "imagem": "api:1.4.2"}},
        {"tipo": "Service", "nome": "loja/api", "spec": {"porta": 80}},
        {"tipo": "Deployment", "nome": "loja/legado", "spec": {"replicas": 1, "imagem": "legado:0.9"}},
    ],
}


def relatorio_demo():
    return reconciliar(ENTRADA_DEMO)


def resumo_texto(r):
    linhas = [
        "ARA 770 — GitOps Studio (partitura do maestro)",
        f"Revisão do Git: {r['revisao_git']} · prune {'ligado' if r['prune'] else 'desligado'}",
        f"Recursos: {r['total_recursos']} · sincronizados {r['contagem']['ok']} · "
        f"criar {r['contagem']['criar']} · atualizar {r['contagem']['atualizar']} · "
        f"excluir {r['contagem']['excluir']} · órfãos {r['contagem']['orfao']}",
        f"Saúde da sincronização: {r['saude_pct']}% · drift em {r['drift']} recurso(s)",
    ]
    if r["sincronizado"]:
        linhas.append("Cluster afinado com o Git: nada a fazer. 🎼")
    else:
        linhas.append(f"Plano de reconciliação ({len(r['plano'])} passos, "
                      f"~{r['estimativa_segundos']} s):")
        for a in r["plano"]:
            detalhe = ""
            if a["diffs"]:
                detalhe = " [" + ", ".join(f"{d['campo']}: {d['de']} → {d['para']}"
                                           for d in a["diffs"]) + "]"
            linhas.append(f"  {a['passo']}. {a['acao'].upper()} {a['recurso']}{detalhe} — {a['motivo']}")
    return "\n".join(linhas) + "\n"


def grafico_svg():
    """Partitura determinística: uma pauta por naipe, notas = recursos."""
    r = relatorio_demo()
    cores = {"criar": "#2e7d5b", "atualizar": "#d97706", "excluir": "#b3261e",
             "orfao": "#7c5cbf", "ok": "#3f6212"}
    naipes = []
    for a in r["acoes"]:
        if a["tipo"] not in naipes:
            naipes.append(a["tipo"])
    altura = 110 + len(naipes) * 44
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{altura}" viewBox="0 0 720 {altura}">',
         f'<rect width="720" height="{altura}" fill="#f7f0dc"/>',
         '<text x="24" y="36" font-family="serif" font-size="20" fill="#2b2118">ARA 770 — partitura da sincronização (demo)</text>',
         f'<text x="24" y="58" font-family="serif" font-size="13" fill="#6b5b45">revisão {r["revisao_git"]} · saúde {r["saude_pct"]}% · {len(r["plano"])} passos no plano</text>']
    for i, naipe in enumerate(naipes):
        y = 96 + i * 44
        for linha in range(5):
            p.append(f'<line x1="150" y1="{y + linha * 5}" x2="696" y2="{y + linha * 5}" stroke="#b8a888" stroke-width="1"/>')
        p.append(f'<text x="140" y="{y + 16}" text-anchor="end" font-family="serif" font-size="14" fill="#2b2118">{naipe}</text>')
        notas = [a for a in r["acoes"] if a["tipo"] == naipe]
        for j, a in enumerate(notas):
            x = 190 + j * 120
            p.append(f'<ellipse cx="{x}" cy="{y + 10}" rx="11" ry="8" fill="{cores[a["acao"]]}" transform="rotate(-18 {x} {y + 10})"/>')
            p.append(f'<line x1="{x + 10}" y1="{y + 10}" x2="{x + 10}" y2="{y - 16}" stroke="{cores[a["acao"]]}" stroke-width="2"/>')
            nome = a["recurso"].split("/")[-1]
            p.append(f'<text x="{x}" y="{y + 36}" text-anchor="middle" font-family="monospace" font-size="11" fill="#2b2118">{nome} · {a["acao"]}</text>')
    p.append("</svg>")
    return "\n".join(p) + "\n"
