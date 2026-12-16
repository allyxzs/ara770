import copy
import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from gitops_studio.core import ENTRADA_DEMO, grafico_svg, reconciliar, relatorio_demo
from gitops_studio.server import criar_servidor


class TestNucleo(unittest.TestCase):
    def test_demo_contagem_e_drift(self):
        r = relatorio_demo()
        self.assertEqual(r["contagem"], {"criar": 2, "atualizar": 2, "excluir": 1, "orfao": 0, "ok": 3})
        self.assertEqual(r["drift"], 3)
        self.assertFalse(r["sincronizado"])

    def test_plano_ordenado_por_naipes_e_exclusao_por_ultimo(self):
        r = relatorio_demo()
        recursos = [a["recurso"] for a in r["plano"]]
        self.assertLess(recursos.index("ConfigMap/loja/config"),
                        recursos.index("Deployment/loja/api"))
        self.assertEqual(r["plano"][-1]["acao"], "excluir")
        self.assertEqual([a["passo"] for a in r["plano"]], list(range(1, len(r["plano"]) + 1)))

    def test_diffs_campo_a_campo(self):
        r = relatorio_demo()
        api = next(a for a in r["plano"] if a["recurso"] == "Deployment/loja/api")
        campos = {d["campo"]: (d["de"], d["para"]) for d in api["diffs"]}
        self.assertEqual(campos["replicas"], (2, 3))
        self.assertEqual(campos["imagem"], ("api:1.4.2", "api:1.5.0"))

    def test_prune_desligado_vira_orfao(self):
        entrada = copy.deepcopy(ENTRADA_DEMO)
        entrada["prune"] = False
        r = reconciliar(entrada)
        self.assertEqual(r["contagem"]["orfao"], 1)
        self.assertEqual(r["contagem"]["excluir"], 0)

    def test_sincronizado_quando_igual(self):
        entrada = {"desejado": ENTRADA_DEMO["desejado"], "atual": ENTRADA_DEMO["desejado"]}
        r = reconciliar(entrada)
        self.assertTrue(r["sincronizado"])
        self.assertEqual(r["saude_pct"], 100)
        self.assertEqual(r["plano"], [])

    def test_demo_e_grafico_deterministicos(self):
        self.assertEqual(relatorio_demo(), relatorio_demo())
        self.assertEqual(grafico_svg(), grafico_svg())
        self.assertIn("partitura", grafico_svg())


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{caminho}") as r:
            return r.status, r.read().decode()

    def test_health_e_demo(self):
        _, corpo = self._get("/api/health")
        dados = json.loads(corpo)
        self.assertEqual((dados["ok"], dados["agente"], dados["porta"]), (True, "ara770", 7700))
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["drift"], 3)

    def test_post_reconciliar_e_pagina(self):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/reconciliar",
            data=json.dumps({"desejado": [], "atual": []}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req) as r:
            self.assertTrue(json.loads(r.read())["sincronizado"])
        _, html = self._get("/")
        self.assertIn("partitura", html)
        self.assertIn("maestro", html)


if __name__ == "__main__":
    unittest.main()
