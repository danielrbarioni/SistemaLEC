# Design

## Context

O módulo **Jornada Pré-operatória** (`src/models/navegacao_config.py`, `src/routers/navegacao.py`, `frontend/src/views/NavegacaoLec.vue`) persiste classificações por `(pac_codigo, tabela_origem)` em `navegacao_classificacoes` e registra toda ação em `solicitacoes` com `origem_menu="Jornada Pré-operatória"`, exibidas no menu **Histórico** (`frontend/src/views/Historico.vue`).

Ver `proposal.md` para motivação e `specs/jornada-reagendamento-futuro-e-transicoes-historico/spec.md` para os requisitos comportamentais.

## Goals / Non-Goals

**Goals:**
- Estender `navegacao_classificacoes` de forma não destrutiva e idempotente para suportar os 3 estágios de reagendamento (`FUTURO`, `IMEDIATO`, `SOLICITADO`), o timestamp de entrada em `2. Reagendamento imediato` (`data_reagendamento_pendente`) e a especialidade cirúrgica opcional (`especialidade_indicada`).
- Garantir que `1. Reagendamento futuro` e `3. Reagendamento solicitado` **nunca** gerem alertas, enquanto apenas `2. Reagendamento imediato` gere alerta em `GET /api/navegacao/alertas/count` e nos badges do frontend.
- Unificar transições direcionadas de reagendamento (Futuro → Imediato com especialidade opcional, Cancelar com 2 ou 3 opções de destino, Desfazer com 4 opções de destino) num contrato backend atômico que atualize o estado, ajuste solicitações pendentes no Histórico e grave exatamente a transição ocorrida.
- Padronizar a gravação e exibição visual (`🧭 Transição na Jornada Pré-operatória`) de **origem `➔` destino** em **todas** as ações da Jornada Pré-operatória no **Histórico > Ver Detalhes**.

**Non-Goals:**
- Não alterar a estrutura de 2 subdivisões (`1. Ações Pendentes` / `2. Ações Solicitadas`) de `Agendar consulta APA` (Tabela 2) nem de `Paciente pronto no Sistema LEC` (Tabela 4), embora suas ações também passem a registrar e exibir a transição explícita no Histórico.
- Não alterar o banco PostgreSQL do AGHU (estritamente somente leitura).

## Decisions

### 1. Extensão do modelo `NavegacaoClassificacao` e migração idempotente no SQLite
- **Decisão**: Adicionar 3 colunas opcionais à tabela `navegacao_classificacoes` em `src/models/navegacao_config.py` e via `ALTER TABLE` idempotente (`PRAGMA table_info`) em `ensure_diagnosticos_lec_table` (`src/helpers/database_migration_helper.py`):
  - `substatus_reagendamento VARCHAR NULL`: valores `'FUTURO'`, `'IMEDIATO'`, `'SOLICITADO'` (aceitando `'PENDENTE'` como sinônimo de `'IMEDIATO'` caso ocorra em dados anteriores).
  - `data_reagendamento_pendente VARCHAR NULL`: timestamp `YYYY-MM-DD HH:MM:SS` de quando o reagendamento imediato foi solicitado (direto da Lista Principal ou promovido de `1. Reagendamento futuro`).
  - `especialidade_indicada VARCHAR NULL`: nome da especialidade cirúrgica (cadastrada no menu **Usuários**) indicada opcionalmente ao enviar para `2. Reagendamento imediato` (`NULL` quando o usuário mantém `'Não indicar especialidade'`).
- **Mapeamento de estado e alertas (retrocompatível)**:
  - Para `REAGENDAR_EPO` / `REAGENDAR_APA`:
    - **`FUTURO`**: `substatus_reagendamento = 'FUTURO'`, `requer_acao = 0`, `acao_realizada = 0`, `data_reagendamento_pendente = NULL`, `especialidade_indicada = NULL`, `data_acao = NULL`. *(Não gera alerta, pois `requer_acao == 0`.)*
    - **`IMEDIATO`**: `substatus_reagendamento = 'IMEDIATO'`, `requer_acao = 1`, `acao_realizada = 0`, `data_reagendamento_pendente = timestamp`, `especialidade_indicada = opcional`, `data_acao = NULL`. *(Gera alerta, pois `requer_acao == 1 AND acao_realizada == 0`.)*
    - **`SOLICITADO`**: `substatus_reagendamento = 'SOLICITADO'`, `requer_acao = 1`, `acao_realizada = 1`, `data_reagendamento_pendente` preservada, `especialidade_indicada` preservada, `data_acao = timestamp_check`. *(Não gera alerta, pois `acao_realizada == 1`.)*
  - **Registros legados (`substatus_reagendamento IS NULL`)**: inferidos via `_resolver_substatus_reagendamento(obj)` como `'SOLICITADO'` se `acao_realizada == 1`, caso contrário `'IMEDIATO'`, com fallback `data_classificacao` para ordenação.

### 2. Contratos de API no Backend (`src/routers/navegacao.py`)
- **Decisão**:
  1. Estender `POST /api/navegacao/classificar` (`ClassificarPacientePayload`) com:
     - `modo_reagendamento: Optional[str] = None` (`'FUTURO'` ou `'IMEDIATO'`, aceitando `'PENDENTE'` como sinônimo de `'IMEDIATO'`, rejeitando `'SOLICITADO'` com HTTP `400` pois `3. Reagendamento solicitado` só é alcançável via check na subdivisão 2);
     - `especialidade_indicada: Optional[str] = None` (persistida somente quando `modo_reagendamento == 'IMEDIATO'`; sempre `None` quando `'FUTURO'`).
  2. Adicionar endpoint dedicado **`POST /api/navegacao/classificacao/transicao`** (`TransicaoClassificacaoPayload`: `id`, `destino`, `especialidade_indicada`, `nome_paciente`, `perfil_executor`):
     - `destino == 'IMEDIATO'` (aceita `'PENDENTE'` como alias):
       - De `FUTURO → IMEDIATO`: define `substatus_reagendamento='IMEDIATO'`, `requer_acao=1`, `acao_realizada=0`, `data_reagendamento_pendente=now_str`, `especialidade_indicada = (payload.especialidade_indicada or '').strip() or None`; grava `SOLICITACAO` / `PENDENTE`.
       - De `SOLICITADO → IMEDIATO` (Desfazer): define `substatus_reagendamento='IMEDIATO'`, `requer_acao=1`, `acao_realizada=0`, preserva `data_reagendamento_pendente` e `especialidade_indicada` originais, limpa `data_acao`/`usuario_acao`, reabre `SOLICITACAO` anterior para `PENDENTE`; grava `CANCELAMENTO_EXECUCAO` / `CANCELADO`.
     - `destino == 'FUTURO'` (a partir de `IMEDIATO` [Cancelar] ou `SOLICITADO` [Desfazer]):
       - Se vinha de `IMEDIATO`: marca eventual `SOLICITACAO` `PENDENTE` como `CANCELADO` e registra `CANCELAMENTO` / `CANCELADO`.
       - Se vinha de `SOLICITADO`: registra `CANCELAMENTO_EXECUCAO` / `CANCELADO`.
       - Atualiza `obj` para `substatus_reagendamento='FUTURO'`, `requer_acao=0`, `acao_realizada=0`, `data_reagendamento_pendente=None`, `especialidade_indicada=None`, `data_acao=None`, `usuario_acao=None`.
     - `destino == 'SEM_SEGUIMENTO'` (a partir de `FUTURO`, `IMEDIATO` ou `SOLICITADO`):
       - Se vinha de `IMEDIATO`: marca eventual `SOLICITACAO` `PENDENTE` como `CANCELADO`.
       - Atualiza `obj` in-place para `classificacao='SEM_SEGUIMENTO'`, `substatus_reagendamento=None`, `requer_acao=0`, `acao_realizada=0`, `data_reagendamento_pendente=None`, `especialidade_indicada=None`, `data_acao=None`, `usuario_acao=None`, `data_classificacao=now_str`, `usuario_classificacao=username`.
       - Registra no Histórico como `tipo="NAV_SEM_SEGUIMENTO"`, `evento_tipo="EXECUCAO"`, `status="CONCLUIDO"` com a transição exata.
     - `destino == 'PRINCIPAL'` (a partir de `FUTURO`, `IMEDIATO` ou `SOLICITADO`):
       - Marca eventual `SOLICITACAO` `PENDENTE` como `CANCELADO`, deleta `obj`, grava `CANCELAMENTO` (se vinha de `IMEDIATO`) ou `CANCELAMENTO_EXECUCAO` (se vinha de `FUTURO`/`SOLICITADO`) com a transição exata para `Lista Principal`.
  3. Atualizar `POST /api/navegacao/classificacao/ticar` para manter `substatus_reagendamento = 'SOLICITADO'` (quando `acao_realizada=True`) ou `'IMEDIATO'` (quando `acao_realizada=False`), preservando `data_reagendamento_pendente` e `especialidade_indicada`, e gravando a transição explícita.
  4. Atualizar `DELETE /api/navegacao/classificacao/{id}` para também gravar a transição explícita em todas as tabelas (incluindo T2 → T1.2 e T4 → T3.2 ao desfazer `REALIZADA_SEM_REGISTRO_AGHU`).

### 3. Padronização da Transição no Histórico (`src/routers/navegacao.py` + `frontend/src/views/Historico.vue`)
- **Decisão**:
  - Helper central `_descrever_local_navegacao(tabela_origem, classificacao, substatus_reagendamento, requer_acao, acao_realizada)` em `src/routers/navegacao.py` retorna sempre o caminho completo:
    - Ex.: `"Tabela 1.2 (Consulta EPO não realizada) › Lista Principal"`
    - Ex.: `"Tabela 1.2 (Consulta EPO não realizada) › Subtabela: Reagendar consulta EPO › 1. Reagendamento futuro"`
    - Ex.: `"Tabela 1.2 (Consulta EPO não realizada) › Subtabela: Reagendar consulta EPO › 2. Reagendamento imediato"`
    - Ex.: `"Tabela 1.2 (Consulta EPO não realizada) › Subtabela: Reagendar consulta EPO › 3. Reagendamento solicitado"`
    - Ex.: `"Tabela 1.2 (Consulta EPO não realizada) › Subtabela: Sem seguimento cirúrgico"`
    - Ex.: `"Tabela 2 (Consulta EPO realizada) › Lista Principal"` (para `REALIZADA_SEM_REGISTRO_AGHU` da `T1_2`)
  - Toda ação da Jornada Pré-operatória inclui em `detalhes` a linha `Transição: <origem> ➔ <destino>` (e quando houver especialidade indicada, inclui também `Especialidade cirúrgica indicada: <nome>`).
  - No modal **Ver Detalhes** de `frontend/src/views/Historico.vue`, adicionar bloco destacado `🧭 Transição na Jornada Pré-operatória` para registros da Jornada Pré-operatória, extraindo **Saiu de** e **Foi para** (com fallback seguro para registros antigos quando determinável) e exibindo também eventual **Especialidade indicada** destacada.

### 4. UX, Dropdown de Especialidades Cirúrgicas, Ordenação e Exportação em `NavegacaoLec.vue`
- **Especialidades cirúrgicas do menu Usuários**: derivadas de `perfisStore.perfis.filter(p => p.tipo === 'ESPECIALIDADE')` (ordenadas alfabeticamente por `p.especialidade || p.nome`, garantindo `perfisStore.fetchPerfis()` no `onMounted` caso ainda não carregadas).
- **Modal na Lista Principal ao clicar em Reagendar EPO / Reagendar APA**:
  - **Card superior — `1. Reagendamento futuro`**: descrição clara (sem alerta, aguarda vez conforme a LEC), **sem** dropdown de especialidade, com botão para confirmar envio para `1. Reagendamento futuro`.
  - **Card inferior — `2. Reagendamento imediato`**: descrição clara (gera alerta vermelho), contendo o `<select>` de especialidade cirúrgica começando por `<option value="">Não indicar especialidade</option>` + especialidades cadastradas no menu Usuários, e botão para confirmar envio para `2. Reagendamento imediato`.
- **Modal em `1. Reagendamento futuro` ao clicar em `Reagendar EPO` / `Reagendar APA`**:
  - Contém o mesmo `<select>` opcional (`Não indicar especialidade` + especialidades do menu Usuários) e confirma envio para `2. Reagendamento imediato`.
- **Subdivisões, Ordenação e Cartão da Ação**:
  - 3 subdivisões em `REAGENDAR_EPO` e `REAGENDAR_APA`:
    1. `🕒 1. Reagendamento futuro` — ordem crescente por `row.data_consulta` (data da EPO/APA).
    2. `🔴 2. Reagendamento imediato` — ordem crescente por `data_reagendamento_pendente || data_classificacao` (data em que foi solicitado o reagendamento imediato); exibe badge destacado `🏷️ Especialidade indicada: <nome>` dentro do card da ação pendente a ser marcada com check.
    3. `✅ 3. Reagendamento solicitado` — ordem crescente por `data_acao` (data do check); exibe também eventual especialidade indicada.
  - Exportação Excel multi-abas e busca global contemplando as 3 subdivisões ordenadas e a especialidade indicada.

## Risks / Trade-offs

- **[Risco] Banco SQLite existente em produção não possui as 3 novas colunas** → Mitigação: `ALTER TABLE` idempotente via `PRAGMA table_info(navegacao_classificacoes)` em `ensure_diagnosticos_lec_table` no startup + fallback defensivo no serializer.
- **[Risco] Registros legados gravados com `substatus_reagendamento` nulo** → Mitigação: tratados automaticamente como `'SOLICITADO'` (se `acao_realizada == 1`) ou `'IMEDIATO'` (se `acao_realizada == 0`), mantendo 100% de continuidade operacional.

## Migration Plan

1. Adicionar as colunas opcionais `substatus_reagendamento`, `data_reagendamento_pendente` e `especialidade_indicada` via `ALTER TABLE` idempotente no startup (`database_migration_helper.py`).
2. Publicar `src/models/navegacao_config.py`, `src/helpers/database_migration_helper.py`, `src/routers/navegacao.py` e o bundle frontend compilado na VM (`10.34.0.202`) e reiniciar `sistemalec.service`.
3. Validar migração no SQLite de produção, `/api/health`, `/api/navegacao/paineis` e `/api/navegacao/alertas/count`.
