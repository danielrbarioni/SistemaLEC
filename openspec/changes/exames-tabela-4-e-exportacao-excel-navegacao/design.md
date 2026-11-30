# Design

## Context

Veja `proposal.md` para a motivação e o escopo funcional. Atualmente, em `src/routers/navegacao.py`, a `Tabela 2` busca exames em `agh.ael_item_solicitacao_exames` e consultas pré-operatórias em `agh.aac_consultas` dentro da janela geral de meses (`janela_meses`), enquanto a `Tabela 4` possuía apenas uma lista separada `grades_pos_apa`.

Com a definição da Gestão LEC:
1. Os exames e consultas pré-operatórias monitorados após a APA na **`Tabela 4 - APA realizada`** são exatamente os mesmos grupos de exames (`grupos_exames`) e grades de consultas pré-operatórias (`grades_preop`) da **`Tabela 2 - Consulta EPO realizada`**.
2. Tanto na `Tabela 2` quanto na `Tabela 4`, um exame ou consulta pré-operatória só pertence àquela etapa se tiver sido solicitado/programado/agendado **para o mesmo dia ou dia posterior** ao da referida consulta (`dt_exame_ou_preop.date() >= dt_consulta_epo_ou_apa.date()`).
3. As tabelas precisam de exportação para Excel (`.xlsx`) via `xlsx-js-style` (biblioteca já instalada e utilizada em `Historico.vue`), preservando os filtros ativos, separando subtabelas em abas distintas e mesclando verticalmente as células dos dados comuns do paciente quando houver múltiplos exames e/ou consultas pré-operatórias nas Tabelas `2` e `4`.

## Goals / Non-Goals

**Goals:**
- Unificar o enriquecimento de `exames_solicitados` e `consultas_preop` para os pacientes da `Tabela 2` e da `Tabela 4` em `src/routers/navegacao.py`, filtrando cada exame e consulta pré-op para `data_evento.date() >= data_consulta_estagio.date()`.
- Atualizar o modal `⚙️ Consultas e Exames monitorados` para 4 categorias em layout `2x2` sem rolagem (`1. Grades de Enfermagem (EPO)`, `2. Grupos e Exames Pré-Operatórios`, `3. Grades de Consultas Pré-Operatórias`, `4. Grades da Avaliação Pré-Anestésica (APA)`), com legendas precisas sobre quais estágios/tabelas cada categoria alimenta.
- Implementar a exportação para Excel (`.xlsx`) em `frontend/src/views/NavegacaoLec.vue` com:
  - 1ª linha contendo Estágio/Tabela (e Subtabela nas tabelas `1.2`, `2`, `3.2` e `4`), data/hora da exportação e intervalo de data dos dados;
  - 1 aba para `Tabela 1.1` e `Tabela 3.1`, e 4 abas para `Tabela 1.2`, `Tabela 2`, `Tabela 3.2` e `Tabela 4` (`Lista Principal`, `Subtabela Ação - Pendentes`, `Subtabela Ação - Solicitadas` e `Sem seguimento cirúrgico`), aplicando os filtros ativos da tela em todas as abas;
  - Mesclagem vertical (`!merges`) das colunas do paciente nas Tabelas `2` e `4` ao longo das `N = max(1, len(exames_solicitados), len(consultas_preop))` linhas daquele paciente, sem incluir a coluna de `Classificação / Ação`.

**Non-Goals:**
- Não alterar a regra de transição entre os macroestágios EPO e APA (`dt_apa.date() >= dt_epo.date()`).

## Decisions

### 1. Regras da Exibição de Exames Pré-Op e Consultas Pré-Op nas Tabelas 2 e 4
- **Decisão**:
  - **Na `Tabela 2 - Consulta EPO realizada`**:
    - Mantém-se o comportamento atual: busca o exame mais recente por `(pac_codigo, sigla)` e a consulta pré-operatória mais recente por `(pac_codigo, sigla)` dentro do intervalo de dados buscado (`janela_meses`).
  - **Na `Tabela 4 - APA realizada`**:
    - Utilizam-se os mesmos grupos de exames (`grupos_exames`) e as mesmas grades de consultas pré-operatórias (`grades_preop`) configurados para a `Tabela 2`, porém exibindo apenas os exames e consultas pré-operatórias cuja data seja **maior ou igual à data da consulta APA** (`dt_evento.date() >= dt_apa.date()`).
    - Como `DISTINCT ON (pac_codigo, sigla) ... ORDER BY ... data DESC` já retorna o registro mais recente de cada exame/consulta pré-op para o paciente, qualquer exame ou consulta pré-op solicitado no dia da APA ou após a APA será necessariamente o mais recente daquela sigla; assim, podemos consultar `pac_codigos_2_e_4` de forma unificada no AGHU e, ao popular a `Tabela 4`, filtrar `item_data[:10] >= item_apa["data_consulta"][:10]`.

### 2. Arquitetura da Planilha Excel (`.xlsx`) nas Tabelas `2` e `4` (Multi-linhas e Células Mescladas)
- **Decisão**:
  - **Colunas nas Tabelas `1.1`, `1.2`, `3.1` e `3.2` (5 colunas)**:
    - `A`: `PRONTUÁRIO`
    - `B`: `NOME DO PACIENTE`
    - `C`: `GRADE DA CONSULTA EPO` (ou `GRADE DA APA`)
    - `D`: `DATA DA CONSULTA EPO` (ou `DATA DA APA`)
    - `E`: `STATUS DA CONSULTA EPO` (ou `STATUS DA APA`)
  - **Colunas nas Tabelas `2` e `4` (12 colunas)**:
    - **Dados comuns do paciente (mesclados verticalmente nas `N` linhas do paciente)**:
      - `A`: `PRONTUÁRIO`
      - `B`: `NOME DO PACIENTE`
      - `C`: `GRADE DA CONSULTA EPO` (na Tabela 2) / `GRADE DA APA` (na Tabela 4)
      - `D`: `DATA DA CONSULTA EPO` (na Tabela 2) / `DATA DA APA` (na Tabela 4)
      - `E`: `STATUS DA CONSULTA EPO` (na Tabela 2) / `STATUS DA APA` (na Tabela 4)
    - **Dados dos Exames Pré-Operatórios Solicitados (1 exame por linha, linhas `0` a `len(exames)-1`)**:
      - `F`: `GRUPO DO EXAME PRÉ-OP.`
      - `G`: `SIGLA DO EXAME PRÉ-OP.`
      - `H`: `NOME DO EXAME PRÉ-OP.`
      - `I`: `DATA DO EXAME PRÉ-OP.`
      - `J`: `STATUS DO EXAME PRÉ-OP.`
    - **Dados das Consultas Pré-Operatórias (1 consulta por linha, linhas `0` a `len(consultas_preop)-1`, ficando vazias nas linhas excedentes)**:
      - `K`: `GRADE DA CONSULTA PRÉ-OP.` (`SIGLA — NOME`)
      - `L`: `DATA DA CONSULTA PRÉ-OP.`
      - `M`: `STATUS DA CONSULTA PRÉ-OP.`
  - **Preenchimento Subjacente + `!merges`**:
    - Nas `N` linhas de um mesmo paciente, repetimos os valores das colunas `A..E` em todas as `N` linhas subjacentes e adicionamos os objetos de merge `{ s: { r: r_ini, c: col }, e: { r: r_fim, c: col } }` para `col in 0..4`. Dessa forma, a planilha exibe visualmente o bloco do paciente mesclado nas `N` linhas e continua permitindo que o usuário filtre qualquer coluna de status de exame ou de consulta pré-operatória no Excel sem perder a referência do paciente na linha filtrada!

## Risks / Trade-offs

- **[Risk] Limite de 31 caracteres no nome de abas do Excel** → **Mitigação**: Definir nomes curtos e claros para as abas (máximo de 31 caracteres, ex.: `1. Lista Principal`, `2. Reagendar EPO (Pendentes)`, `3. Reagendar EPO (Solicitadas)`, `4. Sem Seguimento`), enquanto a **Linha 1 (`A1`)** de cada aba traz o título completo detalhado (`Tabela + Subtabela + Data/Hora da Exportação + Intervalo de Dados`).
