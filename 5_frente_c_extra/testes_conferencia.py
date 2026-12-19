"""
Testes da Frente C (RF9/RF10/RF11) — rodam SEM UI e SEM dependencia externa.

Como rodar (a partir de `ExecucaoTotal/frente_c/`):

    export PYTHONDONTWRITEBYTECODE=1
    nice -n 19 ../.venv/bin/python -m unittest -v

Ou da raiz do workspace:

    PYTHONDONTWRITEBYTECODE=1 ExecucaoTotal/.venv/bin/python -m unittest \
        discover -s ExecucaoTotal/frente_c -p "testes_*.py" -v

Casos obrigatorios da task-1: sem divergencia -> liberado; peca faltando ->
bloqueado; peca a mais -> bloqueado. Os demais cobrem a imutabilidade do
registro (RF11/cadeia de hash) e o modo degradado pelo rol impresso.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import conferencia as C  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
SAIDA_REAL = RAIZ / "Projeto_CFTV_Lavanderia" / "saidas" / "rol_9001.json"

FUSO = timezone(timedelta(hours=-3))
T_FIXO = datetime(2026, 10, 30, 15, 0, 0, tzinfo=FUSO)


def doc_fixture(codigo: str = "9100", n_pecas: int = 3) -> dict:
    """Documento minimo no formato do contrato v1.0.0, com cadeia ja selada."""
    doc = {
        "versao_contrato": "1.0.0",
        "rol": {"codigo": codigo, "data_entrada": "2026-10-30", "data_entrega_prevista": None},
        "fonte": {"origem": "sintetico_teste", "video_cenital": None, "video_etiqueta": None},
        "operadores": {"triagem": {"operador": "OP-01", "inicio": C.iso(T_FIXO), "fim": C.iso(T_FIXO)},
                       "embalagem": None},
        "contagem": {"pecas_detectadas": n_pecas, "pecas_confirmadas": n_pecas,
                     "contagem_declarada": n_pecas, "divergencia": False, "alertas": []},
        "pecas": [],
        "valoracao_rol": {"exposicao_total_brl": 0.0, "pecas_alto_valor": 0,
                          "limiar_alto_valor_brl": 1000.0},
        "conferencia_embalagem": None,
        "eventos": [
            {"seq": 0, "tipo": "abertura_rol", "t_servidor": C.iso(T_FIXO), "operador": "OP-01",
             "id_peca": None, "sha256_payload": C.sha256_json({}), "sha256_anterior": None},
            {"seq": 1, "tipo": "fechamento_triagem", "t_servidor": C.iso(T_FIXO), "operador": "OP-01",
             "id_peca": None, "sha256_payload": C.sha256_json({}), "sha256_anterior": None},
        ],
        "execucao": {"modulo_versao": "teste 0.1.0", "inferencia_local": True,
                     "dispositivo": "CPU local", "latencia_ms_por_peca":
                         {"mediana": 0.0, "p95": 0.1, "max": 0.1}},
        "integridade": {"gerado_em": C.iso(T_FIXO), "sha256_documento": ""},
    }
    for i in range(1, n_pecas + 1):
        pid = f"{codigo}-P{i:02d}"
        doc["pecas"].append({
            "id_peca": pid, "sequencia": i, "status": "confirmada",
            "tipo": {"classe": "outro", "confianca": 0.0},
            "foto": {"arquivo": "sem_foto.jpg", "sha256": C.sha256_bytes(b""),
                     "quadro": 0, "t_s": float(i), "nitidez": None},
            "etiqueta": {"legivel": False, "foto": None, "simbolos": [], "composicao": [],
                         "marca": None, "texto_ocr": None, "associacao": None},
            "material": {"classe": "desconhecido", "fonte": "padrao", "confianca": 0.0},
            "avarias": [],
            "valoracao": {"valor_estimado_brl": 0.0, "faixa_brl": [0.0, 0.0],
                          "alto_valor": False, "metodo": "teste", "confianca": 0.0},
            "ordem_separacao": {"instrucoes": ["processo_padrao_conservador"],
                                "justificativa": "teste"},
        })
    return C.selar(doc)


class TestConferencia(unittest.TestCase):
    maxDiff = None

    # ------------------------------------------------------------------ RF9
    def test_rf9_recupera_rol_pelo_codigo(self):
        doc = doc_fixture("9100")
        self.assertIs(C.recuperar_rol(doc, "9100"), doc)
        self.assertIs(C.recuperar_rol(doc, 9100), doc)  # aceita int
        with self.assertRaises(KeyError):
            C.recuperar_rol(doc, "9999")
        with self.assertRaises(ValueError):
            C.recuperar_rol(doc, "abc")

    def test_rf9_grade_traz_foto_e_avarias(self):
        doc = doc_fixture("9107")
        doc["pecas"][1]["avarias"] = [
            {"id_avaria": "9107-P02-A1", "tipo": "mancha",
             "gesto": {"t_inicio_s": 1.0, "t_fim_s": 2.0, "confianca": 0.0, "raio_px": None},
             "foto": {"arquivo": "sem_foto.jpg", "sha256": C.sha256_bytes(b""),
                      "quadro": 0, "t_s": 2.0, "nitidez": None},
             "medida": None}
        ]
        grade = C.grade_pecas(doc)
        self.assertEqual(len(grade), 3)
        self.assertEqual(grade[1]["n_avarias"], 1)
        self.assertEqual(grade[1]["avarias"][0]["tipo"], "mancha")
        self.assertEqual(grade[0]["foto_arquivo"], "sem_foto.jpg")
        self.assertEqual(grade[2]["etiqueta_legivel"], False)

    # --------------------------------------------------- RF10/RF11: os 3 casos
    def test_caso1_sem_divergencia_libera(self):
        doc = doc_fixture("9101")
        r = C.conferir_embalagem(doc, ["9101-P01", "9101-P02", "9101-P03"],
                                 operador="OP-02", t_servidor=T_FIXO)
        self.assertFalse(r.divergencia)
        self.assertFalse(r.fechamento_bloqueado)
        self.assertEqual(r.veredito, "liberado")
        self.assertEqual(r.ocorrencias, [])
        self.assertTrue(all(i.situacao == C.SITUACAO_OK for i in r.itens))
        self.assertEqual([e["tipo"] for e in r.eventos_novos],
                         ["abertura_embalagem", "peca_conferida", "peca_conferida",
                          "peca_conferida", "fechamento_embalagem"])
        # contrato + integridade
        bloco = r.documento["conferencia_embalagem"]
        self.assertEqual(set(bloco), {"itens", "divergencia", "fechamento_bloqueado", "ocorrencias"})
        self.assertEqual(len(bloco["itens"]), 3)
        self.assertEqual(C.verificar_cadeia(r.documento), [])
        self.assertEqual(r.documento["operadores"]["embalagem"]["operador"], "OP-02")

    def test_caso2_peca_faltando_bloqueia(self):
        doc = doc_fixture("9102")
        r = C.conferir_embalagem(doc, ["9102-P01", "9102-P03"],
                                 operador="OP-03", t_servidor=T_FIXO)
        self.assertTrue(r.divergencia)
        self.assertTrue(r.fechamento_bloqueado)
        self.assertEqual(r.veredito, "bloqueado")
        self.assertEqual([i.id_peca for i in r.por_situacao(C.SITUACAO_SEM_PAR)], ["9102-P02"])
        self.assertTrue(any("peca_sem_par" in o for o in r.ocorrencias))
        self.assertEqual(r.eventos_novos[-1]["tipo"], "fechamento_bloqueado")
        self.assertEqual(C.verificar_cadeia(r.documento), [])
        # item da peca faltante no bloco do contrato
        item = [i for i in r.documento["conferencia_embalagem"]["itens"]
                if i["id_peca"] == "9102-P02"][0]
        self.assertFalse(item["conferida"])

    def test_caso3_peca_a_mais_bloqueia(self):
        doc = doc_fixture("9103")
        r = C.conferir_embalagem(doc, ["9103-P01", "9103-P02", "9103-P03", "9103-P04"],
                                 operador="OP-02", t_servidor=T_FIXO)
        self.assertTrue(r.fechamento_bloqueado)
        self.assertEqual(r.veredito, "bloqueado")
        self.assertEqual([e["codigo_lido"] for e in r.extras], ["9103-P04"])
        self.assertTrue(any("peca_a_mais" in o for o in r.ocorrencias))
        # regra do kit/validar.py: `divergencia` = peca DA ENTRADA nao conferida.
        # A peca a mais nao e' peca do rol: fica em `ocorrencias` + evento `alerta`
        # e bloqueia por `fechamento_bloqueado` (RF11).
        self.assertFalse(r.divergencia)
        bloco = r.documento["conferencia_embalagem"]
        self.assertTrue(bloco["fechamento_bloqueado"])
        self.assertFalse(bloco["divergencia"])
        self.assertEqual([i["id_peca"] for i in bloco["itens"]],
                         ["9103-P01", "9103-P02", "9103-P03"])
        self.assertEqual(r.eventos_novos[-1]["tipo"], "fechamento_bloqueado")
        self.assertIn("alerta", [e["tipo"] for e in r.eventos_novos])
        self.assertEqual(C.verificar_cadeia(r.documento), [])

    def test_divergencia_bate_com_a_regra_do_kit(self):
        """Mesma regra de coerencia do kit/validar.py (secao 'embalagem')."""
        for nome, conf in {
            "ok": ["9111-P01", "9111-P02", "9111-P03"],
            "falta": ["9111-P01", "9111-P03"],
            "a_mais": ["9111-P01", "9111-P02", "9111-P03", "9111-P77"],
            "troca": [{"id_peca": "9111-P01", "codigo_lido": "9111-P02"},
                      {"id_peca": "9111-P02", "codigo_lido": "9111-P01"}, "9111-P03"],
        }.items():
            doc = doc_fixture("9111")
            r = C.conferir_embalagem(doc, conf, operador="OP-02", t_servidor=T_FIXO)
            bloco = r.documento["conferencia_embalagem"]
            ids = {p["id_peca"] for p in doc["pecas"]}
            faltam = ids - {i["id_peca"] for i in bloco["itens"] if i["conferida"]}
            with self.subTest(caso=nome):
                self.assertEqual(bool(faltam), bloco["divergencia"])
                self.assertFalse(bloco["divergencia"] and not bloco["fechamento_bloqueado"])
                self.assertEqual(C.verificar_cadeia(r.documento), [])

    # -------------------------------------------------------- casos adicionais
    def test_peca_trocada_bloqueia(self):
        doc = doc_fixture("9104")
        r = C.conferir_embalagem(
            doc,
            [{"id_peca": "9104-P01", "codigo_lido": "9104-P02"},
             {"id_peca": "9104-P02", "codigo_lido": "9104-P01"},
             "9104-P03"],
            operador="OP-02", t_servidor=T_FIXO,
        )
        self.assertTrue(r.fechamento_bloqueado)
        self.assertEqual(len(r.trocas), 2)
        self.assertTrue(any("peca_trocada" in o for o in r.ocorrencias))
        self.assertEqual(r.veredito, "bloqueado")

    def test_duplicada_bloqueia(self):
        doc = doc_fixture("9105")
        r = C.conferir_embalagem(doc, ["9105-P01", "9105-P01", "9105-P02", "9105-P03"],
                                 operador="OP-02", t_servidor=T_FIXO)
        self.assertTrue(r.fechamento_bloqueado)
        self.assertEqual([i.id_peca for i in r.por_situacao(C.SITUACAO_DUPLICADA)], ["9105-P01"])

    def test_registro_imutavel_nao_sobrescreve(self):
        doc = doc_fixture("9106")
        antes = copy.deepcopy(doc)
        r = C.conferir_embalagem(doc, ["9106-P01"], operador="OP-02", t_servidor=T_FIXO)
        # entrada intacta (nenhum evento sobrescrito, nenhum campo trocado)
        self.assertEqual(doc, antes)
        self.assertIsNone(doc["conferencia_embalagem"])
        self.assertEqual(len(doc["eventos"]), 2)
        # saida = entrada + eventos novos, encadeados e sem buraco de seq
        self.assertEqual(r.documento["eventos"][:2], antes["eventos"])
        seqs = [e["seq"] for e in r.documento["eventos"]]
        self.assertEqual(seqs, list(range(len(seqs))))
        self.assertEqual(r.documento["eventos"][2]["sha256_anterior"],
                         C.sha256_json(r.documento["eventos"][1]))

    def test_modo_degradado_por_contagem(self):
        doc = doc_fixture("9108")
        r_ok = C.conferir_por_contagem(doc, 3, operador="OP-02", t_servidor=T_FIXO)
        self.assertEqual(r_ok.veredito, "liberado")
        r_falta = C.conferir_por_contagem(doc, 2, operador="OP-02", t_servidor=T_FIXO)
        self.assertEqual(r_falta.veredito, "bloqueado")
        r_mais = C.conferir_por_contagem(doc, 4, operador="OP-02", t_servidor=T_FIXO)
        self.assertEqual(r_mais.veredito, "bloqueado")
        self.assertTrue(any("contagem_a_mais" in o for o in r_mais.ocorrencias))
        self.assertEqual(C.verificar_cadeia(r_mais.documento), [])

    def test_operador_invalido_e_rejeitado(self):
        doc = doc_fixture("9109")
        with self.assertRaises(ValueError):
            C.conferir_embalagem(doc, [], operador="Maria")

    def test_salvar_e_reler(self):
        doc = doc_fixture("9110")
        r = C.conferir_embalagem(doc, ["9110-P01", "9110-P02", "9110-P03"],
                                 operador="OP-02", t_servidor=T_FIXO)
        with tempfile.TemporaryDirectory() as td:
            p = C.salvar_documento(r.documento, Path(td) / "rol_9110_embalagem.json")
            relido = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(relido["conferencia_embalagem"]["divergencia"], False)
        self.assertEqual(C.verificar_cadeia(relido), [])

    # --------------------------------------------------- integracao (somente leitura)
    @unittest.skipUnless(SAIDA_REAL.is_file(), f"saida real ausente: {SAIDA_REAL}")
    def test_saida_real_rol_9001(self):
        doc = C.carregar_documento(SAIDA_REAL)
        doc_antes = copy.deepcopy(doc)
        ids = [p["id_peca"] for p in doc["pecas"]]
        self.assertEqual(C.recuperar_rol(doc, "9001"), doc)

        r_ok = C.conferir_embalagem(doc, ids, operador="OP-02", t_servidor=T_FIXO)
        self.assertEqual(r_ok.veredito, "liberado")
        self.assertEqual(C.verificar_cadeia(r_ok.documento), [])

        r_falta = C.conferir_embalagem(doc, ids[:-1], operador="OP-02", t_servidor=T_FIXO)
        self.assertEqual(r_falta.veredito, "bloqueado")
        self.assertEqual(C.verificar_cadeia(r_falta.documento), [])

        r_mais = C.conferir_embalagem(doc, ids + [f"{doc['rol']['codigo']}-P99"],
                                      operador="OP-02", t_servidor=T_FIXO)
        self.assertEqual(r_mais.veredito, "bloqueado")
        self.assertEqual(C.verificar_cadeia(r_mais.documento), [])

        # o arquivo do projeto nao pode ter sido tocado
        self.assertEqual(doc, doc_antes)
        self.assertEqual(json.loads(SAIDA_REAL.read_text(encoding="utf-8")), doc_antes)


if __name__ == "__main__":
    unittest.main(verbosity=2)
