#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): partitura de orquestra
com naipes e notas coloridas por ação; no GIF a batuta rege e as notas
do plano acendem em ordem."""
from PIL import Image, ImageDraw, ImageFont
import math, os
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
def fonte(tam, negrito=False):
    nomes = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if negrito
             else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in nomes:
        if os.path.exists(n):
            return ImageFont.truetype(n, tam)
    return ImageFont.load_default()
NAIPES = [("Namespace", [("loja", (63, 98, 18))]),
          ("ConfigMap", [("config", (217, 119, 6))]),
          ("Deployment", [("api", (217, 119, 6)), ("worker", (46, 125, 91)), ("legado", (179, 38, 30))]),
          ("Service", [("api", (63, 98, 18))]),
          ("Ingress", [("web", (46, 125, 91))])]
def cena(quadro=11):
    img = Image.new("RGB", (W, H), (36, 27, 18)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([40, 26, 780, 396], radius=8, fill=(247, 240, 220))
    d.text((410, 58), "ARA 770 · GitOps Studio", font=fonte(28, True), fill=(43, 33, 24), anchor="mm")
    d.text((410, 88), "Sinfonia da Reconciliação — revisão a1b2c3d · saúde 38%",
           font=fonte(15), fill=(107, 91, 69), anchor="mm")
    nota_idx = 0
    for i, (naipe, notas) in enumerate(NAIPES):
        y = 128 + i * 52
        d.text((196, y + 14), naipe, font=fonte(15, True), fill=(43, 33, 24), anchor="rm")
        for linha in range(5):
            d.line([214, y + linha * 7, 752, y + linha * 7], fill=(184, 168, 136), width=1)
        for j, (nome, cor) in enumerate(notas):
            x = 280 + j * 150
            acesa = nota_idx <= quadro
            c = cor if acesa else (200, 190, 165)
            d.ellipse([x - 13, y + 6, x + 13, y + 24], fill=c)
            d.line([x + 12, y + 12, x + 12, y - 20], fill=c, width=3)
            d.text((x, y + 40), nome, font=fonte(12), fill=(43, 33, 24), anchor="mm")
            nota_idx += 1
    # batuta do maestro
    ang = math.radians(-28 + (quadro % 4) * 14)
    bx, by = 96, 420
    ex, ey = bx + 110 * math.sin(ang), by - 110 * math.cos(ang)
    d.line([bx, by, ex, ey], fill=(232, 220, 192), width=5)
    d.ellipse([bx - 9, by - 9, bx + 9, by + 9], fill=(107, 66, 38))
    d.text((452, 428), "criar · atualizar (drift) · excluir · afinado — 127.0.0.1:7700",
           font=fonte(14), fill=(201, 184, 150), anchor="mm")
    return img
def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena().save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(q) for q in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=200, loop=0)
    print("print.png e demo.gif gerados")
if __name__ == "__main__":
    main()
