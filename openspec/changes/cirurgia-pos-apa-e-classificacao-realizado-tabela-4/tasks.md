# Tasks

## 1. Backend — Cirurgias Pós-APA (AGHU) e Classificação `Procedimento já realizado`

- [x] 1.1 Atualizar `src/routers/navegacao.py` para adicionar a classificação manual `PROCEDIMENTO_JA_REALIZADO` (`Procedimento já realizado`, `requer_acao = False`) em `CLASSIFICACOES_POR_TABELA["T4"]`, mantendo compatibilidade automática com `_classificacao_compativel_com_evento`, limpeza de classificações superadas por novo evento EPO/APA e registro no `Histórico` (`EXECUCAO` / `CANCELAMENTO_EXECUCAO`)
- [x] 1.2 Implementar em `src/routers/navegacao.py` a leitura somente leitura das cirurgias pós-APA (`agh.mbc_cirurgias`, `agh.mbc_proc_esp_por_cirurgias`, `agh.mbc_procedimento_cirurgicos`) com `DISTINCT ON (c.seq)`, mapeamento de status (`RZDA`, `AGND`, `PREP`, `CHAM`, `TRAN`, `CANC`) e filtro temporal `dt_cirurgia >= dt_apa`, anexando `cirurgias_pos_apa` em cada item de `tabela_4` e validando a compilação Python (`py_compile`)

## 2. Frontend — Coluna, Filtro, Nova Subtabela, Excel e Histórico

- [x] 2.1 Atualizar `frontend/src/views/NavegacaoLec.vue` para exibir na `Tabela 4` a coluna **`Cirurgia pós-APA (AGHU)`** (indicando se há com data, ID/nome do procedimento e status colorido, ou se não há) e o filtro **`Cirurgia pós-APA (AGHU)`** com todas as opções de presença e status
- [x] 2.2 Atualizar `frontend/src/views/NavegacaoLec.vue` e `frontend/src/views/Historico.vue` para adicionar a classificação manual **`Procedimento já realizado`** e sua subtabela na `Tabela 4` (com confirmação, reversão para a `Lista Principal` e opção de filtro/rótulo `NAV_PROCEDIMENTO_JA_REALIZADO` no `Histórico`)
- [x] 2.3 Atualizar a exportação Excel (`.xlsx`) da `Tabela 4` em `frontend/src/views/NavegacaoLec.vue` para incluir as colunas de cirurgia pós-APA (com mesclagem vertical de `max(1, exames, consultas_preop, cirurgias)` linhas), a aba `Procedimento já realizado` e o resumo do novo filtro na Linha 1, validando o build (`npm run build`)

## 3. Deploy e Verificação em Produção (VM)

- [x] 3.1 Implantar backend e frontend na VM (`10.34.0.202`), reiniciar `sistemalec.service` e validar via `/api/navegacao/paineis?refresh=true` o retorno de `cirurgias_pos_apa` na `Tabela 4` (incluindo checagem de que nenhuma cirurgia possui data `< data_consulta` da APA)
