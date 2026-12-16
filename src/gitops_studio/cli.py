import json
import sys

from .core import grafico_svg, reconciliar, relatorio_demo, resumo_texto
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 770 — GitOps Studio (partitura do maestro)
Infra declarada no Git, aplicada sozinha. Nada sai da máquina.

Uso:
  ara770 demo                        reconciliação determinística do exemplo
  ara770 reconciliar <arquivo.json>  plano desejado × atual (exit 2 se houver drift)
  ara770 reconciliar --json <arq>    relatório em JSON
  ara770 grafico [arquivo]           gera o SVG da partitura (ou stdout)
  ara770 serve                       interface web em http://127.0.0.1:{PORTA}
  ara770 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    if comando in ("--version", "-v"):
        print("ara770", VERSAO)
    elif comando == "demo":
        print(resumo_texto(relatorio_demo()), end="")
    elif comando == "grafico":
        if resto:
            with open(resto[0], "w", encoding="utf-8") as f:
                f.write(grafico_svg())
        else:
            print(grafico_svg(), end="")
    elif comando == "serve":
        servir()
    elif comando == "reconciliar":
        json_out = "--json" in resto
        resto = [a for a in resto if a != "--json"]
        texto = open(resto[0], encoding="utf-8").read() if resto and resto[0] != "-" else sys.stdin.read()
        rel = reconciliar(json.loads(texto))
        if json_out:
            print(json.dumps(rel, ensure_ascii=False, indent=2))
        else:
            print(resumo_texto(rel), end="")
        return 0 if rel["sincronizado"] else 2
    else:
        print("comando desconhecido:", comando, file=sys.stderr)
        print(USO)
        return 1
    return 0
