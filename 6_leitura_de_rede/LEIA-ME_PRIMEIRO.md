# Leitura de rede e de marketing (critério 7)

Os dois grafos da seção 7 do relatório, em `networkx`, com **dados simulados** (rol 1001 fictício, cliente
pseudônimo `CLI-A`, semente 42).

- **Grafo bipartido da conferência** (`grafo_bipartido.py`): peças da entrada de um lado, peças conferidas na
  embalagem do outro. Fechar o rol é achar o emparelhamento perfeito. Quatro casos: sem divergência, peça
  faltando, peça a mais e peça trocada. Dois algoritmos (`maximum_matching` e `hopcroft_karp_matching`)
  concordam nos quatro.
- **Grafo temporal por peça** (`grafo_temporal.py`): cliente → rol → peça → avaria, com datas, simulando duas
  visitas.

## Como rodar

```bash
pip install networkx matplotlib
bash rodar_tudo.sh        # ou: python3 grafo_bipartido.py && python3 grafo_temporal.py
```

Saídas: `figuras/` (os desenhos do relatório), `resultados/*.json` (os números) e `evidencias/*.log`
(comando e exit code de cada execução).

## Cuidados de leitura (os mesmos da Semana 7 da disciplina)

- O grafo é simples: cada par entrada–saída é **uma** aresta, nunca repetida.
- A semente é fixa (42) e declarada, então o resultado se repete.
- A posição dos vértices no desenho não significa importância: quem decide o rol é o emparelhamento, não o
  desenho.
- Os números são de dados simulados e não são resultado de campo.
