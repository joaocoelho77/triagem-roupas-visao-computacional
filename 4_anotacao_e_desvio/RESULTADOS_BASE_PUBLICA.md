# Medição na base pública (Video Folding Demonstrations, câmera de cima) — Frente A

Origem: `base_publica` · 5 demonstrações, 1 camisa cada · 10 fps · duração total 123.9 s (2.06 min) · verdade de campo = `annotations.json` do dataset.

| rol | demo | peça | duração (s) | verdade | detectadas | confirmadas | gestos detectados (todos FP) |
|---|---|---|---|---|---|---|---|
| 2001 | 0 | shirt | 32.6 | 1 | 18 | 0 | 7 |
| 2002 | 1 | shirt | 33.9 | 1 | 15 | 0 | 7 |
| 2003 | 3 | shirt | 20.9 | 1 | 11 | 0 | 1 |
| 2004 | 4 | shirt | 23.1 | 1 | 8 | 0 | 0 |
| 2005 | 17 | shirt | 13.4 | 1 | 7 | 0 | 2 |
| **total** | | | **123.9** | **5** | **59** | **0** | **17** |

## Métricas

- **Erro de contagem (peças detectadas):** Σ|det − verdade| / Σ verdade = 54/5 = **1080 %** (alvo ≤ 2 %) → **NÃO atingido**.
- **Erro de contagem (peças confirmadas):** 5/5 = **100 %** — nenhuma peça cruzou análise → saída (não há esse fluxo na dobra).
- **Falsos positivos de gesto:** 17 detecções em 2.06 min sem nenhum gesto real = **8.2 FP/min** (IC95 de Poisson 4.8–13.2). Precisão = 0/17 ⇒ taxa de FP = **100 %** (alvo ≤ 5 %) → **NÃO atingido**.
- **Em que fase da dobra os FP acontecem:** folding: 10, unfolding: 6, flattening: 1.
- **Latência por peça (mediana / P95 por rol, ms):** 144/275; 166/303; 179/326; 177/342; 110/170 — Intel Xeon 2,8 GHz, 2 vCPU, ociosa, com MediaPipe ligado.
- **Não medidos (impossível nesta base):** recall do gesto (não há gesto de avaria), erro da medida em mm (não há régua nem gabarito), símbolos de etiqueta.

## Leitura honesta

- Domínio diferente: é **dobra** de camisa, não triagem. A pessoa mexe na peça o tempo todo e não há o fluxo entrada → análise → saída. O contador por zonas fragmenta a peça e as mãos em vários blobs, por isso super-conta.
- Os gestos detectados são **todos falsos positivos**: as mãos fazem movimentos curvos ao alisar e dobrar, e a heurística (laço fechado + permanência) dispara. É exatamente o risco que o enunciado manda medir nos ≥ 5 min de manuseio sem gesto.
- n pequeno (5 peças, ~2 min). Base pública **não substitui** o conjunto próprio (enunciado §6). Desvio registrado no README.
