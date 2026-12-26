# README — entrega do projeto (zip)

**Projeto:** Da câmera de segurança ao sensor de processo — triagem de roupas por visão computacional
**Proponente:** lavanderia parceira (Rio de Janeiro, RJ)
**Instituição:** PUC-SP · FACEI · CDIA · 4º período · Projeto Integrado: Redes Sociais e Marketing — 2026.2
**Professor responsável:** Prof. Dr. Rooney R. A. Coelho
**Frente escolhida:** **(X) A — câmera cenital**
**Entrega:** sexta, 04/12/2026, pelo Teams (PDF, seção 11) — prazo adiado; a data original era 26/11/2026
**Banca:** sexta, 04/12/2026 (15 min de apresentação + 10 min de perguntas)

> Este é o **README de entrega da seção 11 do PDF**: divisão de trabalho, instruções de execução,
> bases usadas com licença e citação, declaração de uso de IA e a tabela de desvios do protocolo.
> Ele foi redigido a partir do que existe **no disco** em 30/10/2026 e atualizado em 27/11/2026 com a
> **decisão da equipe de não gravar** o conjunto próprio (ver §6). Onde a equipe precisa
> preencher dados humanos, o campo está **em branco** ou marcado `[a confirmar]`.

---

## 1. Identificação da equipe

| # | Nome | Papel no projeto |
|---|---|---|
| 1 | Beatriz Inoue  | Problema, proposta e comunicação |
| 2 | [Maria Gabriela Ferreira](https://github.com/mgabrieladumont) | Dados, privacidade, testes e medida em milímetros |
| 3 | Giovanna Freitas da Silva  | Módulo da Frente A, contrato, integração e redes |
| 4 | João Pedro Coelho | O que faltou em relação ao PDF, validação nos vídeos de dobra e métricas |

- **Equipe parceira na integração (outra frente):** **não houve.** Nenhuma equipe da Frente B fechou parceria, e a integração A + B não foi realizada. Seguindo a orientação do professor, a equipe entrega só o que foi possível fazer: a Frente A completa e a Frente C (extra).
- **Contato com a proponente:** sempre pela coordenação do curso (o PDF proíbe contato direto).

---

## 2. Divisão de trabalho por integrante

O trabalho foi dividido em **quatro partes de mesmo peso**. Cada integrante ficou responsável por uma parte
do projeto e apresenta, na banca, os slides da própria parte (cerca de 3 min 45 s para cada um). Como a
arguição é individual (seção 13 do enunciado), todos devem saber explicar qualquer parte do trabalho.

| Integrante | Parte | Slides na banca |
|---|---|---|
| Beatriz Inoue | Problema, proposta e comunicação | 1, 2, 3 e 13 |
| Giovanna Freitas da Silva | Módulo da Frente A, contrato, Frente C e redes | 4, 5 e 6 |
| Maria Gabriela Ferreira | Dados, privacidade, testes e medida em milímetros | 7, 8 e 9 |
| João Pedro Coelho | O que faltou em relação ao PDF, validação nos vídeos de dobra e métricas | 10, 11 e 12 |

### 2.1 Beatriz Inoue — Problema, proposta e comunicação

**Responsável por entender o problema da proponente e comunicar o projeto.**

- Leitura e entendimento do enunciado e do kit: comparativo entre as Frentes A, B e C, que levou à
  escolha da Frente A.
- As quatro lacunas da proponente e a proposta de valor (relatório, seção 1).
- Página para a proponente, em linguagem sem jargão (relatório, seção 6).
- Leitura de marketing: a prova visual como argumento de confiança com o cliente (relatório, seção 7).
- Redação e revisão final do relatório e organização da apresentação e do roteiro de fala da banca.

**Onde está:** `1_relatorio/relatorio.pdf` (seções 1, 6 e 7).

### 2.2 Giovanna Freitas da Silva — Módulo da Frente A, contrato, Frente C e redes

**Responsável pelo programa em si.**

- Estrutura do projeto `Projeto_CFTV_Lavanderia/` e o módulo `src/triagem/`, escrito do zero:
  zonas e contagem (RF1), gesto de avaria com MediaPipe (RF2), medida com gabarito ArUco (RF3) e
  registro de eventos (RF12).
- Linha de comando única: `python -m triagem`.
- Saídas no contrato JSON do kit, aprovadas no `validar.py`, com a linha do tempo por peça que a Frente B usaria.
- Operação degradada: câmera indisponível e avaria sem gabarito viram alertas, sem parar a triagem.
- Frente C (extra): tela de embalagem com conferência peça a peça e bloqueio do fechamento.
- Leitura de rede: grafo bipartido de conferência e grafo temporal por peça (relatório, seção 7).

**Onde está:** `2_codigo/src/triagem/`, `3_saidas_json/`, `5_frente_c_extra/` e `6_leitura_de_rede/`.

### 2.3 Maria Gabriela Ferreira — Dados, privacidade, testes e medida em milímetros

**Responsável por verificar o programa, cuidar da privacidade e explicar os dados usados.**

- Verificação do módulo e correção de bugs, incluindo o do alerta de divergência de contagem
  (`recalcular_contagem`, que saía sem horário e duplicado).
- Suíte de testes da Frente A (`testes/teste_frente_a.py`, 11/11 aprovados) e prova visual com hash
  (`prova_visual.py`).
- Script de métricas do módulo (`scripts/metricas.py`).
- Anonimização reforçada dos vídeos: máscara do rosto ampliada nos 1.239 quadros (LGPD, relatório, seção 9).
- Leitura e apresentação dos resultados da medida em milímetros na bancada sintética (relatório,
  seções 4.2 a 4.4).

**Onde está:** `2_codigo/testes/`, `2_codigo/scripts/`, `2_codigo/src/triagem/prova_visual.py` e
`4_anotacao_e_desvio/reforcar_anonimizacao.py`.

### 2.4 João Pedro Coelho — O que faltou em relação ao PDF, validação nos vídeos de dobra e métricas

**Responsável pelos dados, pela validação em vídeo real e por mostrar o que faltou em relação ao enunciado.**

- Recuperação do kit do professor e montagem do ambiente (`.venv`, `requirements.txt`, instalação).
- Busca, verificação e documentação das 10 bases públicas, com a licença de cada uma (relatório, seção 2.1).
- Bancada sintética do RF3 (medida em milímetros): 108 cenas, semente 7 (relatório, seção 4.2).
- Registro do desvio do protocolo: o que o PDF pedia e o que foi feito no lugar (relatório, seção 2.2;
  README, seção 6).
- Validação nos vídeos de dobra de camisa da Video Folding: preparação dos róis 2001–2005 e 2010 e
  medição de contagem, falsos positivos de gesto e latência (relatório, seções 4.1 e 4.7).
- Notebook `metricas_base_publica.ipynb`, executado, que gera as tabelas do relatório, e a análise de
  por que as metas não foram atingidas.

**Onde está:** `4_anotacao_e_desvio/` (`DESVIO_DO_PROTOCOLO.md`, `RESULTADOS_BASE_PUBLICA.md`,
`medir_base_publica.py`, `LEIA-ME_videos.md`, `anotacoes_dataset/`), `2_codigo/notebooks/` e
`2_codigo/requirements.txt`.


### 2.5 Trabalho em conjunto

- Decisões da equipe: escolha da Frente A, decisão de não gravar o conjunto próprio, entregar só o que foi
  possível (sem integração A + B, porque não houve equipe parceira, conforme orientação do professor) e o
  que declarar como pendente.
- Uso de IA como apoio, declarado no `README.md` (DeepSeek e Claude).

---

## 3. Instruções de execução (comandos exatos)

Tudo roda **local, em CPU, sem nuvem** (requisito da seção 2.4). Nenhum comando abaixo acessa a internet
depois de instalado.

### 3.1 Instalação

```bash
cd Projeto_CFTV_Lavanderia

# opção A — ambiente novo (Python 3.12):
python3 -m venv ~/venvs/lavanderia
~/venvs/lavanderia/bin/pip install -r requirements.txt

# opção B — ambiente já pronto nesta máquina:
source ativar.sh          # ativa .venv, ajusta LD_LIBRARY_PATH e PYTHONPATH=src
```

> `source ativar.sh` é **obrigatório nesta máquina**: sem ele, o MediaPipe falha com
> `libEGL.so.1: cannot open shared object file` e a suíte dá 10/11.

### 3.2 Rodar o módulo **a partir da anotação** (não precisa de OpenCV)

```bash
cd Projeto_CFTV_Lavanderia
source ativar.sh
python -m triagem --rol 9001 \
    --anotacao exemplos/anotacao_exemplo.json \
    -o saidas/rol_9001.json --contagem 3 --validar
```

Saída esperada:

```
linha do tempo: 3 peca(s)
salvo: saidas/rol_9001.json
  pecas: 3  confirmadas: 3  divergencia: False
OK — saidas/rol_9001.json valido contra o contrato 1.0.0: 3 pecas, 1 avarias, 9 eventos encadeados.
```

### 3.3 Rodar o módulo **a partir dos vídeos** (caminho ponta a ponta)

```bash
cd Projeto_CFTV_Lavanderia
source ativar.sh
python -m triagem \
    --cenital conjunto_publico/rol_2001/cenital.mp4 \
    --rol 2001 --origem base_publica --contagem 1 \
    -o saidas_publico/rol_2001.json --validar
```

> Os vídeos `conjunto_publico/rol_20XX/cenital.mp4` vêm da Video Folding (base pública, ver §6) e **não
> vão no zip**. As 6 saídas resultantes estão em `saidas_publico/` (no zip: `3_saidas_json/`).
> A métrica da base pública é gerada por `medir_base_publica.py` → `RESULTADOS_BASE_PUBLICA.md`.

### 3.4 Validar uma saída contra o contrato (o "OK" que fecha a entrega)

```bash
cd Projeto_CFTV_Lavanderia
./.venv/bin/python kit/validar.py saidas/rol_1001.json     # exit 0 = aprovado
./.venv/bin/python kit/validar.py saidas/rol_1001.json --selar   # re-sela depois de editar
```

### 3.5 Métricas com definição, n amostral e IC95 (critério 3)

```bash
cd Projeto_CFTV_Lavanderia
python scripts/metricas.py --pasta .                 # todos os pares saída + anotação
python scripts/metricas.py --saida saidas/rol_1001.json \
    --anotacao conjunto_proprio/rol_1001/anotacao.json --markdown saidas/metricas.md
```

### 3.6 Notebook de métricas

```bash
# tabelas da §4.7 do relatório (base pública): lê 3_saidas_json/ + anotacoes_dataset/
jupyter nbconvert --to notebook --execute 2_codigo/notebooks/metricas_base_publica.ipynb
# notebook original (rol de exemplo 9001 / modo demonstração)
jupyter nbconvert --to notebook --execute 2_codigo/notebooks/metricas_conjunto_proprio.ipynb
```

O `metricas_base_publica.ipynb` vai **já executado**, com as saídas visíveis: valida as 6 saídas no
`kit/validar.py` e gera as tabelas de contagem, falsos positivos de gesto (com IC95), latência e o quadro de metas.

### 3.6.1 Operação degradada, Frente C (extra) e leitura de rede

```bash
python 2_codigo/testes/teste_operacao_degradada.py              # câmera ausente/corrompida e avaria sem gabarito: 3 testes, exit 0
cd 5_frente_c_extra && python -m unittest testes_conferencia     # Frente C: 13 testes, exit 0
cd 6_leitura_de_rede && bash rodar_tudo.sh                        # critério 7: grafos de rede, 4/4 scripts com exit 0
```

### 3.7 Suíte de aceitação da Frente A

```bash
cd Projeto_CFTV_Lavanderia
source ativar.sh
python testes/teste_frente_a.py        # esperado: 11/11, exit 0
python testes/teste_operacao_degradada.py   # esperado: 3/3, exit 0
```

### 3.8 Preparar a pasta de um rol novo

```bash
cd Projeto_CFTV_Lavanderia
python scripts/preparar_rol.py conjunto_proprio/rol_1002
```

---

## 4. Bases usadas — licença e citação (critério 6)

Detalhes, links verificados e tamanhos reais em [`docs/4_BASES_PUBLICAS.md`](docs/4_BASES_PUBLICAS.md).

| Base | Licença | Citação | Onde é usada |
|---|---|---|
| Video Folding Demonstrations (IDLab, Ghent University–imec) | **CC BY 4.0** | Verleysen, Biondina & wyffels — IDLab, Ghent University-imec | desenvolvimento do RF2 (mãos manipulando roupa sobre mesa) |
| MediaPipe Hand Landmarker (Google) | **Apache 2.0** | ZHANG et al., *MediaPipe Hands*, arXiv:2006.10214 | ponta do indicador, 21 pontos da mão (RF2) |
| HaGRID v2 — classe `no_gesture` (SberDevices) | **CC BY-SA 4.0** (ShareAlike) | Nuzhdin et al., arXiv:2412.01508 | medir falsos positivos do gesto (RF2) |
| clothing-dataset-small (Alexey Grigorev) | **CC0 1.0** | GRIGOREV, A. | tipo de peça — **não baixada até 30/10** |
| Clothing Dataset for Second-Hand Fashion (RISE, Wargön Innovation, Myrorna — Zenodo) | **CC BY 4.0** | NAUMAN, F. Zenodo, DOI 10.5281/zenodo.13788681 | avaria, material, valor (Frente B) — **não baixada até 30/10** |

> ⚠️ **A HaGRID é ShareAlike.** Se a equipe publicar algo **derivado** dela (um modelo treinado, por
> exemplo), a derivação **herda** a CC BY-SA 4.0. Hoje a equipe usa `no_gesture` só para **medir falsos
> positivos**, não para treinar. Isso está declarado aqui de propósito (o PDF manda: *"na dúvida, não use"*).

**Bases do PDF que a equipe decidiu NÃO usar** (seção 4.3): `acs-clothing` (vazamento por aumento),
`Laundry Symbols (laundrymanager)` (sem imagens/versões), `AITEX Fabric Image Database` (sem licença
declarada; tecido em rolo), `DeepFashion2` (nada de bancada; termos não confirmados). Nenhuma está no
workspace. A base **FashionCare** entra apenas como **referência de taxonomia**, não como dado (sem
licença/link em 15/10/2026).

---

## 5. Declaração de uso de IA generativa (obrigatória — seção 13 do PDF)

| Ferramenta | Para quê | Onde |
|---|---|---|
| Assistente de IA (DeepSeek Harness, modelo `deepseek-v4.1-flash`) | apoio à implementação, revisão de código, testes e documentação | `src/triagem/` (RF2 e integração), `testes/`, `docs/` e scripts de download das bases |
| Claude (Anthropic) | apoio na preparação e anonimização dos vídeos da base pública, na correção de um bug do módulo, na revisão e formatação do relatório e dos slides (fontes, figuras, texto), na organização do pacote de entrega e do README, na montagem do notebook de métricas a partir do script da equipe e na correção da operação degradada do módulo (alertas `camera_indisponivel` e `gabarito_nao_detectado`, com 3 testes) | `4_anotacao_e_desvio/`, `1_relatorio/`, `README.md`, `2_codigo/notebooks/metricas_base_publica.ipynb`, `2_codigo/src/triagem/__main__.py`, `2_codigo/testes/teste_operacao_degradada.py` |

- **Não** foi usada nenhuma **API de nuvem** para inferência (Google Vision, GPT-4V, Gemini etc.) — a
  inferência é **local**, como a seção 2.4 exige.
- As decisões do projeto (frente escolhida, uso de base pública no lugar da gravação, o que declarar como
  pendente) foram da equipe. As duas ferramentas acima foram usadas como **apoio**, como a seção 13 do PDF permite.
- Código ou trecho adaptado de documentação oficial/tutoriais deve ser citado (seção 13 do PDF): copiar
  sem entender e sem citar é plágio e zera o trabalho.

---

## 6. Desvios do protocolo de captura

> O PDF exige que **cada desvio do protocolo de captura seja anotado no README** (seção 5, item 6/8 e
> seção 13).

**Desvio principal — a equipe decidiu não gravar o conjunto próprio.** O protocolo (PDF §5.8 e §6) pedia
3 róis de 8 a 15 peças, 15 gestos, 10 avarias medidas com régua e gabarito, 30 etiquetas e ≥ 5 min de
manuseio sem gesto. No lugar dele, a validação em vídeo real usou **5 demonstrações da Video Folding
Demonstrations** (Verleysen, Biondina & wyffels, IDLab Ghent University–imec, 2020; DOI
10.1177/0278364920940408; **CC BY 4.0**), câmera "middle" (de cima), 10 quadros/s. Verdade de campo:
`annotations.json` dos autores. Detalhes em `DESVIO_DO_PROTOCOLO.md` e `RESULTADOS_BASE_PUBLICA.md`.

| Rol | Desvio | Motivo | Impacto |
|---|---|---|
| 2001–2005 | vídeo de base pública (demos 0, 1, 3, 4, 17; 1 camisa cada) no lugar do rol gravado | decisão da equipe de não gravar | domínio de **dobra**, não triagem: não há fluxo entrada → análise → saída; contagem super-conta (59 para 5) |
| 2010 | as 5 demonstrações em sequência (5 camisas, 123,9 s) | simular um rol com várias peças | mesmo impacto; peças repetidas do mesmo domínio |
| todos | sem régua, gabarito ArUco nem gesto de avaria | a base não tem | erro em mm (RF3), recall do gesto e etiquetas **não mensuráveis**; RF3 só em cena sintética |
| todos | menos de 5 min de manuseio sem gesto (2,06 min) | duração total da amostra | IC95 largo nos falsos positivos (4,8–13,2 FP/min) |
| todos | máscara do rosto ampliada pela equipe em 1.239 quadros | a elipse do dataset às vezes vinha deslocada | LGPD: nenhum rosto visível; vídeos fora do zip |

**Outros desvios e pendências:**

| Desvio conhecido | Situação |
|---|---|
| Os vídeos da proponente **não foram cedidos** (seção 4.1 do PDF) | ✅ registrado no PDF; o projeto usa bases públicas e cena sintética |
| Uso da Video Folding: câmeras laterais no desenvolvimento do RF2; câmera "middle" (de cima) na validação | ✅ declarado; base pública **não substitui** o conjunto próprio (PDF §6) |
| HaGRID: usada a classe `no_gesture`, e não `point` | ✅ declarado; justificado (o gargalo é o falso positivo) |
| Resolução efetiva (px/mm) ainda **não medida** com o gabarito impresso | ⛔ pendente — `[a confirmar]` |
| Zonas do RF1 **não calibradas** (frações fixas 0,35/0,70) | ⛔ pendente |
| Gabarito impresso a 100% e conferido com régua | `[a confirmar]` |
| Latência medida em CPU de nuvem ociosa (Xeon 2,8 GHz, 2 vCPU), não em notebook | 🟡 parcial — 110–179 ms de mediana por rol, com MediaPipe (base pública) |

---

## 7. O que está pronto × o que **não** está

| Item da seção 11 | Estado |
|---|---|
| Módulo com linha de comando única | ✅ `src/triagem/` (aprovado no `kit/validar.py`) |
| Saídas JSON válidas | ✅ 7 saídas aprovadas no `kit/validar.py`: 6 de base pública (róis 2001–2005 e 2010) + rol de exemplo 9001 |
| Integração com a outra frente | ⛔ **não realizada**: não houve equipe parceira da Frente B. A saída da Frente A segue o contrato e traz a linha do tempo por peça (`id_peca`, `t_entrada_analise_s`, `t_confirmacao_s`) que a Frente B usaria |
| Operação degradada (seção 2.4 do PDF) | ✅ câmera ausente ou corrompida não interrompe: JSON válido com o alerta `camera_indisponivel`; avaria sem gabarito gera `gabarito_nao_detectado` (`testes/teste_operacao_degradada.py`, 3/3) |
| Conjunto próprio anotado + link dos vídeos | ⛔ **não gravado, por decisão da equipe** — substituído por vídeo de base pública com a anotação dos autores (§6); vídeos não publicados |
| Notebook de métricas executado | ✅ `2_codigo/notebooks/metricas_base_publica.ipynb`, executado: lê as saídas e as anotações e gera as tabelas da §4.7 |
| Frente C — tela de embalagem (extra, +5) | ✅ `5_frente_c_extra/`: conferência peça a peça e bloqueio do fechamento (RF9–RF11); 13 testes passando |
| Leitura de rede (critério 7) | ✅ `6_leitura_de_rede/`: grafo bipartido (emparelhamento, 4 casos, 2 algoritmos concordam) e grafo temporal, com dados simulados e semente 42 |
| Relatório PDF + apresentação | ✅ `1_relatorio/relatorio.pdf` (12 páginas) e `1_relatorio/apresentacao.pptx` (13 slides, 15 min, com notas de fala; a mesma versão usada no Canva) |
| README (este arquivo) | ✅ |

> **Nada aqui declara meta atingida.** As metas do RF3 foram **não atingidas** na bancada sintética
> (erro médio 12,1 % contra alvo ≤ 5 %; 61,1 % dentro de 10 % contra alvo ≥ 80 %), e o número que vale
> é o medido **contra a régua** — que exigiria uma gravação na bancada, fora do que a equipe fez. Em vídeo
> real de base pública, contagem (1080 %) e falsos positivos de gesto (8,2 FP/min) também ficaram **fora da meta**.

---

## 8. O que **NÃO** vai no zip

| Fora do zip | Por quê |
|---|---|
| **Vídeos** de base pública anonimizados (`conjunto_publico/rol_20XX/cenital.mp4`) | seção 11: vídeo **não** vai no zip; vão para o **OneDrive** da equipe (só a citação e o link entram) |
| **Bases públicas** (`bases/`, ~4,2 GB) | seção 4.3: bases grandes ficam **fora do OneDrive e fora do zip**; o código baixa ou aponta para elas |
| `.venv/` e `__pycache__/`, `*.pyc` | ambiente e artefatos; recriáveis com `requirements.txt` |
| **Termos de consentimento assinados** / `termos/assinados/` | LGPD: contêm dado pessoal do signatário; ficam **com a equipe, fora do repositório e do zip** (PDF, seção 5, item 6) |
| `bases/_amostra/`, `modelos/` | amostras e modelo baixável; `modelos/` está no `.gitignore` |
| Qualquer `*.zip` intermediário | o próprio artefato de entrega não se auto-inclui |

O `.gitignore` do projeto bloqueia esses caminhos: `bases/`, `.venv/`, `modelos/`, `conjunto_proprio/**/*.mp4`,
`termos/*.pdf`, `termos/assinados/`, `*.zip`, `__pycache__/`, `*.pyc`.

---

## 9. Estrutura da pasta entregue

**Como está no zip de entrega:**

```
CFTV_Lavanderia_entrega_final/
├── README.md                     (este arquivo)
├── 1_relatorio/                  relatorio.pdf (12 páginas) e apresentacao.pptx (13 slides, 15 min)
├── 2_codigo/                     módulo src/triagem/, kit/, testes/, scripts/, notebooks/ (executados), requirements.txt
├── 3_saidas_json/                7 saídas aprovadas no validar.py (róis 2001–2005, 2010 e 9001)
├── 4_anotacao_e_desvio/          desvio do protocolo, anotações dos autores da base, script de métricas e de anonimização
├── 5_frente_c_extra/             Frente C (opcional): tela de embalagem com conferência e bloqueio
└── 6_leitura_de_rede/            critério 7: grafo bipartido da conferência e grafo temporal (networkx, dados simulados)
```

**No projeto completo (repositório da equipe):**

```
Projeto_CFTV_Lavanderia/
├── README.md                 (este arquivo)
├── requirements.txt
├── ativar.sh
├── kit/                      contrato.json, validar.py, gabarito_aruco_A4.pdf, medir_avaria.ipynb
├── src/triagem/              o módulo (CLI única)
├── testes/                   teste_frente_a.py (11 testes) e teste_operacao_degradada.py (3 testes)
├── scripts/                  metricas.py, preparar_rol.py, baixar_base_*.py
├── notebooks/                metricas_conjunto_proprio.ipynb (executado)
├── saidas/                   JSON aprovados no validar.py
├── conjunto_proprio/         anotacao.json (rol_1001)
├── exemplos/                 anotacao_exemplo.json
├── docs/                     guia, plano, roteiro, bases, mensagem ao professor
└── termos/                   TERMO_DE_CONSENTIMENTO.md (versão em branco)
```

---

## 10. Como citar este trabalho

> INOUE, Beatriz; FERREIRA, Maria Gabriela; SILVA, Giovanna Freitas da; COELHO, João Pedro. **Da câmera de segurança ao sensor de processo: triagem de roupas por
> visão computacional (Frente A — câmera cenital).** Projeto Integrado: Redes Sociais e Marketing,
> PUC-SP, 2026.2. Professor: Prof. Dr. Rooney R. A. Coelho. Proponente: lavanderia parceira.
