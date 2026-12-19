"""
Construção e selagem do documento JSON do contrato.

Esta é a parte que NÃO pode divergir do kit: as regras de hash são as mesmas
para todas as equipes, e é isso que torna a saída de A, B e C comparável.

Regras (idênticas a kit/validar.py):
  * JSON canônico = json.dumps(obj, sort_keys=True, separators=(",", ":"),
    ensure_ascii=False).encode("utf-8")
  * evento[i].sha256_anterior = SHA-256 do JSON canônico do evento[i-1];
    no evento 0 é null
  * integridade.sha256_documento = SHA-256 do JSON canônico do documento com
    esse próprio campo trocado por ""

Uso típico:
    b = DocumentoBuilder(codigo_rol="1001", operador="OP-01", ...)
    b.abrir_rol(...)
    b.adicionar_peca(...)
    doc = b.fechar()
    salvar(doc, "saida.json")
"""
from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

VERSAO_CONTRATO = "1.0.0"
FUSO_PADRAO = timezone(timedelta(hours=-3))  # America/Sao_Paulo


# --------------------------------------------------------------------------
# Núcleo dos hashes — copiado do contrato para não haver duas verdades
# --------------------------------------------------------------------------
def canonico(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_json(obj: Any) -> str:
    return sha256_bytes(canonico(obj))


def hash_documento(doc: dict) -> str:
    d = copy.deepcopy(doc)
    d["integridade"]["sha256_documento"] = ""
    return sha256_json(d)


def selar(doc: dict) -> dict:
    """Refaz a cadeia de eventos e o hash do documento. Idêntico ao validar.py."""
    anterior = None
    for ev in doc["eventos"]:
        ev["sha256_anterior"] = anterior
        anterior = sha256_json(ev)
    doc["integridade"]["sha256_documento"] = hash_documento(doc)
    return doc


def sha256_arquivo(caminho: str | Path, bloco: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with Path(caminho).open("rb") as f:
        while True:
            dados = f.read(bloco)
            if not dados:
                break
            h.update(dados)
    return h.hexdigest()


def agora(tz: timezone = FUSO_PADRAO) -> datetime:
    return datetime.now(tz)


def iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


# --------------------------------------------------------------------------
# Peças e avarias
# --------------------------------------------------------------------------
def peca_vazia(id_peca: str, sequencia: int, t_entrada: float, t_confirmacao: float | None) -> dict:
    """Uma peça com o mínimo obrigatório e os campos de B 'sem etiqueta'.

    Serve de base: a Frente A preenche t_entrada/t_confirmacao e as avarias;
    a Frente B preenche etiqueta, material, valoracao e ordem_separacao.
    """
    confirmada = t_confirmacao is not None
    return {
        "id_peca": id_peca,
        "sequencia": sequencia,
        "t_entrada_analise_s": float(t_entrada),
        "t_confirmacao_s": None if t_confirmacao is None else float(t_confirmacao),
        "status": "confirmada" if confirmada else "alerta",
        "tipo": {"classe": "outro", "confianca": 0.0},
        "foto": None,
        "etiqueta": {
            "legivel": False,
            "foto": None,
            "simbolos": [],
            "composicao": [],
            "marca": None,
            "texto_ocr": None,
            "associacao": None,
        },
        "material": {"classe": "desconhecido", "fonte": "padrao", "confianca": 0.0},
        "avarias": [],
        "valoracao": {
            "valor_estimado_brl": 0.0,
            "faixa_brl": [0.0, 0.0],
            "alto_valor": False,
            "metodo": "nao estimado (peca sem etiqueta legivel)",
            "confianca": 0.0,
        },
        "ordem_separacao": {
            # Etiqueta ilegível => processo padrao conservador. O validador cobra.
            "instrucoes": ["processo_padrao_conservador", "agua_fria", "nao_alvejar", "nao_secar_em_maquina"],
            "justificativa": "sem etiqueta legivel: processo padrao conservador (RF7)",
        },
    }


def avaria(id_avaria: str, tipo: str, t_inicio: float, t_fim: float, confianca: float = 0.0,
           centro_px: tuple[float, float] | None = None, raio_px: float | None = None) -> dict:
    gesto: dict = {
        "t_inicio_s": float(t_inicio),
        "t_fim_s": float(t_fim),
        "confianca": float(confianca),
    }
    # centro_px e opcional no schema, mas se vier tem de ser um par de numeros:
    # melhor OMITIR do que mandar null.
    if centro_px is not None:
        gesto["centro_px"] = [float(centro_px[0]), float(centro_px[1])]
    gesto["raio_px"] = None if raio_px is None else float(raio_px)
    return {
        "id_avaria": id_avaria,
        "tipo": tipo,
        "gesto": gesto,
        "foto": None,
        "medida": None,
    }


def medida(comprimento_mm: float, largura_mm: float, erro_reprojecao_mm: float,
           n_marcadores: int, area_mm2: float | None = None,
           metodo: str = "gabarito_aruco_homografia", confiavel: bool | None = None) -> dict:
    """Medida de uma avaria. O validador exige largura <= comprimento."""
    if largura_mm > comprimento_mm:
        comprimento_mm, largura_mm = largura_mm, comprimento_mm
    return {
        "metodo": metodo,
        "comprimento_mm": round(float(comprimento_mm), 2),
        "largura_mm": round(float(largura_mm), 2),
        "area_mm2": None if area_mm2 is None else round(float(area_mm2), 2),
        "erro_reprojecao_mm": round(float(erro_reprojecao_mm), 3),
        "n_marcadores": int(n_marcadores),
        "confiavel": bool(erro_reprojecao_mm <= 1.0) if confiavel is None else bool(confiavel),
    }


SHA256_VAZIO = sha256_bytes(b"")  # e3b0c442... usado so como marcador de "sem foto"


def imagem(caminho: str, sha: str, quadro: int, t_s: float, nitidez: float | None = None) -> dict:
    return {"arquivo": caminho, "sha256": sha, "quadro": int(quadro), "t_s": float(t_s), "nitidez": nitidez}


def imagem_de_arquivo(caminho: str | Path, quadro: int, t_s: float, nitidez: float | None = None,
                      arquivo_no_json: str | None = None) -> dict:
    """Monta um objeto `imagem` com o SHA-256 real do arquivo em disco.

    Toda imagem guardada vai com hash, quadro e instante (requisito de integridade).
    """
    p = Path(caminho)
    return imagem(
        arquivo_no_json or p.name,
        sha256_arquivo(p),
        quadro,
        t_s,
        nitidez,
    )


def imagem_placeholder(t_s: float, quadro: int = 0, arquivo: str = "sem_foto.jpg") -> dict:
    """Marcador para quando o modulo ainda nao extraiu o quadro.

    Mantem o documento valido no schema, mas NAO e prova visual: o modulo deve
    substituir por um quadro real (a prova visual e diferencial no criterio 7).
    """
    return imagem(arquivo, SHA256_VAZIO, quadro, max(0.0, float(t_s)), None)


# --------------------------------------------------------------------------
# Construtor do documento
# --------------------------------------------------------------------------
class DocumentoBuilder:
    """Monta o documento do contrato na ordem certa e mantém a cadeia de eventos."""

    def __init__(self, codigo_rol: str, operador: str = "OP-01",
                 data_entrada: str | None = None, data_entrega_prevista: str | None = None,
                 origem: str = "conjunto_proprio", dispositivo: str = "CPU local",
                 modulo_versao: str = "equipe-2026.2 0.1.0",
                 inicio_servidor: datetime | None = None):
        if not codigo_rol.isdigit():
            raise ValueError(f"o codigo do rol deve ser numerico, veio: {codigo_rol!r}")
        self.codigo = codigo_rol
        self.operador = operador
        self.origem = origem
        self.dispositivo = dispositivo
        self.modulo_versao = modulo_versao
        self.inicio = inicio_servidor or agora()
        hoje = self.inicio.date().isoformat()
        self.doc: dict = {
            "versao_contrato": VERSAO_CONTRATO,
            "rol": {
                "codigo": codigo_rol,
                "data_entrada": data_entrada or hoje,
                "data_entrega_prevista": data_entrega_prevista,
            },
            "fonte": {"origem": origem, "video_cenital": None, "video_etiqueta": None},
            "operadores": {
                "triagem": {"operador": self.operador, "inicio": iso(self.inicio), "fim": None},
                "embalagem": None,
            },
            "contagem": {
                "pecas_detectadas": 0,
                "pecas_confirmadas": 0,
                "contagem_declarada": None,
                "divergencia": False,
                "alertas": [],
            },
            "pecas": [],
            "valoracao_rol": {"exposicao_total_brl": 0.0, "pecas_alto_valor": 0, "limiar_alto_valor_brl": 1000.0},
            "conferencia_embalagem": None,
            "eventos": [],
            "execucao": {
                "modulo_versao": modulo_versao,
                "inferencia_local": True,
                "dispositivo": dispositivo,
                "latencia_ms_por_peca": {"mediana": None, "p95": None, "max": None},
            },
            "integridade": {"gerado_em": iso(self.inicio), "sha256_documento": ""},
        }

    # ---- eventos -------------------------------------------------------
    def evento(self, tipo: str, id_peca: str | None = None, payload: dict | None = None,
               t_servidor: datetime | None = None) -> dict:
        ev = {
            "seq": len(self.doc["eventos"]),
            "tipo": tipo,
            "t_servidor": iso(t_servidor or agora()),
            "operador": self.operador,
            "id_peca": id_peca,
            # sha256_payload e obrigatorio e tem de ser string: usa {} quando nao ha payload
            "sha256_payload": sha256_json(payload if payload is not None else {}),
            "sha256_anterior": None,  # preenchido na selagem
        }
        self.doc["eventos"].append(ev)
        return ev

    def alerta(self, tipo: str, id_peca: str | None, t_s: float | None, detalhe: str) -> None:
        self.doc["contagem"]["alertas"].append(
            {"tipo": tipo, "t_s": None if t_s is None else float(t_s), "id_peca": id_peca, "detalhe": detalhe}
        )

    # ---- fontes de vídeo ----------------------------------------------
    def definir_video_cenital(self, caminho: str, sha: str, fps: float, largura: int, altura: int,
                              inicio_servidor: datetime | None = None) -> dict:
        v = {
            "arquivo": caminho, "sha256": sha, "fps": float(fps),
            "largura_px": int(largura), "altura_px": int(altura),
            "inicio_servidor": iso(inicio_servidor) if inicio_servidor else None,
        }
        self.doc["fonte"]["video_cenital"] = v
        return v

    def definir_video_etiqueta(self, caminho: str, sha: str, fps: float, largura: int, altura: int,
                               inicio_servidor: datetime | None = None) -> dict:
        v = {
            "arquivo": caminho, "sha256": sha, "fps": float(fps),
            "largura_px": int(largura), "altura_px": int(altura),
            "inicio_servidor": iso(inicio_servidor) if inicio_servidor else None,
        }
        self.doc["fonte"]["video_etiqueta"] = v
        return v

    # ---- peças ---------------------------------------------------------
    def adicionar_peca(self, peca: dict) -> dict:
        if not peca["id_peca"].startswith(self.codigo + "-P"):
            raise ValueError(f"id_peca {peca['id_peca']!r} nao comeca com {self.codigo}-P")
        self.doc["pecas"].append(peca)
        return peca

    # ---- fechamento ----------------------------------------------------
    def recalcular_contagem(self, contagem_declarada: int | None = None) -> None:
        pecas = self.doc["pecas"]
        confirmadas = sum(p["status"] == "confirmada" for p in pecas)
        c = self.doc["contagem"]
        c["pecas_detectadas"] = max(c["pecas_detectadas"], len(pecas))
        c["pecas_confirmadas"] = confirmadas
        if contagem_declarada is not None:
            c["contagem_declarada"] = int(contagem_declarada)
        c["divergencia"] = c["contagem_declarada"] is not None and c["contagem_declarada"] != confirmadas
        if c["divergencia"]:
            # o contrato exige t_s numérico: usa o último instante conhecido do rol (0.0 se não houver peça)
            tempos = [p.get("t_confirmacao_s") or p.get("t_entrada_analise_s") or 0.0 for p in pecas]
            detalhe = f"rol declara {c['contagem_declarada']}; {confirmadas} confirmadas"
            ja_existe = any(a["tipo"] == "divergencia_contagem" and a["detalhe"] == detalhe for a in c["alertas"])
            if not ja_existe:  # recalcular_contagem pode ser chamado mais de uma vez
                self.alerta("divergencia_contagem", None, max(tempos, default=0.0), detalhe)

    def recalcular_valoracao(self) -> None:
        pecas = self.doc["pecas"]
        soma = round(sum(p["valoracao"]["valor_estimado_brl"] or 0.0 for p in pecas), 2)
        self.doc["valoracao_rol"]["exposicao_total_brl"] = soma
        self.doc["valoracao_rol"]["pecas_alto_valor"] = int(
            sum(bool(p["valoracao"]["alto_valor"]) for p in pecas)
        )

    def _garantir_fotos(self) -> int:
        """O schema exige um objeto `imagem` em peca.foto e avaria.foto.

        Preenche com marcador o que o modulo ainda nao extraiu e devolve quantos
        marcadores foram usados (para o modulo avisar que falta prova visual).
        """
        faltando = 0
        for p in self.doc["pecas"]:
            if p.get("foto") is None:
                p["foto"] = imagem_placeholder(p["t_entrada_analise_s"])
                faltando += 1
            for a in p.get("avarias", []):
                if a.get("foto") is None:
                    a["foto"] = imagem_placeholder(a["gesto"]["t_fim_s"])
                    faltando += 1
        return faltando

    def fechar(self, latencias_ms: list[float] | None = None) -> dict:
        if self.doc["fonte"].get("video_cenital") is None:
            raise ValueError(
                "fonte.video_cenital e obrigatorio pelo contrato. "
                "Chame definir_video_cenital(...) antes de fechar()."
            )
        self.fotos_faltando = self._garantir_fotos()
        self.recalcular_contagem()
        self.recalcular_valoracao()
        self.doc["operadores"]["triagem"]["fim"] = iso(agora())
        # O contrato exige NUMERO aqui (nao aceita null): sem pecas, fica zero.
        ordenadas = sorted(latencias_ms or [])
        if ordenadas:
            n = len(ordenadas)
            p95 = ordenadas[min(n - 1, int(round(0.95 * (n - 1))))]
            self.doc["execucao"]["latencia_ms_por_peca"] = {
                "mediana": round(ordenadas[n // 2], 1),
                "p95": round(p95, 1),
                "max": round(ordenadas[-1], 1),
            }
        else:
            self.doc["execucao"]["latencia_ms_por_peca"] = {
                "mediana": 0.0, "p95": 0.0, "max": 0.0,
            }
        self.evento("fechamento_triagem")
        self.doc["integridade"]["gerado_em"] = iso(agora())
        return selar(self.doc)


def salvar(doc: dict, caminho: str | Path) -> None:
    Path(caminho).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
