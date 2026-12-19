# Frente C (opcional, +5) — tela de embalagem e rastreabilidade (RF9–RF11)

Implementa a Frente C da seção 7.3 do PDF: **recuperar o rol pelo código (RF9)**,
**registrar a conferência peça a peça contra a entrada (RF10)** e
**bloquear o fechamento em caso de divergência, registrando a ocorrência como
evento novo (RF11)** — sem nunca sobrescrever o evento anterior, para preservar a
cadeia de hash do contrato v1.0.0.

Tudo dentro de `ExecucaoTotal/frente_c/`. A saída real do projeto
(`Projeto_CFTV_Lavanderia/saidas/rol_9001.json`) é lida **somente**; a tela grava
apenas em `ExecucaoTotal/frente_c/saidas/`.

---

## 1. Arquivos

| arquivo | o que é |
|---|---|
| `conferencia.py` | núcleo puro (só stdlib): RF9 (`recuperar_rol`, `grade_pecas`), RF10/RF11 (`conferir_embalagem`), emparelhamento, divergências, veredito e eventos novos encadeados |
| `testes_conferencia.py` | 13 testes `unittest` (sem UI) — provam os 3 casos obrigatórios e a imutabilidade do registro |
| `app.py` | a tela: Streamlit (principal) + modo alternativo `http.server` da stdlib (sem Streamlit) |
| `evidencias/` | logs com comando + exit code (unittest, contrato, HTTP 200 nos dois modos, `AppTest` da tela) |
| `evidencias/rodar_evidencias.sh` | reproduz todas as evidências de uma vez |
| `evidencias/apptest_tela.py` | roda a tela Streamlit sem navegador (`streamlit.testing.v1.AppTest`) e prova liberar/bloquear |
| `saidas/` | JSON conferido gerado pela tela (ex.: `rol_9001_embalagem.json`) |
| `README.md` | este arquivo |

## 2. Como rodar na banca

### 2.1 Testes (sem interface) — primeiro o que é verificável

```bash
cd "ExecucaoTotal/frente_c"
export PYTHONDONTWRITEBYTECODE=1
nice -n 19 ../.venv/bin/python -m unittest -v
```

Ou da raiz do workspace:

```bash
PYTHONDONTWRITEBYTECODE=1 nice -n 19 ExecucaoTotal/.venv/bin/python -m unittest \
    discover -s ExecucaoTotal/frente_c -p "testes_*.py" -v
```

Esperado: `Ran 13 tests … OK`, exit `0`.

### 2.2 Tela (Streamlit)

```bash
cd "ExecucaoTotal/frente_c"
PYTHONDONTWRITEBYTECODE=1 nice -n 19 ../.venv/bin/streamlit run app.py \
    --server.headless true --server.port 8899
```

Abra `http://127.0.0.1:8899/`. (Evidência do HTTP 200: `evidencias/03_streamlit_http200.log`.)

### 2.3 Tela alternativa SEM Streamlit (`http.server` da stdlib)

```bash
cd "ExecucaoTotal/frente_c"
PYTHONDONTWRITEBYTECODE=1 nice -n 19 ../.venv/bin/python app.py --servidor --porta 8899
```

Abra `http://127.0.0.1:8899/`. (Evidência: `evidencias/04_http_server_alternativo.log`.)

### 2.4 Rodar todas as evidências de uma vez

```bash
cd "ExecucaoTotal/frente_c"
nice -n 19 bash evidencias/rodar_evidencias.sh
```

## 3. O que a tela mostra

**RF9 — grade de entrada.** Pede o código numérico do rol (ex.: `9001`) e exibe
uma linha por peça: foto (ou o `sha256` e o instante `t_s` quando não há arquivo
de imagem), `status`, tipo, se a etiqueta é legível e quantos símbolos tem,
as **avarias** (id, tipo e medida em mm quando existe) e a **ordem de separação**.
Quando existe `conjunto_proprio/rol_1001/anotacao.json`, mostra também a
contagem declarada e o número de anotadores — **nomes não são exibidos**.

**RF10 — conferência peça a peça.** Para cada peça da grade há um check
“conferida” e um campo “código lido” (já preenchido com o id esperado). Também
aceita códigos lidos que **não** estão na entrada e, opcionalmente, a contagem do
rol impresso (operação degradada, sem tela/câmera).

O núcleo classifica cada item em:

| situação | significado |
|---|---|
| `ok` | peça da entrada lida no próprio slot |
| `sem_par` | peça da entrada que não foi conferida |
| `a_mais` | código conferido que não pertence ao rol |
| `trocada` | o slot continha outro código do rol (peças foram trocadas de lugar) |
| `duplicada` | o mesmo código foi conferido mais de uma vez |

**RF11 — veredito e bloqueio.** Qualquer anomalia — peça da entrada não conferida,
código a mais, peça trocada de slot, peça duplicada ou contagem declarada maior que
a entrada — produz `fechamento_bloqueado = true` e `veredito = bloqueado`; sem
anomalia, o fechamento é liberado.

> **Atenção ao campo `divergencia` (leia antes de consumir o JSON):**
> `divergencia` segue a definição do `kit/validar.py` (peça da entrada não
> conferida); **peça a mais, troca, duplicata e contagem divergente NÃO aparecem
> nesse campo** — elas vão em `ocorrencias` e bloqueiam via evento
> `fechamento_bloqueado`. **Para saber se o fechamento foi bloqueado, leia o
> evento, não o campo `divergencia`.**
>
> Motivo: o validador do professor rejeita o JSON se `divergencia` não casar com
> os `itens` conferidos (regra `embalagem` do `kit/validar.py`). Por isso pode
> existir `divergencia = false` com `fechamento_bloqueado = true` — é intencional
> e está coberto por `test_caso3_peca_a_mais_bloqueia` e
> `test_divergencia_bate_com_a_regra_do_kit`.

Nos dois casos o documento recebe eventos **novos** ao fim da lista —
`abertura_embalagem`, um `peca_conferida` por peça da entrada, `alerta` por
ocorrência, e `fechamento_embalagem` **ou** `fechamento_bloqueado` — cada um com
`sha256_payload` e `sha256_anterior` recalculados (mesmas regras de
`kit/validar.py`), além do bloco `conferencia_embalagem` no formato do contrato.
A saída vai para `saidas/rol_<codigo>_embalagem.json`; o JSON de entrada **não é
alterado**.

## 4. Prova de que o contrato continua válido

Os quatro casos gerados pela conferência são aceitos pelo validador do professor
(inclusive as regras de coerência da embalagem e a cadeia de hashes):

```bash
cd "Projeto_CFTV_Lavanderia"
for f in rol_9001_ok rol_9001_falta rol_9001_a_mais rol_9001_embalagem; do
  PYTHONDONTWRITEBYTECODE=1 ./.venv/bin/python kit/validar.py \
      "../ExecucaoTotal/frente_c/saidas/$f.json"
done
```

Saída obtida (`evidencias/02_saida_validada_no_contrato.log`):

| arquivo | veredito | evento de fechamento no JSON | eventos que o validador imprime | validador |
|---|---|---|---|---|
| `saidas/rol_9001_ok.json` | liberado | `fechamento_embalagem` | **14** encadeados | `OK — válido contra o contrato 1.0.0` |
| `saidas/rol_9001_falta.json` | bloqueado | `fechamento_bloqueado` | **15** encadeados | `OK — válido` |
| `saidas/rol_9001_a_mais.json` | bloqueado (peça a mais) | `fechamento_bloqueado` | **15** encadeados | `OK — válido` |
| `saidas/rol_9001_embalagem.json` | bloqueado (**peça sem par** — 9001-P02 não conferida) | `fechamento_bloqueado` | **15** encadeados | `OK — válido` (etapa 5) |

Contas fechadas: 14 = 9 da entrada + `abertura_embalagem` + 3 `peca_conferida` +
`fechamento_embalagem`; 15 = 9 + `abertura_embalagem` + 3 `peca_conferida` +
`alerta` (1 ocorrência) + `fechamento_bloqueado`.

`saidas/rol_9001_embalagem.json` é o arquivo **canônico** e é regravado a cada
conferência feita na tela. Na bateria de evidências a última conferência é a da
etapa 5 (`AppTest`), que **desmarca a peça 9001-P02** — por isso ele contém
`peca_sem_par`, e não o caso "peça a mais" (que fica em
`saidas/rol_9001_a_mais.json`). O README segue o conteúdo real do arquivo; o
validador roda de novo no fim de `evidencias/05_apptest_streamlit.log`.

## 5. O que ainda NÃO tem (pendências honestas)

- `[pendente: fotos por peça]` — o exemplo `rol_9001.json` aponta para
  `sem_foto.jpg`; a tela mostra o hash e o instante, não a imagem. Quando a
  Frente A gravar os recortes, a foto aparece sem mudar código.
- `[pendente: medida de avaria]` — no exemplo, `avarias[].medida` é `null`; a tela
  escreve “sem medida”. A conferência de embalagem não calcula medida (é RF3).
- `[pendente: anotação do conjunto próprio]` — `conjunto_proprio/rol_1001/anotacao.json`
  ainda está sem vídeo, sem SHA e sem medidas; a leitura dessa anotação já está
  implementada, mas o conteúdo é o esqueleto.
- `[pendente: teste com operador humano]` — a conferência foi exercitada com
  dados de exemplo e sintéticos; **não** houve sessão de embalagem real. Nenhum
  número de campo foi medido aqui.
- `[pendente: integração com a Frente B]` — a tela só lê/confere o que está no
  JSON; etiqueta, material, valoração e ordem de separação da Frente B aparecem
  se estiverem no documento, mas não são preenchidos por esta frente.
- `[pendente: latência]` — não há medição de latência da tela; a métrica de
  execução do contrato continua a da Frente A.

## 6. Dados, ética e limites

- Só trafegam **código numérico de rol** e `id_peca` (`<rol>-P<nn>`). Nenhum
  nome, telefone, endereço, rosto ou peça de cliente.
- O rol `9001` é a **saída de exemplo** do projeto (dados fictícios/sintéticos);
  nada aqui é resultado de campo nem prova de acurácia.
- **Nenhuma meta do projeto é declarada atingida** neste material. Os testes
  provam o comportamento do software (liberado/bloqueado e integridade da
  cadeia), não a precisão do sistema em campo.
