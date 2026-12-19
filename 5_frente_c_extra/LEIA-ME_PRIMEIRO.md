# Frente C — tela de embalagem (opcional, +5)

Extra previsto no enunciado (seção 7.3 e quadro de critérios: "+5, OPCIONAL"). É uma tela para o momento
da **embalagem**: o funcionário informa o código do rol (RF9), a tela mostra as peças que entraram e confere
peça a peça na saída (RF10). Se faltar ou sobrar peça, ela **bloqueia o fechamento** e registra a ocorrência
como um evento novo, sem apagar o anterior (RF11).

- **Testes:** `python -m unittest testes_conferencia` → 13 testes, OK no projeto completo (casos: tudo certo, falta peça, peça a mais). Rodando só dentro do zip, 1 teste é pulado porque lê a saída real em `Projeto_CFTV_Lavanderia/saidas/`.
- **Saídas:** `saidas/rol_9001_*.json` (os 4 casos), aprovadas no `kit/validar.py`.
- **A tela:** `app.py` (Streamlit, com um modo alternativo só com a biblioteca padrão). Ela procura a saída da
  Frente A no caminho do projeto completo (`Projeto_CFTV_Lavanderia/saidas/rol_9001.json`).
- **Limitação:** demonstrada no rol de exemplo 9001, não numa bancada real.
