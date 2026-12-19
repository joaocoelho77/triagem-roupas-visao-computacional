"""
Módulo de triagem por visão computacional — Projeto Extensionista (CFTV da lavanderia).

PUC-SP · FACEI · CDIA · Projeto Integrado: Redes Sociais e Marketing · 2026.2
Equipe: Bia, Maria, Gih, João

Linha de comando única (como pede a seção 11 do PDF):

    python -m triagem --cenital rol_1001/cenital.mp4 \
                      --etiqueta rol_1001/etiqueta.mp4 \
                      --rol 1001 -o saida.json

Ver `python -m triagem --help`.
"""
from .contrato import (  # noqa: F401
    VERSAO_CONTRATO,
    DocumentoBuilder,
    avaria,
    canonico,
    imagem,
    imagem_de_arquivo,
    imagem_placeholder,
    medida,
    peca_vazia,
    salvar,
    selar,
    sha256_arquivo,
)

from .prova_visual import (  # noqa: F401
    foto_de_quadro,
    foto_mais_nitida,
    quadro_mais_nitido,
)

__version__ = "0.1.0"
