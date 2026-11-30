# Proposal

## Why

Em alinhamento com a equipe da Gestão LEC, definiu-se que a **`Tabela 4 - APA realizada`** deve monitorar exatamente os mesmos **Grupos/Exames Pré-Operatórios** e **Grades de Consultas Pré-Operatórias** monitorados na **`Tabela 2 - Consulta EPO realizada`**, mantendo na `Tabela 2` a exibição de todos os exames e consultas pré-operatórias dentro do intervalo de dados buscado (`janela_meses`) e exibindo na `Tabela 4` apenas os novos exames e consultas pré-operatórias solicitados/agendados **no dia da APA ou após a APA** (`dt_evento.date() >= dt_apa.date()`). Além disso, a gestão operacional precisa exportar os dados filtrados de cada tabela da Navegação para planilhas Excel (`.xlsx`), organizando as subtabelas em abas separadas e estruturando os múltiplos exames e consultas pré-operatórias por paciente em linhas com células mescladas para os dados comuns do paciente e colunas filtráveis para os status de exames e consultas.

## What Changes

- **Unificação de Exames e Consultas Pré-Operatórias entre a `Tabela 2` e a `Tabela 4` ("Regras da exibição de exames pré-op. e consultas pré-op.")**:
  - Tanto na **`Tabela 2 - Consulta EPO realizada`** quanto na **`Tabela 4 - APA realizada`**, serão exibidas as colunas **`Exames Pré-Operatórios Solicitados`** e **`Consultas Pré-Operatórias`**:
    - Na **`Tabela 2 - Consulta EPO realizada`**: mantém-se a exibição de todos os exames e consultas pré-operatórias dentro do intervalo de dados buscados (`janela_meses`).
    - Na **`Tabela 4 - APA realizada`**: exibem-se apenas os novos exames e consultas pré-operatórias solicitados/agendados **no mesmo dia ou em dia posterior** à data da consulta APA (`dt_evento.date() >= dt_apa.date()`).
  - A `Tabela 4` passa a contar com os mesmos 4 filtros de Exames e Consultas Pré-Op da `Tabela 2` (`Filtrar por Grupo ou Exame Solicitado`, `Situação dos Exames Pré-Op`, `Situação das Consultas Pré-Op` e `Grades de Consulta Pré-Op`).
- **Reestruturação do Modal `⚙️ Consultas e Exames monitorados` em 4 categorias**:
  - Remoção da categoria `5. Grades de Consultas Solicitadas pela APA` (`grades_pos_apa`).
  - As 4 categorias passam a ser exibidas em 2 linhas de 2 retângulos clicáveis (sem barra de rolagem), com títulos e legendas atualizados:
    1. **`1. Grades de Enfermagem (EPO)`** — Legenda: `Consultas EPO (Estágios 1 e 2 — Tabelas 1.1, 1.2 e 2)`
    2. **`2. Grupos e Exames Pré-Operatórios`** — Legenda: `Exames monitorados nos Estágios 2 e 4 (Tabelas 2 e 4)`
    3. **`3. Grades de Consultas Pré-Operatórias`** — Legenda: `Consultas pré-op. monitoradas nos Estágios 2 e 4 (Tabelas 2 e 4)`
    4. **`4. Grades da Avaliação Pré-Anestésica (APA)`** — Legenda: `Consultas APA (Estágios 3 e 4 — Tabelas 3.1, 3.2 e 4)`
- **Exportação para Excel (`.xlsx`) nas 6 Tabelas da Navegação**:
  - Botão **`Exportar Tabela (.xlsx)`** respeitando integralmente os filtros modificáveis aplicados na tela.
  - **Cabeçalho da 1ª linha de cada aba**: indica o nome do Estágio/Tabela (e a Subtabela correspondente, quando houver), a data/hora da exportação e o intervalo de data dos dados.
  - **Abas por Subtabela**:
    - Para tabelas sem subtabelas (`Tabela 1.1` e `Tabela 3.1`): 1 aba com os registros filtrados.
    - Para tabelas com subtabelas (`Tabela 1.2`, `Tabela 2`, `Tabela 3.2` e `Tabela 4`): múltiplas abas no mesmo arquivo Excel, sendo uma aba para a **`Lista Principal`** e uma aba para cada **Subtabela / Subdivisão** (ex.: `Reagendar EPO - Pendentes`, `Reagendar EPO - Solicitadas`, `Sem seguimento cirúrgico`), mantendo os filtros aplicados na tela.
  - **Exclusão da coluna `Classificação / Ação`** na planilha exportada (pois a classificação já é indicada pela própria aba em que o paciente se encontra).
  - **Estrutura Multi-linhas com Mesclagem (`Merge`) para Exames e Consultas Pré-Op nas Tabelas `2` e `4`**:
    - Para cada paciente nas Tabelas `2` e `4`, são geradas `N = max(1, qtd_exames, qtd_consultas_preop)` linhas:
      - As colunas comuns do paciente (`Prontuário`, `Nome do Paciente`, `Grade da Consulta EPO/APA`, `Data da Consulta EPO/APA`, `Status da Consulta EPO/APA`) ficam **mescladas verticalmente nas `N` linhas** daquele paciente.
      - As colunas de **Exames Pré-Operatórios** (`Grupo do Exame`, `Sigla do Exame`, `Nome do Exame`, `Data do Exame`, `Status do Exame`) preenchem de `1` até `qtd_exames` linhas.
      - As colunas de **Consultas Pré-Operatórias** (`Grade da Consulta Pré-Op`, `Data da Consulta Pré-Op`, `Status da Consulta Pré-Op`) preenchem de `1` até `qtd_consultas_preop` linhas (ficando as demais linhas do paciente em branco nessas colunas quando `qtd_exames > qtd_consultas_preop`, ou vice-versa), com autofiltro habilitado em todas as colunas.

## Capabilities

### New Capabilities
- `navegacao-jornada-cirurgica-aghu`: Monitoramento unificado de exames e consultas pré-operatórias nas Tabelas 2 e 4 (filtrados para o mesmo dia ou dia posterior à consulta EPO/APA), simplificação do modal `Consultas e Exames monitorados` para 4 categorias e exportação para Excel (`.xlsx`) com abas por subtabela e mesclagem multi-linhas de exames/consultas pré-op.

### Modified Capabilities
<!-- Nenhuma spec arquivada em openspec/specs/ é alterada diretamente -->

## Impact

- **Backend (`src/routers/navegacao.py`)**:
  - Aplicação do filtro temporal `>= dt_consulta_ref.date()` para exames e consultas pré-operatórias tanto na `Tabela 2` (referência: data da Consulta EPO) quanto na `Tabela 4` (referência: data da APA).
  - Enriquecimento da `Tabela 4` com `exames_solicitados` e `consultas_preop` utilizando os mesmos grupos de exames (`grupos_exames`) e grades de consultas pré-operatórias (`grades_preop`).
- **Frontend (`frontend/src/views/NavegacaoLec.vue`)**:
  - Exibição das colunas `Exames Pré-Operatórios Solicitados` e `Consultas Pré-Operatórias` e dos 4 filtros correspondentes também na `Tabela 4`.
  - Atualização do modal `⚙️ Consultas e Exames monitorados` para 4 cartões em 2 linhas (`2x2`) com as novas nomenclaturas e legendas.
  - Implementação da função de exportação para Excel (`xlsx-js-style`) com suporte a múltiplas abas por subtabela, linha 1 de metadados, autofiltro e mesclagem vertical (`!merges`) nas Tabelas `2` e `4`.
