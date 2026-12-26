# Da câmera de segurança ao sensor de processo

Triagem de roupas por visão computacional a partir da câmera cenital (de cima) da bancada de uma lavanderia. Projeto Integrado *Redes Sociais e Marketing* (CDIA, PUC-SP, 2026.2), Frente A, com a lavanderia parceira como proponente.

**Equipe:** Beatriz Inoue · [Maria Gabriela Ferreira](https://github.com/mgabrieladumont) · [Giovanna Freitas da Silva](https://github.com/gigimananas) · João Pedro Coelho
**Professor:** Prof. Dr. Rooney R. A. Coelho

## O que faz

Um comando: entra o vídeo da câmera, sai um arquivo JSON validado contra um contrato.

```bash
python -m triagem --cenital rol.mp4 --rol 2001 -o saida.json --validar
```

- **Contar** peças pelas zonas de entrada, análise e saída (RF1)
- **Apontar** avarias com o dedo, via MediaPipe, guardando o quadro mais nítido (RF2)
- **Medir** a avaria em mm com gabarito ArUco impresso (RF3)
- **Registrar** tudo com horário e código de verificação, sem dado de cliente (RF12)
- **Conferir** a embalagem peça a peça e bloquear o fechamento se faltar ou sobrar (Frente C, extra)
- **Leitura de rede:** grafo bipartido (entrada × saída) e grafo temporal por peça, com networkx

Roda em CPU, local, sem internet. Se a câmera falha ou falta o gabarito, o programa emite um alerta e segue.

## Resultados (sem atenuar)

Nenhuma meta foi atingida. Sem os vídeos da loja, a validação usou 5 vídeos públicos de dobra de camisa (Video Folding, CC BY 4.0) e 108 cenas sintéticas.

| Medida | Resultado | Meta |
|---|---|---|
| Erro médio da medida (sintético) | 12,1 % | ≤ 5 % |
| Medidas dentro de 10 % | 61,1 % | ≥ 80 % |
| Contagem (vídeo público) | 59 detectadas para 5 reais | — |
| Falsos positivos de gesto | 8,2 /min (IC95 4,8–13,2) | — |
| Latência por peça | 110–179 ms (mediana) | parcial |

O domínio da base pública (dobrar roupa) é diferente de triagem, o que explica a super-contagem. O que falta: gravar na bancada real, medindo contra régua.

## Estrutura

```
1_relatorio/            apresentação (PPTX, 13 slides)
2_codigo/               módulo src/triagem/, testes, scripts, notebooks executados
3_saidas_json/          saídas validadas pelo contrato
4_anotacao_e_desvio/    desvios do protocolo, métricas na base pública, anonimização
5_frente_c_extra/       tela de embalagem (Streamlit), 13 testes
6_leitura_de_rede/      grafos bipartido e temporal
docs/README_ENTREGA.md  README completo da entrega (divisão de trabalho, bases e licenças, desvios)
```

## Kit da disciplina (não incluído)

O módulo usa o kit de partida fornecido pelo professor (`contrato.json`, `validar.py`, `gerar_gabarito.py`, gabarito ArUco). Ele não faz parte deste repositório: para rodar a medida em mm e a validação do JSON, coloque os arquivos em `2_codigo/kit/`.

## Como rodar

```bash
pip install -r requirements.txt
cd 2_codigo && source ativar.sh
python testes/teste_frente_a.py             # 11 testes
python testes/teste_operacao_degradada.py   # 3 testes
```

Os vídeos e as bases públicas não estão no repositório (tamanho e LGPD). Licenças e citações das bases estão em `docs/README_ENTREGA.md`.

## Minha parte

Busca e documentação de 10 bases públicas com licença, bancada sintética da medida em mm, registro do desvio do protocolo, validação nos vídeos de dobra e o notebook de métricas (`4_anotacao_e_desvio/` e `2_codigo/notebooks/`).

## Uso de IA

Declarado em `docs/README_ENTREGA.md` (DeepSeek e Claude, como apoio; decisões da equipe).
