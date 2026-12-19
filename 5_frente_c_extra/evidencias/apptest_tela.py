"""
Prova que a TELA Streamlit (RF9-RF11) renderiza e reage de verdade, sem
navegador: usa `streamlit.testing.v1.AppTest`.

    cd ExecucaoTotal/frente_c
    PYTHONDONTWRITEBYTECODE=1 nice -n 19 ../.venv/bin/python evidencias/apptest_tela.py

Sai com 0 se a tela (a) renderiza a grade do rol 9001 sem excecao, (b) libera o
fechamento quando tudo confere e (c) BLOQUEIA quando falta uma peca (RF11).
Material de exemplo/sintetico — nenhum numero de campo aqui.
"""
from __future__ import annotations

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]      # .../frente_c
sys.path.insert(0, str(AQUI))

from streamlit.testing.v1 import AppTest  # noqa: E402

falhas: list[str] = []


def checar(cond: bool, msg: str) -> None:
    print(("  ok  " if cond else "FALHA ") + msg)
    if not cond:
        falhas.append(msg)


def main() -> int:
    at = AppTest.from_file(str(AQUI / "app.py"), default_timeout=90)
    at.run()

    print("[1] render da grade (RF9)")
    checar(len(at.exception) == 0, "sem excecao ao renderizar")
    titulos = [t.value for t in at.title]
    checar(any("Frente C" in t for t in titulos), f"titulo presente: {titulos}")
    sub = [s.value for s in at.subheader]
    checar(any("Grade de entrada" in s and "9001" in s for s in sub),
           f"grade do rol 9001: {sub}")
    checar(len(at.checkbox) == 4, f"4 checkboxes (3 pecas + operacao degradada): {len(at.checkbox)}")

    print("[2] conferencia OK -> liberado (RF10)")
    at.button[0].click().run()
    checar(len(at.exception) == 0, "sem excecao ao registrar")
    sucessos = [s.value for s in at.success]
    erros = [e.value for e in at.error]
    checar(any("liberado" in s.lower() for s in sucessos), f"mensagem de liberado: {sucessos}")
    checar(not erros, f"nenhum erro: {erros}")

    print("[3] falta a peca 9001-P02 -> BLOQUEADO (RF11)")
    at.checkbox(key="ok_9001-P02").set_value(False)
    at.button[0].click().run()
    checar(len(at.exception) == 0, "sem excecao ao registrar")
    erros = [e.value for e in at.error]
    checar(any("BLOQUEADO" in e for e in erros), f"bloqueio na tela: {erros}")

    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} verificacao(oes) falharam")
        return 1
    print("RESULTADO: tela Streamlit renderiza, libera e bloqueia (dados de exemplo).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
