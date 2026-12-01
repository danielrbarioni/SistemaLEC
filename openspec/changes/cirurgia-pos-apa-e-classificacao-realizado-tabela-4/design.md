# Design

## Context

Veja `proposal.md` para a motivação e escopo funcional. No AGHU (leitura somente leitura em PostgreSQL), os agendamentos e realizações cirúrgicas ficam em `agh.mbc_cirurgias`, vinculados aos procedimentos cirúrgicos em `agh.mbc_proc_esp_por_cirurgias` e `agh.mbc_procedimento_cirurgicos`.

Uma inspeção somente leitura na base real do AGHU confirmou:
- Colunas relevantes de `agh.mbc_cirurgias`: `seq`, `pac_codigo`, `data`, `dthr_inicio_cirg`, `dthr_prev_inicio`, `situacao`.
- Valores reais distintos de `mbc_cirurgias.situacao` nos últimos 18 meses:
  - `RZDA` → **Realizada**
  - `AGND` → **Agendada**
  - `PREP` → **Em Preparo**
  - `CHAM` → **Chamada**
  - `TRAN` → **Em Transoperatório**
  - `CANC` → **Cancelada**
- Em `mbc_proc_esp_por_cirurgias`, uma mesma cirurgia (`crg_seq`) pode conter múltiplas linhas por `ind_resp_proc` (`DESC` = descrição cirúrgica, `NOTA` = nota de sala, `AGND` = agendamento) e `ind_principal` (`S` / `N`).

## Goals / Non-Goals

**Goals:**
- Enriquecer cada paciente da `Tabela 4 - APA realizada` em `src/routers/navegacao.py` com a lista `cirurgias_pos_apa` contendo todas as cirurgias do paciente em `agh.mbc_cirurgias` com `c.data::date >= dt_apa.date()`, ordenadas da mais recente para a mais antiga, selecionando via `DISTINCT ON (c.seq)` o procedimento principal mais autoritativo (`DESC` > `NOTA` > `AGND`, `ind_principal = 'S'` > `'N'`, `ppc.situacao = 'A'`).
- Adicionar a classificação manual `PROCEDIMENTO_JA_REALIZADO` (`Procedimento já realizado`, `requer_acao = False`) na `Tabela 4`, com nova subtabela, confirmação, reversão, rastreamento no `Histórico` e aba própria na exportação Excel (`.xlsx`).
- Garantir que o mecanismo de compatibilidade de evento (`_classificacao_compativel_com_evento`) e o filtro temporal `c.data::date >= dt_apa.date()` assegurem relocalização automática e ocultação de cirurgias anteriores quando houver nova consulta EPO ou nova APA.

**Non-Goals:**
- Não mover automaticamente pacientes para a subtabela `Procedimento já realizado` a partir da coluna do AGHU (classificação estritamente manual).
- Não escrever ou alterar qualquer dado no banco AGHU (PostgreSQL estritamente somente leitura).

## Decisions

### 1. Consulta AGHU para Cirurgias pós-APA (`agh.mbc_cirurgias`)
- **Decisão**: Executar uma única query em lote para `pac_codigos_4 = list({item["pac_codigo"] for item in tabela_4})` usando `DISTINCT ON (c.seq)` para retornar exatamente 1 registro por cirurgia (`crg_seq`) com seu procedimento principal (`pci.seq` e `pci.descricao`) priorizando `DESC` → `NOTA` → `AGND` e `ind_principal = 'S'`, dentro da janela de `janela_meses` (com margem de segurança para cirurgias agendadas no futuro, ou seja, apenas `c.data >= CURRENT_DATE - (:meses * INTERVAL '1 month')`, sem limite superior de data!).
- **Filtro temporal (`>= data da APA`)**: Ao anexar a cada paciente da `Tabela 4`, filtrar `dt_cirg_date >= dt_apa_date` (`YYYY-MM-DD`), garantindo que:
  1. Apenas cirurgias no **mesmo dia ou em data posterior** à data da APA apareçam na coluna.
  2. Caso o paciente realize uma nova consulta APA posteriormente, qualquer cirurgia com data anterior à nova APA deixa automaticamente de aparecer.
- **Mapeamento de Status (`_mapear_status_cirurgia`)**:
  - `RZDA`: `Realizada` (cor `verde`)
  - `AGND`: `Agendada` (cor `azul`)
  - `PREP`: `Em Preparo` (cor `amarelo`)
  - `CHAM`: `Chamada` (cor `roxo`)
  - `TRAN`: `Em Transoperatório` (cor `teal`)
  - `CANC`: `Cancelada` (cor `vermelho`)
  - Qualquer outro código futuro no AGHU: exibe o próprio código em cinza (fallback seguro).

### 2. Classificação Manual `'Procedimento já realizado'` e Subtabela na `Tabela 4`
- **Decisão**:
  - Em `CLASSIFICACOES_POR_TABELA["T4"]`, adicionar:
    ```python
    "PROCEDIMENTO_JA_REALIZADO": {"label": "Procedimento já realizado", "requer_acao": False}
    ```
  - Como `requer_acao` é `False`:
    - Não gera alerta numérico vermelho na aba `Tabela 4` nem no menu lateral `Jornada Pré-operatória`.
    - Não possui subdivisão Pendentes/Solicitadas (igual à subtabela `Sem seguimento cirúrgico`).
    - Ao classificar: registra no `Histórico` com `tipo = "NAV_PROCEDIMENTO_JA_REALIZADO"`, `origem_menu = "Jornada Pré-operatória"`, `evento_tipo = "EXECUCAO"`, `status = "CONCLUIDO"`.
    - Ao desfazer: registra no `Histórico` com `evento_tipo = "CANCELAMENTO_EXECUCAO"` (exibido como `Cancelamento`), `status = "CANCELADO"` e remove a classificação do SQLite, retornando o paciente à `Lista Principal`.
  - Na barra de subtabelas da `Tabela 4`, ajustar o grid de subtabelas para `sm:grid-cols-2 lg:grid-cols-4` quando houver 4 subtabelas (`Lista Principal`, `Paciente pronto no Sistema LEC`, `Procedimento já realizado` e `Sem seguimento cirúrgico`), mantendo `sm:grid-cols-3` nas demais tabelas (`1.2`, `2` e `3.2`).
  - Na relocalização automática por novo evento no AGHU:
    - O loop principal de `obter_paineis_navegacao` já vincula cada classificação de `T4` ao `(numero_consulta_ref, data_consulta_ref)` da APA via `_classificacao_compativel_com_evento` e exclui automaticamente da tabela `navegacao_classificacoes` qualquer classificação superada por uma nova EPO (`dt_epo > dt_apa`) ou nova APA (`numero_consulta` ou `data_consulta` diferente).

### 3. Layout da `Tabela 4` e Exportação Excel (`.xlsx`)
- **Decisão**:
  - Na `Tabela 4`, manter larguras compactas nas colunas de `Grade`, `Data`, `Status`, `Consultas Pré-Op`, `Cirurgia pós-APA (AGHU)` e `Classificação / Ação`, evitando barra de rolagem horizontal desnecessária.
  - No Excel da `Tabela 4`:
    - Adicionar 4 colunas ao final da planilha (com quebra de linha nos títulos e larguras compactas): `CIRURGIA\nPÓS-APA?` (`Sim` / `Não`), `DATA DA\nCIRURGIA`, `ID / PROCEDIMENTO\nCIRÚRGICO`, `STATUS DA\nCIRURGIA`.
    - Expandir o número de linhas mescladas do paciente para `N = max(1, exames.length, preops.length, cirurgias.length)`.
    - Adicionar a 5ª aba na exportação da `Tabela 4`: `Procedimento já realizado`.
    - Incluir o filtro `Cirurgia pós-APA (AGHU)` no resumo `Filtro(s) aplicado(s)` da Linha 1.

## Risks / Trade-offs

- **[Risk] Largura horizontal da `Tabela 4` com 8 colunas (Prontuário, Nome, Grade, Data, Status, Exames Pré-Op, Consultas Pré-Op, Cirurgia pós-APA, Classificação)** → **Mitigação**: Manter o layout compacto já adotado nas colunas fixas, usar cards compactos empilhados em `Cirurgia pós-APA (AGHU)` (`w-[195px]`) e permitir `overflow-x-auto` suave apenas em telas menores que 1440px, preservando legibilidade completa das informações.
- **[Risk] Múltiplas linhas de procedimento em `mbc_proc_esp_por_cirurgias` duplicando a mesma cirurgia** → **Mitigação**: Usar `SELECT DISTINCT ON (c.seq)` priorizando `DESC` > `NOTA` > `AGND` e `ind_principal = 'S'` com `ppc.situacao = 'A'`, garantindo 1 card por cirurgia real (`c.seq`).
