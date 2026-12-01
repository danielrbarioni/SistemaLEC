# Proposal

## Why

Na **`Tabela 4 - APA realizada`** do menu **`Jornada Pré-operatória`**, a equipe da Gestão LEC precisa saber rapidamente quais pacientes com Avaliação Pré-Anestésica concluída já possuem cirurgia agendada, em preparo, realizada ou cancelada no AGHU em data posterior à APA, bem como registrar manualmente quando o procedimento cirúrgico daquele paciente já foi realizado — segregando esses casos da `Lista Principal` sem perder a capacidade de reversão e garantindo que um eventual novo ciclo cirúrgico (nova consulta EPO ou nova APA) reinicie a posição do paciente automaticamente sem exibir cirurgias antigas anteriores ao novo evento.

## What Changes

- **Coluna indicativa de Cirurgia pós-APA (AGHU) na `Tabela 4 - APA realizada`**:
  - Leitura direta (somente leitura) nas tabelas cirúrgicas do AGHU (`agh.mbc_cirurgias`, `agh.mbc_proc_esp_por_cirurgias` e `agh.mbc_procedimento_cirurgicos`) para os pacientes da `Tabela 4`, considerando apenas cirurgias com data **igual ou posterior à data da consulta APA** (`c.data::date >= dt_apa.date()`).
  - Exibição clara indicando se **há** (mostrando data, ID/nome do procedimento cirúrgico e status da cirurgia no AGHU: `Realizada`, `Agendada`, `Em Preparo`, `Chamada`, `Em Transoperatório` ou `Cancelada`) ou se **não há** cirurgia registrada após a APA.
  - Adição de filtro dedicado **`Cirurgia pós-APA (AGHU)`** na `Tabela 4` contemplando todas as possibilidades: se há ou não cirurgia após a APA e cada status possível (`Realizada`, `Agendada`, `Em Preparo`, `Chamada`, `Em Transoperatório`, `Cancelada`).
  - Inclusão das informações de cirurgia pós-APA e do respectivo filtro ativo também na exportação para Excel (`.xlsx`) da `Tabela 4`.
- **Nova classificação manual e subtabela `'Procedimento já realizado'` na `Tabela 4`**:
  - Adição da classificação manual **`Procedimento já realizado`** (`PROCEDIMENTO_JA_REALIZADO`) como 3ª opção de classificação na `Tabela 4` (além de `Paciente pronto no Sistema LEC` e `Sem seguimento cirúrgico`), exigindo confirmação do usuário e **nunca aplicada automaticamente** a partir da coluna do AGHU.
  - Criação da nova subtabela **`Subtabela: Procedimento já realizado`** na `Tabela 4` (ação direta, sem geração de alerta vermelho), com possibilidade de reverter/desfazer a classificação para retornar o paciente à `Lista Principal`.
  - Inclusão da aba **`Procedimento já realizado`** na exportação Excel (`.xlsx`) da `Tabela 4` e rastreamento completo no menu **`Histórico`** (`Origem / Menu = Jornada Pré-operatória`, `Ação = Procedimento já realizado`, `Tipo de Evento = Execução` ao classificar e `Cancelamento` ao desfazer).
- **Relocalização automática em novo evento no AGHU (nova EPO ou nova APA)**:
  - Garantia de que, caso o paciente tenha uma nova consulta EPO ou nova consulta APA após a APA de referência, ele seja automaticamente relocalizado na tabela correspondente ao novo evento, tendo a classificação `Procedimento já realizado` do ciclo anterior superada/removida e não exibindo mais cirurgias cuja data seja anterior à data da nova APA.

## Capabilities

### New Capabilities
- `tabela-4-cirurgia-pos-apa-e-procedimento-realizado`: Monitoramento de cirurgias pós-APA no AGHU com filtro por presença e status, classificação manual e subtabela `Procedimento já realizado` (com reversão, histórico e exportação Excel) e renovação automática de ciclo diante de novas consultas EPO/APA.

### Modified Capabilities
<!-- Nenhuma spec arquivada em openspec/specs/ é alterada diretamente -->

## Impact

- **Backend (`src/routers/navegacao.py`)**:
  - Nova consulta somente leitura ao AGHU (`agh.mbc_cirurgias`, `agh.mbc_proc_esp_por_cirurgias`, `agh.mbc_procedimento_cirurgicos`) para enriquecer cada item de `tabela_4` com `cirurgias_pos_apa` filtradas estritamente por `dt_cirurgia > dt_apa`.
  - Adição da classificação `PROCEDIMENTO_JA_REALIZADO` em `CLASSIFICACOES_POR_TABELA["T4"]` (`requer_acao = False`), totalmente integrada ao vínculo por evento de referência (`_classificacao_compativel_com_evento`), limpeza automática de classificações superadas e registro no `Histórico`.
- **Frontend (`frontend/src/views/NavegacaoLec.vue` e `frontend/src/views/Historico.vue`)**:
  - Nova coluna e novo filtro **`Cirurgia pós-APA (AGHU)`** na `Tabela 4`, nova subtabela **`Procedimento já realizado`** (grade de 4 subtabelas na `Tabela 4`), botão de classificação manual e reversão com modal de confirmação.
  - Atualização da exportação Excel (`.xlsx`) da `Tabela 4` (colunas de cirurgia pós-APA, aba `Procedimento já realizado` e inclusão do novo filtro na Linha 1).
  - Atualização de `Historico.vue` com o rótulo, badge e opção de filtro `Procedimento já realizado` (`NAV_PROCEDIMENTO_JA_REALIZADO`).
