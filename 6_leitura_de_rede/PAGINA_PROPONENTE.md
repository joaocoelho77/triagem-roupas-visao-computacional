# Prova visual: transformar a palavra da loja em evidência

**Página escrita para a lavanderia parceira** · projeto extensionista CDIA/PUC-SP, 2026.2
**Frente A — câmera cenital sobre a bancada de triagem**

> **Aviso de honestidade, antes de tudo.** Os números de rede e de histórico desta página vêm de
> **dados simulados** (um rol fictício, código 1001, e um cliente identificado apenas por um código
> pseudônimo, `CLI-A`). Eles mostram **como o método funciona**, não o desempenho em campo. O número
> que vale é o medido contra a régua no conjunto próprio da equipe — e esse conjunto **ainda não foi
> gravado**. Em nenhum momento declaramos meta atingida.

---

## 1. Em uma frase

Hoje, quando há uma avaria ou uma peça faltando, a conversa é **a sua palavra contra a do cliente**.
Com a câmera que já está na bancada, cada peça passa a ter **foto, medida em milímetros e um registro
que ninguém consegue alterar depois** — e a conversa deixa de ser sobre confiança e passa a ser sobre
o que está na tela.

Você não precisa comprar câmera nova. A câmera de CFTV que já existe passa a ser usada também como
sensor de processo.

---

## 2. O que muda, em três provas

| | hoje | com a prova visual |
|---|---|---|
| **A peça** | "essa camisa estava assim quando chegou" | uma **foto da peça** tirada no momento da triagem, com a hora |
| **A avaria** | "é um rasgo grande" | a avaria medida em **milímetros** (ex.: 32,0 × 12,2 mm), no mesmo padrão para todo mundo |
| **O registro** | anotação em papel, sem rastro | um **código de integridade** (hash) que muda se qualquer dado for alterado depois |

O terceiro item é o que sustenta os outros dois. Sem ele, a foto pode ser trocada e a medida pode ser
editada. Com ele, qualquer alteração posterior é detectável — **a evidência é conferível por quem
recebe, sem precisar acreditar em quem enviou.**

---

## 3. Como isso muda uma conversa (exemplo ilustrativo, sem dados reais)

**Sem a prova visual**

> — Chegou uma camisa com um rasgo grande na manga.
> — Não estava assim quando saiu daqui.

**Com a prova visual**

> — Rol 1001, peça 05. Foto da entrada às 14h32. Rasgo medido: 8,5 mm na manga esquerda.
> A peça voltou 14 dias depois com 9,2 mm no mesmo lugar — cresceu 0,7 mm, dentro do desgaste de uso.
> A peça 03 voltou com 6,4 mm onde tinha 3,0 mm: **isso não é desgaste, é dano novo.**
> O registro está assinado pelo código de integridade — pode conferir.

A diferença não é a máquina: é que a segunda conversa tem **data, medida e um lugar exato na peça**.

---

## 4. O que já está pronto

- **A leitura automática das peças**: o módulo conta as peças que passam na bancada e identifica o
  gesto de inspeção (o momento em que a peça é mostrada à câmera).
- **A medida da avaria em milímetros**: com um gabarito de papel impresso (uma folha A4 com marcadores),
  o sistema corrige a distorção da imagem e mede a avaria em milímetros, não em pixels.
- **A foto por peça e o código de integridade**: cada peça do relatório carrega a imagem do quadro e um
  hash que muda se o dado for alterado.
- **A conferência de entrada × saída**: o sistema aponta, peça por peça, o que foi triado e o que
  chegou à embalagem — inclusive quando **a etiqueta está certa mas a peça é outra**, que é o erro que
  a contagem sozinha nunca pega.
- **O histórico por peça entre visitas**: quando a mesma peça volta, o sistema compara **a mesma avaria
  em duas datas** e separa o que é desgaste natural de uso do que é dano novo.
- **O arquivo de saída em formato fixo**: um único arquivo por rol, com todos esses dados, que pode ser
  conferido automaticamente (é o mesmo formato usado pela equipe da outra frente do projeto).

## 5. O que **NÃO** está pronto — e precisa ser dito

- **Não existe ainda o conjunto próprio gravado e medido com a régua.** Sem ele, não há como afirmar
  qual é o erro real do sistema numa peça de verdade. Tudo o que temos hoje é de cena sintética.
- **A precisão atual não atinge a meta do projeto.** Na melhor bateria sintética medida, o erro médio
  do comprimento da avaria foi de **12,1 %**, e apenas **61,1 %** das medidas ficaram dentro de 10 % de
  erro. A meta combinada é erro ≤ 5 % e ≥ 80 % das medidas dentro de 10 %. **Ela não foi atingida.**
  E cena sintética **não é** resultado de campo.
- **Avaria pequena é o ponto fraco.** Abaixo de aproximadamente **4,8 mm** de largura, um pixel de borda
  já é uma fração grande da medida — o sistema deixa de ser confiável nessa faixa.
- **A leitura da etiqueta ainda é frágil.** Ler texto de etiqueta é difícil mesmo para os sistemas do
  estado da arte; é uma limitação conhecida, não um defeito de instalação.
- **A reidentificação da peça entre visitas é uma fase futura.** O histórico entre visitas depende de o
  sistema reconhecer que a peça que voltou é a mesma de antes. Quando isso falha, a peça fica **fora da
  comparação** — e é isso que o sistema reporta, em vez de chutar.
- **Os limites de "desgaste" × "dano" são provisórios.** A regra que separa um do outro foi testada
  apenas com dados simulados e **precisa ser calibrada com peças reais** antes de qualquer uso.
- **Nada disso foi validado com a sua operação.** Não houve teste na sua bancada, com a sua luz, com as
  suas peças, com o seu tempo de ciclo.

---

## 6. Os números que existem — e o que eles **não** valem

| experimento | o que mediu | resultado | vale como |
|---|---|---|---|
| kit da disciplina, cena sintética, semente 42 | erro do comprimento da avaria | **0,21 %** (pior caso 1,14 %) | prova de que o método funciona em condição ideal — **não** é o nosso resultado |
| nossa bancada completa, cena sintética, n = 108 | erro médio do comprimento | **12,1 %**; 61,1 % dentro de 10 % | desempenho em cena sintética — **não** é resultado de campo |
| pior resolução testada (860 mm) | erro médio | **17,8 %**; 50,0 % dentro de 10 % | mostra que a distância da câmera importa |
| conjunto próprio, medido com a régua | erro real | **não existe ainda** | é o número que vai valer |

Os dois primeiros são experimentos **diferentes** e não podem ser comparados entre si.

<sub>Rastreabilidade (para a equipe, não para a proponente): a linha de 12,1 % / 61,1 % vem de
`alunos/joao-pedro-coelho/resultados_rf3_real_FINAL.json`, n = 108, semente 7, sha256 `6e93b85e…`
(arquivo congelado, somente leitura). A linha de 0,21 % vem do kit da disciplina, cena sintética,
semente 42 — outro experimento.</sub>

---

## 7. O que a leitura de rede mostra (dados simulados)

Esta parte é a ponte com a disciplina de Redes Sociais e Marketing. São duas leituras do mesmo
processo, e as duas foram rodadas em **dados simulados**:

**A conferência como emparelhamento.** Imagine duas colunas: de um lado as peças que entraram na
triagem, do outro as peças que chegaram à embalagem. Ligamos cada peça da esquerda à peça da direita
que **é a mesma peça**. Fechar o rol é conseguir ligar todas, uma a uma.

Num teste com 12 peças:

| situação | ligações fechadas | o que o sistema aponta |
|---|---|---|
| tudo certo | **12 de 12** | nenhuma divergência |
| 1 peça faltando | **11 de 12** | peça triada que não chegou à embalagem |
| 1 peça a mais | **12 de 12**, mas sobra 1 na saída | peça embalada que nunca foi triada |
| **1 peça trocada** | **11 de 12** | a etiqueta confere, **mas o item é outro** |

A última linha é o argumento inteiro: **contar não prova identidade.** Numa contagem simples,
"12 entraram e 12 saíram" parece certo. O emparelhamento mostra que uma das 12 é a peça errada — e diz
qual.

**O histórico como linha do tempo.** Aqui o sistema segue a peça entre duas visitas. Numa simulação com
9 peças e 14 dias de intervalo:

- **2 peças** com desgaste de uso (a avaria cresceu devagar, no mesmo lugar);
- **3 peças** sem alteração relevante;
- **3 peças** com dano no processo — uma delas tinha **0 mm** na primeira visita e **4,5 mm** na segunda,
  ou seja, a avaria **nasceu** entre as duas datas;
- **1 peça** que não foi reconhecida como a mesma e ficou **fora da comparação**.

É essa separação que permite dizer, com data e lugar, o que é uso e o que é processo — em vez de
atribuir tudo ao cliente ou tudo à lavanderia.

---

## 8. Privacidade: o que **não** entra no sistema

- **Nenhum dado de cliente.** Nem nome, nem telefone, nem endereço. O rol é identificado só por um
  **código numérico**, e o cliente por um **código pseudônimo** (como `CLI-A`).
- **Nenhum rosto.** A câmera é cenital, apontada para a bancada; o enquadramento é de mãos e peça.
- **Nenhum dado de terceiros.** Sem crachá, sem uniforme, sem logo de outra empresa.
- **O registro é conferível, não é público.** O código de integridade prova que o dado não mudou; ele
  não expõe o conteúdo a quem não tem o arquivo.

---

## 9. Próximos passos, do lado da equipe

1. **Gravar o conjunto próprio** (3 róis, 30–45 peças) e medir as avarias **com a régua** — é o que
   transforma os números acima em resultado de verdade. Depende de agenda da equipe.
2. **Calibrar os limites de desgaste × dano** com peças reais.
3. **Testar na operação real** da lavanderia, com a luz e o tempo de ciclo de vocês, quando a
   coordenação do curso autorizar a visita.
4. **Medir a latência** (quanto tempo o sistema leva por peça) e o comportamento em **operação
   degradada** (câmera fora do ar, rede caindo) — para que a bancada nunca pare por causa do sistema.

---

## 10. Como conferir o que está nesta página

```bash
cd "."
bash 6_leitura_de_rede/rodar_tudo.sh ; echo "EXIT=$?"
```

Roda os quatro scripts da leitura de rede e grava o log em
`6_leitura_de_rede/evidencias/RESUMO_EXECUCAO.log`. Os arquivos ficam em:

- `6_leitura_de_rede/figuras/fig4_duas_leituras_de_rede.png` — as duas leituras de rede;
- `6_leitura_de_rede/figuras/fig_emparelhamento_divergencia.png` — o rol fechando e o rol com a peça trocada;
- `6_leitura_de_rede/figuras/fig_temporal_avarias.png` — a mesma avaria em duas datas;
- `6_leitura_de_rede/resultados/grafo_bipartido.json` e `grafo_temporal.json` — os números em forma de dado.

**Todos os dados desta página e dessas figuras são simulados.** Nenhuma meta é declarada atingida.
