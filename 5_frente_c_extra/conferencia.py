"""
Frente C (opcional) — nucleo de RF9/RF10/RF11: conferencia de embalagem.

PDF, secao 7.3 e Tabela 1:
  * RF9  — recuperar o rol pelo codigo numerico e exibir a grade das pecas (Frente C);
  * RF10 — registrar a conferencia peca a peca e comparar com a entrada;
  * RF11 — bloquear o fechamento em caso de divergencia e registrar a ocorrencia.

Este modulo e o nucleo PURO (sem UI, sem dependencias fora da stdlib). A tela
(`app.py`) so chama estas funcoes. Regras de integridade do contrato v1.0.0,
identicas a `kit/validar.py` do projeto:

  * JSON canonico = json.dumps(obj, sort_keys=True, separators=(",", ":"),
    ensure_ascii=False).encode("utf-8");
  * eventos[i].sha256_anterior = SHA-256 do JSON canonico de eventos[i-1]
    (null no evento 0);
  * eventos[i].sha256_payload = SHA-256 do JSON canonico do payload do evento;
  * integridade.sha256_documento = SHA-256 do JSON canonico do documento com o
    proprio campo trocado por "".

O documento de entrada NUNCA e alterado: `conferir_embalagem` trabalha sobre uma
copia profunda e acrescenta eventos ao fim da lista (correcao = evento novo,
nunca sobrescrita).

INTEGRACAO (leia antes de consumir o campo `divergencia`):
`divergencia` segue a definicao do `kit/validar.py` (peca da entrada nao
conferida); peca a mais, troca, duplicata e contagem divergente NAO aparecem
nesse campo — elas vao em `ocorrencias` e bloqueiam via evento
`fechamento_bloqueado`. Para saber se o fechamento foi bloqueado, leia o evento,
nao o campo `divergencia`.

Privacidade: so trafegam codigo numerico de rol e id de peca (`<rol>-P<nn>`).
Nenhum nome, telefone, endereco ou dado de cliente entra aqui.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

VERSAO_CONTRATO = "1.0.0"
MODULO = "frente_c-embalagem 0.1.0"
FUSO_PADRAO = timezone(timedelta(hours=-3))  # America/Sao_Paulo

#: situacoes possiveis de uma peca da entrada na conferencia
SITUACAO_OK = "ok"
SITUACAO_SEM_PAR = "sem_par"        # estava na entrada e nao foi conferida
SITUACAO_A_MAIS = "a_mais"          # conferida na embalagem e ausente da entrada
SITUACAO_TROCADA = "trocada"        # slot conferido continha outro codigo do rol
SITUACAO_DUPLICADA = "duplicada"    # mesmo codigo conferido mais de uma vez

SITUACOES_DIVERGENTES = (
    SITUACAO_SEM_PAR,
    SITUACAO_A_MAIS,
    SITUACAO_TROCADA,
    SITUACAO_DUPLICADA,
)

_OPERADOR_RE = re.compile(r"^OP-[0-9]{2,4}$")


# --------------------------------------------------------------------------
# Núcleo dos hashes (mesmas regras do kit — nao ha duas verdades)
# --------------------------------------------------------------------------
def canonico(obj: Any) -> bytes:
    """JSON canonico do contrato v1.0.0."""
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
    """Recalcula a cadeia de eventos e o hash do documento. Igual ao kit/validar.py."""
    anterior = None
    for ev in doc["eventos"]:
        ev["sha256_anterior"] = anterior
        anterior = sha256_json(ev)
    doc["integridade"]["sha256_documento"] = hash_documento(doc)
    return doc


def verificar_cadeia(doc: dict) -> list[str]:
    """Devolve a lista de erros de integridade (vazia = cadeia e hash conferem)."""
    erros: list[str] = []
    anterior = None
    for i, ev in enumerate(doc.get("eventos", [])):
        if ev.get("seq") != i:
            erros.append(f"evento {i}: seq fora de ordem ({ev.get('seq')!r})")
        if ev.get("sha256_anterior") != anterior:
            erros.append(f"evento {i}: cadeia de hash quebrada")
        anterior = sha256_json(ev)
    try:
        if doc["integridade"]["sha256_documento"] != hash_documento(doc):
            erros.append("integridade.sha256_documento nao confere")
    except (KeyError, TypeError):
        erros.append("integridade ausente ou malformada")
    return erros


def agora(tz: timezone = FUSO_PADRAO) -> datetime:
    return datetime.now(tz)


def iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


# --------------------------------------------------------------------------
# RF9 — recuperar o rol pelo codigo e montar a grade
# --------------------------------------------------------------------------
def carregar_documento(caminho: str | Path) -> dict:
    """Le um JSON de saida do contrato (SOMENTE LEITURA). Nao valida o schema."""
    p = Path(caminho)
    if not p.is_file():
        raise FileNotFoundError(f"documento nao encontrado: {p}")
    doc = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or "rol" not in doc or "pecas" not in doc:
        raise ValueError(f"nao parece uma saida do contrato v{VERSAO_CONTRATO}: {p}")
    return doc


def recuperar_rol(doc: dict, codigo: str | int) -> dict:
    """RF9: confere o codigo numerico do rol e devolve o documento.

    Chave de junção do contrato: `rol.codigo` + `id_peca` (PDF, secao 7.4).
    """
    codigo = str(codigo).strip()
    if not re.fullmatch(r"[0-9]{4,12}", codigo):
        raise ValueError("codigo de rol invalido: use 4 a 12 digitos (so numeros)")
    achado = str(doc.get("rol", {}).get("codigo", ""))
    if achado != codigo:
        raise KeyError(f"rol {codigo} nao esta neste documento (codigo presente: {achado})")
    return doc


def grade_pecas(doc: dict) -> list[dict]:
    """RF9: grade de exibicao — uma linha por peca, com foto e avarias.

    Nao inventa dado: o que nao existe no JSON aparece como None/`sem_foto`.
    """
    linhas: list[dict] = []
    for peca in doc.get("pecas", []):
        foto = peca.get("foto") or {}
        etiqueta = peca.get("etiqueta") or {}
        avarias = peca.get("avarias") or []
        ordem = peca.get("ordem_separacao") or {}
        linhas.append(
            {
                "id_peca": peca.get("id_peca"),
                "sequencia": peca.get("sequencia"),
                "status": peca.get("status"),
                "tipo_classe": (peca.get("tipo") or {}).get("classe"),
                "foto_arquivo": foto.get("arquivo"),
                "foto_sha256": foto.get("sha256"),
                "foto_t_s": foto.get("t_s"),
                "etiqueta_legivel": etiqueta.get("legivel"),
                "n_simbolos": len(etiqueta.get("simbolos") or []),
                "n_avarias": len(avarias),
                "avarias": [
                    {
                        "id_avaria": a.get("id_avaria"),
                        "tipo": a.get("tipo"),
                        "medida": a.get("medida"),
                    }
                    for a in avarias
                ],
                "ordem_separacao": list(ordem.get("instrucoes") or []),
            }
        )
    return linhas


# --------------------------------------------------------------------------
# RF10/RF11 — conferencia peca a peca, veredito e eventos novos
# --------------------------------------------------------------------------
@dataclass
class ItemConferencia:
    """Um item da conferencia (o que entra em `conferencia_embalagem.itens`)."""

    id_peca: str
    conferida: bool
    t_servidor: str
    situacao: str
    codigo_lido: str | None = None
    na_entrada: bool = True

    def para_contrato(self) -> dict:
        return {
            "id_peca": self.id_peca,
            "conferida": bool(self.conferida),
            "t_servidor": self.t_servidor,
        }


@dataclass
class ResultadoConferencia:
    """Saida de `conferir_embalagem`: veredito + documento selado com eventos novos."""

    codigo_rol: str
    operador: str
    itens: list[ItemConferencia] = field(default_factory=list)
    extras: list[dict] = field(default_factory=list)
    trocas: list[dict] = field(default_factory=list)
    ocorrencias: list[str] = field(default_factory=list)
    eventos_novos: list[dict] = field(default_factory=list)
    documento: dict | None = None
    t_servidor: str | None = None

    # -- veredito ----------------------------------------------------------
    @property
    def divergencia(self) -> bool:
        """Campo `conferencia_embalagem.divergencia` do contrato.

        `divergencia` segue a definicao do `kit/validar.py` (peca da entrada nao
        conferida); peca a mais, troca, duplicata e contagem divergente NAO
        aparecem nesse campo — elas vao em `ocorrencias` e bloqueiam via evento
        `fechamento_bloqueado`. Para saber se o fechamento foi bloqueado, leia o
        evento (`fechamento_bloqueado` / `fechamento_embalagem`), nao o campo
        `divergencia`.
        """
        return any(not i.conferida for i in self.itens if i.na_entrada)

    @property
    def anomalias(self) -> list[str]:
        """Toda divergencia operacional (inclui peca a mais e contagem)."""
        return list(self.ocorrencias)

    @property
    def fechamento_bloqueado(self) -> bool:
        """RF11: qualquer anomalia bloqueia o fechamento."""
        return bool(self.ocorrencias)

    @property
    def veredito(self) -> str:
        """RF11: `bloqueado` em qualquer divergencia; senao `liberado`."""
        return "bloqueado" if self.fechamento_bloqueado else "liberado"

    def por_situacao(self, situacao: str) -> list[ItemConferencia]:
        return [i for i in self.itens if i.situacao == situacao]

    # -- contrato ----------------------------------------------------------
    def para_contrato(self) -> dict:
        """Bloco `conferencia_embalagem` no formato do contrato v1.0.0.

        `itens` lista apenas as pecas da ENTRADA (a grade que se confere). O que
        foi lido a mais nao e' peca do rol: fica em `ocorrencias` e nos eventos.
        """
        return {
            "itens": [i.para_contrato() for i in self.itens if i.na_entrada],
            "divergencia": self.divergencia,
            "fechamento_bloqueado": self.fechamento_bloqueado,
            "ocorrencias": list(self.ocorrencias),
        }

    def resumo(self) -> str:
        total = len([i for i in self.itens if i.na_entrada])
        conf = len([i for i in self.itens if i.na_entrada and i.conferida])
        linhas = [
            f"rol {self.codigo_rol} · operador {self.operador} · {self.t_servidor}",
            f"entrada: {total} peca(s) · conferidas: {conf}/{total} · veredito: {self.veredito.upper()}",
        ]
        if self.ocorrencias:
            linhas.append("ocorrencias (fechamento bloqueado — RF11):")
            linhas += [f"  - {o}" for o in self.ocorrencias]
        else:
            linhas.append("sem divergencia: fechamento liberado")
        return "\n".join(linhas)


def _normalizar_conferidos(conferidos: Iterable[Any]) -> list[tuple[str, str]]:
    """Aceita `"9001-P01"` (codigo lido = esperado) ou
    `{"id_peca": "9001-P01", "codigo_lido": "9001-P02"}` (slot × codigo lido)."""
    saida: list[tuple[str, str]] = []
    for c in conferidos:
        if isinstance(c, str):
            c = c.strip()
            if not c:
                continue
            saida.append((c, c))
        elif isinstance(c, dict):
            lido = c.get("codigo_lido", c.get("id_peca"))
            esperado = c.get("id_peca", lido)
            if esperado is None:
                raise ValueError(f"item de conferencia sem id_peca: {c!r}")
            saida.append((str(esperado).strip(), str(lido).strip()))
        else:
            raise ValueError(f"item de conferencia invalido: {c!r}")
    return saida


def conferir_embalagem(
    doc: dict,
    conferidos: Sequence[Any],
    operador: str = "OP-02",
    t_servidor: str | datetime | None = None,
    contagem_declarada: int | None = None,
) -> ResultadoConferencia:
    """RF10 + RF11: compara a saida conferida com a entrada e sela os eventos.

    `conferidos` e a leitura da estacao de embalagem: uma lista em que cada item e
    o codigo lido (`"9001-P01"`) ou um par slot × codigo lido
    (`{"id_peca": "9001-P01", "codigo_lido": "9001-P02"}`).

    Devolve `ResultadoConferencia`. Qualquer anomalia (peca da entrada nao
    conferida, codigo a mais, troca, duplicata ou contagem maior no papel)
    bloqueia o fechamento (RF11) e gera evento novo — o documento de entrada nao
    e modificado. Ver a nota sobre `divergencia` × `fechamento_bloqueado` na
    propriedade `ResultadoConferencia.divergencia`.

    `contagem_declarada` (opcional) e o numero contado no rol impresso; se for
    MAIOR que as pecas da entrada, tambem entra como ocorrencia e bloqueia.
    """
    if not _OPERADOR_RE.fullmatch(str(operador)):
        raise ValueError("operador invalido: use o padrao OP-00 (contrato v1.0.0)")

    if t_servidor is None:
        t = agora()
    elif isinstance(t_servidor, datetime):
        t = t_servidor
    else:
        t = datetime.fromisoformat(str(t_servidor))
    if t.tzinfo is None:
        t = t.replace(tzinfo=FUSO_PADRAO)
    t_iso = iso(t)

    entrada = [p for p in doc.get("pecas", []) if p.get("id_peca")]
    entrada_ids = [str(p["id_peca"]) for p in entrada]
    entrada_set = set(entrada_ids)

    leituras = _normalizar_conferidos(conferidos)
    contagem: dict[str, int] = {}
    por_slot: dict[str, list[str]] = {}
    for slot, lido in leituras:
        contagem[lido] = contagem.get(lido, 0) + 1
        por_slot.setdefault(slot, []).append(lido)

    itens: list[ItemConferencia] = []
    ocorrencias: list[str] = []
    trocas: list[dict] = []
    extras: list[dict] = []

    # 1) uma linha por peca da entrada (diagnostico por SLOT, nao so por codigo)
    for pid in entrada_ids:
        n = contagem.get(pid, 0)
        lidos_no_slot = por_slot.get(pid, [])  # o que foi lido no slot desta peca
        if n == 0:
            itens.append(ItemConferencia(pid, False, t_iso, SITUACAO_SEM_PAR, None, True))
            ocorrencias.append(f"peca_sem_par: {pid} esta na entrada e nao foi conferida")
        elif n > 1:
            itens.append(ItemConferencia(pid, True, t_iso, SITUACAO_DUPLICADA, pid, True))
            ocorrencias.append(f"peca_duplicada: {pid} foi conferida {n} vezes")
        elif lidos_no_slot == [pid]:
            itens.append(ItemConferencia(pid, True, t_iso, SITUACAO_OK, pid, True))
        else:
            # o codigo desta peca foi lido, mas fora do slot dela (ou o slot dela
            # continha outro codigo): peca presente e fora de lugar = troca.
            slots_lidos = [s for s, lidos in por_slot.items() if pid in lidos]
            slot_lido = slots_lidos[0] if slots_lidos else pid
            itens.append(ItemConferencia(pid, True, t_iso, SITUACAO_TROCADA, slot_lido, True))
            trocas.append({"slot": pid, "codigo_lido": slot_lido})
            ocorrencias.append(f"peca_trocada: {pid} foi lida no slot {slot_lido}")

    # 2) codigos lidos que nao pertencem ao rol (peca a mais / estranha).
    #    Nao entram em `itens` (nao sao pecas da grade de entrada); viram
    #    ocorrencia + evento `alerta` e bloqueiam o fechamento (RF11).
    for lido in sorted(set(contagem) - entrada_set):
        extras.append({"codigo_lido": lido, "vezes": contagem[lido]})
        ocorrencias.append(f"peca_a_mais: {lido} foi conferida e nao esta na entrada")

    # 3) slots que nao existem na entrada e cujo codigo lido pertence ao rol
    #    (ex.: operador digitou um slot errado) — ja contam como troca acima.
    for slot, lidos in sorted(por_slot.items()):
        if slot in entrada_set:
            continue
        for lido in lidos:
            if lido in entrada_set and lido != slot:
                trocas.append({"slot": slot, "codigo_lido": lido})
                ocorrencias.append(
                    f"peca_trocada: o slot {slot} (fora da entrada) continha o codigo {lido}"
                )

    # 4) contagem declarada (rol impresso) maior que a entrada = peca a mais
    if contagem_declarada is not None:
        n_decl = int(contagem_declarada)
        if n_decl < 0:
            raise ValueError("contagem declarada nao pode ser negativa")
        if n_decl > len(entrada_ids):
            ocorrencias.append(
                f"contagem_a_mais: o rol impresso declarou {n_decl} peca(s) e a entrada tem "
                f"{len(entrada_ids)}"
            )

    # 5) deduplica ocorrencias preservando a ordem
    vistas: set[str] = set()
    ocorrencias = [o for o in ocorrencias if not (o in vistas or vistas.add(o))]

    resultado = ResultadoConferencia(
        codigo_rol=str(doc.get("rol", {}).get("codigo", "")),
        operador=str(operador),
        itens=itens,
        extras=extras,
        trocas=trocas,
        ocorrencias=ocorrencias,
        t_servidor=t_iso,
    )

    # -- eventos novos (imutaveis, encadeados) -----------------------------
    novo = copy.deepcopy(doc)
    novo.setdefault("eventos", [])
    proximo = len(novo["eventos"])

    def evento(tipo: str, id_peca: str | None, payload: dict) -> dict:
        nonlocal proximo
        ev = {
            "seq": proximo,
            "tipo": tipo,
            "t_servidor": t_iso,
            "operador": str(operador),
            "id_peca": id_peca,
            "sha256_payload": sha256_json(payload),
            "sha256_anterior": None,  # selado ao final
        }
        novo["eventos"].append(ev)
        resultado.eventos_novos.append(ev)
        proximo += 1
        return ev

    evento("abertura_embalagem", None, {"codigo_rol": resultado.codigo_rol, "modulo": MODULO})
    for item in itens:
        evento(
            "peca_conferida",
            item.id_peca,
            {
                "id_peca": item.id_peca,
                "conferida": item.conferida,
                "situacao": item.situacao,
                "codigo_lido": item.codigo_lido,
                "na_entrada": item.na_entrada,
            },
        )
    for oc in ocorrencias:
        evento("alerta", None, {"tipo": oc.split(":", 1)[0], "detalhe": oc})
    if resultado.fechamento_bloqueado:
        evento(
            "fechamento_bloqueado",
            None,
            {
                "divergencia": resultado.divergencia,
                "fechamento_bloqueado": True,
                "ocorrencias": list(ocorrencias),
            },
        )
    else:
        evento("fechamento_embalagem", None, {"divergencia": False, "itens": len(itens)})

    # -- blocos de estado do documento -------------------------------------
    novo["conferencia_embalagem"] = resultado.para_contrato()
    novo["operadores"] = dict(novo.get("operadores") or {})
    novo["operadores"]["embalagem"] = {"operador": str(operador), "inicio": t_iso, "fim": t_iso}
    # metadados de exibicao ficam fora do contrato? Nao: so o que o schema aceita.
    novo["execucao"] = dict(novo.get("execucao") or {})
    novo["execucao"]["modulo_versao"] = MODULO
    novo.setdefault("integridade", {})["gerado_em"] = t_iso

    selar(novo)
    resultado.documento = novo
    return resultado


def conferir_por_codigo(
    caminho_documento: str | Path,
    codigo: str | int,
    conferidos: Sequence[Any],
    operador: str = "OP-02",
    t_servidor: str | datetime | None = None,
) -> ResultadoConferencia:
    """Atalho RF9→RF11: carrega, confere o codigo do rol e faz a conferencia."""
    doc = recuperar_rol(carregar_documento(caminho_documento), codigo)
    return conferir_embalagem(doc, conferidos, operador=operador, t_servidor=t_servidor)


def salvar_documento(doc: dict, caminho: str | Path) -> Path:
    """Grava a saida conferida. O chamador deve gravar SO na propria pasta."""
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


# --------------------------------------------------------------------------
# Conferencia pelo rol impresso (operacao degradada, NFR do PDF)
# --------------------------------------------------------------------------
def conferir_por_contagem(doc: dict, contagem_declarada: int, operador: str = "OP-02",
                          t_servidor: str | datetime | None = None) -> ResultadoConferencia:
    """Modo degradado (NFR do PDF): sem tela/camera, confere so a CONTAGEM do papel.

    `contagem_declarada` e o numero contado no rol impresso. Confere as `n`
    primeiras pecas da entrada; o que sobrar fica sem par e o que faltar conta
    como contagem a mais — qualquer diferenca bloqueia (RF11).
    """
    ids = [str(p["id_peca"]) for p in doc.get("pecas", []) if p.get("id_peca")]
    n = int(contagem_declarada)
    if n < 0:
        raise ValueError("contagem declarada nao pode ser negativa")
    return conferir_embalagem(
        doc,
        ids[:n],
        operador=operador,
        t_servidor=t_servidor,
        contagem_declarada=n,
    )
