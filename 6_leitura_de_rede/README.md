# `6_leitura_de_rede/` — critério 7 (5 pts): leitura de rede e de marketing

Dono: teammate `rede-marketing` (task-2). **Escreve só nesta pasta.**
Fonte de contexto: [`ExecucaoTotal/00_BRIEF.md`](../00_BRIEF.md) · PDF, seção 9.

> **Todos os dados desta pasta são SIMULADOS.** O rol 1001 é fictício e o cliente é um
> pseudônimo (`CLI-A`). Nenhum nome, telefone, endereço, rosto ou dado de terceiros.
> Nenhuma meta é declarada atingida.

## Como rodar (comando único)

```bash
cd "."
bash 6_leitura_de_rede/rodar_tudo.sh ; echo "EXIT=$?"
```

Sai `EXIT=0` se os 4 scripts terminarem bem. O resumo fica em
`evidencias/RESUMO_EXECUCAO.log`; cada script tem o seu log em `evidencias/<script>.log`.

O runner usa `ExecucaoTotal/.venv/bin/python`, `nice -n 19` e
`PYTHONDONTWRITEBYTECODE=1` (sem `__pycache__` em pasta de ninguém).

## Entregáveis

| arquivo | o que é |
|---|---|
| `grafo_bipartido.py` | a conferência entrada × saída como grafo bipartido (networkx). Emparelhamento máximo por `maximum_matching` **e** `hopcroft_karp_matching`; vértice sem par = divergência (RF11). 4 casos com 12 peças: sem divergência, 1 faltando, 1 a mais, 1 trocada. |
| `grafo_temporal.py` | histórico por peça como grafo temporal: cliente (pseudônimo) → rol → peça → avaria, com o tempo nas arestas. Duas visitas do mesmo rol (14 dias); compara a mesma avaria em duas datas e separa **desgaste de uso** de **dano no processo**. |
| `gerar_figura4.py` | monta a **Figura 4** do PDF (bipartido à esquerda, temporal à direita) a partir dos mesmos módulos que produzem os números. |
| `verificar_figuras.py` | verificação automática das figuras: arquivo existe, não está vazio, nada encosta na borda (texto cortado) e nenhum rótulo se sobrepõe. |
| `PAGINA_PROPONENTE.md` | a página de proposta de valor escrita **para a lavanderia parceira**, sem jargão: o que a prova visual muda, o que está pronto e o que **não** está. |
| `figuras/` | 3 PNG: `fig4_duas_leituras_de_rede.png`, `fig_emparelhamento_divergencia.png`, `fig_temporal_avarias.png`. |
| `resultados/` | os mesmos números em JSON, para o relatório consumir sem redigitar. |
| `evidencias/` | log de cada execução com exit code + `RESUMO_EXECUCAO.log`. |

## Resultados (SIMULADOS)

**Bipartido — 12 peças na entrada, semente 42, tolerância de medida 1,5 mm:**

| caso | emparelhamento máximo | fecha o rol? | divergência apontada |
|---|---|---|---|
| (a) sem divergência | 12 | sim | nenhuma |
| (b) 1 peça faltando | 11 | não | `E-07` sem par |
| (c) 1 peça a mais | 12 | não | `S-13` sem par |
| (d) 1 peça trocada | 11 | não | `E-05` e `S-05` sem par — a etiqueta confere, o item é outro |

Os dois algoritmos concordam nos quatro casos. O caso (d) é o argumento do critério:
a contagem fecharia 12 = 12 e o rol "estaria certo"; **contar não prova identidade.**

**Temporal — 9 peças, visitas 02/10/2026 e 16/10/2026 (14 dias):**
grafo com 37 vértices e 44 arestas. 3 danos no processo (um deles é avaria que **nasceu** entre as
visitas: 0,0 → 4,5 mm), 2 desgastes de uso, 3 sem alteração e 1 peça **não comparável** (não
reidentificada) — que fica fora da conta, declaradamente.

Os limiares da regra (salto ≥ 2,0 mm = dano; < 0,5 mm = estável) são **simulados** e precisam ser
calibrados no conjunto próprio antes de qualquer uso real.

## Limites declarados

- Nada aqui é resultado de campo: o conjunto próprio ainda não foi gravado.
- A regra de desgaste × dano é um limiar provisório, não um achado.
- A precisão do RF3 citada na página da proponente (12,1 % de erro médio; 61,1 % dentro de 10 %,
  n = 108, cena sintética) **não atinge a meta** do projeto.
