# Desvio do protocolo — conjunto próprio substituído por vídeos de base pública

*Texto para colar no README (seção "Desvios do protocolo").*

**O que o protocolo pedia (PDF §5.8 e §6):** conjunto próprio gravado pela equipe — 3 róis de 8 a 15 peças,
15 gestos, 10 avarias medidas com régua e gabarito, 30 etiquetas, ≥ 5 min de manuseio sem gesto.

**O que foi feito (25/11/2026):** a equipe **não gravou** o conjunto próprio. A validação usou **5 demonstrações da
Video Folding Demonstrations** (Verleysen, Biondina & wyffels, IDLab Ghent University–imec, 2020; DOI
10.1177/0278364920940408; **CC BY 4.0**), câmera "middle" (de cima), 10 quadros/s, organizadas como róis
2001–2005 (1 camisa cada) e 2010 (as 5 em sequência). Verdade de campo: `annotations.json` dos autores.

**LGPD:** os autores cobrem o rosto com uma elipse de cor; em alguns quadros ela vinha deslocada. A equipe ampliou a
máscara em todos os 1.239 quadros (`reforcar_anonimizacao.py`) e conferiu as folhas de contato. Vídeos fora do zip.

| métrica | resultado | veredito |
|---|---|---|
| Erro de contagem | 59 detectadas / 5 reais (1080 %); 0 confirmadas | NÃO atingida |
| Falsos positivos de gesto | 17/17 detecções são FP; 8,2 FP/min (IC95 4,8–13,2) | NÃO atingida |
| Latência por peça | 110–179 ms de mediana por rol (CPU de nuvem, 2 vCPU) | parcial |
| Recall do gesto, medida em mm, etiqueta | não mensuráveis nesta base | pendente |

**Leitura honesta:** base pública não substitui o conjunto próprio (enunciado §6); domínio diferente (dobra, não triagem).
