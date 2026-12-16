# ARA 770 — GitOps Studio

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo ARA 770">

**Infra declarada no Git, aplicada sozinha — o maestro rege os naipes até o cluster afinar com a partitura.**

O ARA 770 (Python, só biblioteca padrão) compara o **estado desejado** (o que está declarado no Git) com o **estado atual** (o que existe no cluster) e escreve o plano de reconciliação: o que **criar**, o que **atualizar** (com o diff campo a campo — o drift), o que **excluir** (prune) e o que já está **afinado**. O plano sai na ordem em que os naipes entram — Namespace e ConfigMap antes de Deployment, Service e Ingress por último, exclusões no fim — com estimativa de tempo de sincronização. É um planejador local e determinístico: não acessa cluster nenhum, os estados vêm do JSON que você fornecer.

![print da partitura](assets/print.png)

## Exemplo real (demo)

`./bin/ara770 demo` reconcilia a loja da revisão `a1b2c3d`:

```text
ARA 770 — GitOps Studio (partitura do maestro)
Revisão do Git: a1b2c3d (main) · prune ligado
Recursos: 8 · sincronizados 3 · criar 2 · atualizar 2 · excluir 1 · órfãos 0
Saúde da sincronização: 38% · drift em 3 recurso(s)
Plano de reconciliação (5 passos, ~29 s):
  1. ATUALIZAR ConfigMap/loja/config [tema: escuro → claro] — drift: cluster divergiu do Git
  2. ATUALIZAR Deployment/loja/api [imagem: api:1.4.2 → api:1.5.0, replicas: 2 → 3] — drift: cluster divergiu do Git
  3. CRIAR Deployment/loja/worker — declarado no Git, ausente no cluster
  4. CRIAR Ingress/loja/web — declarado no Git, ausente no cluster
  5. EXCLUIR Deployment/loja/legado — existe no cluster, não está no Git
```

![gráfico da partitura](assets/grafico.svg)

## Como rodar (CLI)

Requer Python 3.10+ (zero dependências).

```bash
./bin/ara770 demo                            # reconciliação determinística do exemplo
./bin/ara770 reconciliar exemplo/gitops.json # plano (exit 2 se houver drift, 0 se afinado)
./bin/ara770 reconciliar --json meu.json     # relatório em JSON
./bin/ara770 grafico assets/grafico.svg      # SVG da partitura
./bin/ara770 serve                           # partitura web em http://127.0.0.1:7700
```

O JSON de entrada traz `revisao`, `prune` e as listas `desejado`/`atual` de recursos (`tipo`, `nome`, `spec`) — veja `exemplo/gitops.json`. Com `prune: false`, recurso fora do Git vira **órfão** (mantido), não exclusão.

## Interface web

`./bin/ara770 serve` abre a **partitura de orquestra** em `http://127.0.0.1:7700`: cada tipo de recurso é um naipe, cada recurso é uma nota colorida pela ação (criar/atualizar/excluir/afinado) e a batuta do maestro rege o plano passo a passo.

## API JSON (só localhost)

| Rota | O que faz |
|---|---|
| `GET /api/health` | `{"ok":true,"agente":"ara770","porta":7700}` |
| `GET /api/demo` | relatório da demo em JSON |
| `POST /api/reconciliar` | corpo = JSON desejado/atual; devolve plano, drift e saúde |

## Testes

```bash
make check   # testes + gráfico byte a byte + demo + exemplo
```

## Privacidade

Servidor só em `127.0.0.1:7700`, sem rede externa, sem CDN, sem telemetria. Nenhum dado sai da máquina.

## Licença

MIT © 2026 allyxzs
