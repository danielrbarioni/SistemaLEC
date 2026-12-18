# Design

## Context

Veja [proposal.md](proposal.md) para a motivação e os specs em `specs/` para o contrato comportamental.

No estado atual do código:
- `src/models/navegacao_config.py` define `NavegacaoConfig` e `NavegacaoClassificacao`, importados por `src/main.py` (onde `Base.metadata.create_all` roda na inicialização do serviço).
- `src/routers/navegacao.py`:
  - `CLASSIFICACOES_POR_TABELA["T4"]` possui `PACIENTE_PRONTO_LEC`, `PROCEDIMENTO_JA_REALIZADO` e `SEM_SEGUIMENTO` (sem `REAGENDAR_APA`).
  - `CLASSIFICACOES_REAGENDAMENTO_TRIPLO = {"REAGENDAR_EPO", "REAGENDAR_APA"}` e `transicionar_classificacao_navegacao` já implementam a máquina de estados tripla (`FUTURO` / `IMEDIATO` / `SOLICITADO`), especialidade indicada e transições direcionadas de forma agnóstica à tabela (`T1_2`, `T3_2`, e prontamente extensível para `T4`).
  - Todas as classificações manuais da Jornada já gravam registros auditáveis em `solicitacoes` (`origem_menu IN ('Jornada Pré-operatória', 'Navegação')`, `codigo_paciente = int(prontuario)`), contendo `Transição: <origem> ➔ <destino>`.
  - `GET /api/navegacao/paineis` calcula os 6 painéis (`T1_1`..`T4`) a partir do AGHU PostgreSQL (read-only) e do SQLite (`navegacao_classificacoes`).
- `frontend/src/views/NavegacaoLec.vue`:
  - Exibe Prontuário e Nome do Paciente em duas colunas `<td>` separadas e não possui observações de paciente nem modal de linha do tempo.
  - Em `T4`, a barra de classificações tem 4 cards (`Lista Principal`, `Paciente pronto no Sistema LEC`, `Procedimento já realizado`, `Sem seguimento cirúrgico`).

## Goals / Non-Goals

**Goals:**
- Estender `REAGENDAR_APA` ao painel `T4` (`APA realizada`) reutilizando 100% da infraestrutura já existente de reagendamento triplo, alertas, especialidade indicada, transições direcionadas, contadores em 3 cores e exportação Excel.
- Introduzir persistência SQLite para observações de pacientes (`navegacao_observacoes`) e rastreamento leve de transições entre painéis geradas pelo AGHU (`navegacao_estado_paciente` + `navegacao_transicoes_aghu`) sem modificar `src/main.py` (mantido pela TI) e sem escrever no AGHU PostgreSQL.
- Garantir encerramento automático da vigência das observações sempre que um paciente muda de painel entre os 6 painéis (`T1_1`..`T4`), mantendo a vigência intacta em mudanças internas de classificação/subclassificação.
- Entregar uma linha do tempo única (mais recente → mais antiga) combinando observações, classificações manuais e eventos/transições do AGHU (tanto retrospectivos via histórico de consultas EPO/APA no AGHU quanto prospectivos via transições detectadas em `navegacao_transicoes_aghu`).

**Non-Goals:**
- Não alterar `src/main.py`, `src/routers/health.py`, `src/routers/version.py` ou `src/auth/auth.py` (arquivos gerenciados pela TI em produção).
- Não escrever dados no PostgreSQL do AGHU (acesso estritamente read-only).
- Não alterar a regra de posicionamento dos pacientes nos 6 painéis pela consulta EPO/APA mais recente.

## Decisions

### 1. Reuso integral de `REAGENDAR_APA` em `APA realizada` (`T4`)
- **Decisão**:
  - Em `src/routers/navegacao.py`, adicionar `"REAGENDAR_APA"` em `CLASSIFICACOES_POR_TABELA["T4"]` (com `label="Reagendar consulta APA"`, `requer_acao=True`, `tipo="SUBTABELA"`). Como `CLASSIFICACOES_REAGENDAMENTO_TRIPLO`, `_descrever_local_navegacao`, `classificar_paciente_navegacao`, `transicionar_classificacao_navegacao` e `ticar_acao_classificacao_navegacao` já operam por `(tabela_origem, classificacao)`, todo o fluxo de 3 subclassificações, especialidade indicada, alertas e Histórico funciona automaticamente para `T4`.
  - Em `frontend/src/views/NavegacaoLec.vue`:
    - Inserir `REAGENDAR_APA` em `subtabelasAbaAtual` e `opcoesClassificacaoAbaAtual` de `T4` exatamente **entre `Lista Principal` e `Paciente pronto no Sistema LEC`** (ajustando o grid de 5 cards para `grid-cols-1 sm:grid-cols-2 lg:grid-cols-5`).
    - Atualizar `contarResumoTabela('T4', ...)` para contabilizar `REAGENDAR_APA` (`FUTURO` → amarelo claro, `IMEDIATO` → vermelho, `SOLICITADO` → verde claro) e os tooltips das 3 cores.
    - Atualizar `exportarTabelaExcel` de `T4` para incluir as 3 abas de `Reagendar consulta APA` (com coluna de especialidade indicada em `2. Imediato` e `3. Solicitado`) entre `Lista Principal` e `Pronto LEC - 1. Imediata`.
- **Alternativa considerada**: Criar um código novo `REAGENDAR_APA_T4`. Rejeitada porque o registro de classificação já é chaveado por `f"{pac_codigo}:{tabela_origem}"` (`pac:T3_2` vs `pac:T4`) e reutilizar `REAGENDAR_APA` evita duplicação de lógica em todo o frontend e backend.

### 2. Modelagem SQLite em `src/models/navegacao_config.py` (auto-criação sem editar `main.py`)
- **Decisão**: Definir 3 novas tabelas ORM herdando de `Base` em `src/models/navegacao_config.py` (e garantir criação idempotente também via `_garantir_tabelas_jornada_extras(db)` no router caso o serviço ainda não tenha rodado `create_all` após hot-reload):
  1. **`navegacao_observacoes`** (`NavegacaoObservacao`):
     - `id` (String UUID, PK)
     - `pac_codigo` (Integer, index), `prontuario` (String, index)
     - `tabela_origem` (String, index — `T1_1`..`T4`)
     - `numero_consulta_ref` (Integer, nullable), `data_consulta_ref` (String, nullable)
     - `texto` (Text, not null)
     - `status` (String, index — `'VIGENTE'` | `'ENCERRADA'`)
     - `usuario_criacao` (String), `perfil_criacao` (String), `data_criacao` (String `YYYY-MM-DD HH:MM:SS`)
     - `data_encerramento` (String, nullable), `usuario_encerramento` (String, nullable), `motivo_encerramento` (String, nullable)
  2. **`navegacao_estado_paciente`** (`NavegacaoEstadoPaciente`):
     - `pac_codigo` (Integer, PK)
     - `prontuario` (String, index)
     - `tabela_atual` (String — `T1_1`..`T4`)
     - `numero_consulta` (Integer, nullable), `data_consulta` (String, nullable)
     - `grade_sigla` (String, nullable), `status_consulta` (String, nullable)
     - `atualizado_em` (String)
  3. **`navegacao_transicoes_aghu`** (`NavegacaoTransicaoAghu`):
     - `id` (String UUID, PK)
     - `pac_codigo` (Integer, index), `prontuario` (String, index)
     - `tabela_origem` (String, nullable — painel anterior)
     - `tabela_destino` (String — novo painel)
     - `numero_consulta` (Integer, nullable), `data_consulta` (String, nullable)
     - `grade_sigla` (String, nullable), `grade_nome` (String, nullable), `status_consulta` (String, nullable)
     - `origem_evento` (String — `'AGHU'` | `'PROMOCAO_MANUAL'` para distinguir quando necessário; só gravamos `'AGHU'` aqui pois ações manuais já estão em `solicitacoes`)
     - `data_deteccao` (String `YYYY-MM-DD HH:MM:SS`)
- **Alternativa considerada**: Guardar observações como JSON dentro de `navegacao_classificacoes`. Rejeitada porque pacientes em `T1_1`, `T3_1` e `Lista Principal` não têm registro em `navegacao_classificacoes`, e observações precisam persistir historicamente através de todos os 6 painéis.

### 3. Sincronização automática de vigência e detecção de transições AGHU
- **Decisão**:
  - Ao final da montagem das 6 listas em `GET /api/navegacao/paineis` (antes de retornar/cachear):
    1. Monta-se o mapa `estado_corrente[pac_codigo] = (tabela_atual, item)` para todos os pacientes atualmente posicionados nos 6 painéis.
    2. Compara-se com `navegacao_estado_paciente`:
       - Se o paciente já tinha `tabela_atual` diferente da nova `tabela_atual` (e a mudança **não** decorre exclusivamente de promoção manual já auditada — ou se mudou `numero_consulta`/`status_consulta` no AGHU), registra-se uma entrada em `navegacao_transicoes_aghu` (`tabela_origem` → `tabela_destino`, `data_deteccao = now`, dados da nova consulta) e atualiza-se `navegacao_estado_paciente`.
       - Para novos pacientes ainda sem snapshot em `navegacao_estado_paciente`, grava-se o snapshot inicial silenciosamente (sem gerar transição artificial).
    3. **Encerramento automático de vigência**:
       - Para toda observação com `status == 'VIGENTE'` cujo `pac_codigo` está presente em `estado_corrente` com `tabela_atual != obs.tabela_origem` (ou se mudou de tabela por promoção `REALIZADA_SEM_REGISTRO_AGHU` ou desfazimento em `classificar_paciente_navegacao`/`desfazer_classificacao_navegacao`), atualiza-se `obs.status = 'ENCERRADA'`, `obs.data_encerramento = now`, `obs.motivo_encerramento = f"Paciente realocado para {NOMES_TABELAS_NAVEGACAO[nova_tabela]}"`.
       - Também nos endpoints `classificar_paciente_navegacao` (quando `cod_cls == 'REALIZADA_SEM_REGISTRO_AGHU'`) e `desfazer_classificacao_navegacao` (quando desfaz `REALIZADA_SEM_REGISTRO_AGHU`), encerra-se imediatamente qualquer observação vigente da tabela de origem para que o reflexo seja instantâneo na resposta seguinte.
    4. Anexa-se a cada linha dos 6 painéis apenas metadados compactos:
       - `observacao_vigente`: `{ id, texto, usuario_criacao, perfil_criacao, data_criacao, tabela_origem }` ou `None`
       - `total_observacoes`: inteiro (vigentes + anteriores)
       Isso mantém o payload de `/api/navegacao/paineis` leve e rápido (~2s) enquanto habilita o retângulo amarelado e o filtro instantâneo no frontend!
- **Alternativa considerada**: Carregar toda a linha do tempo de todos os 3.400 pacientes dentro de `/api/navegacao/paineis`. Rejeitada por impacto severo de memória e tempo de resposta; a linha do tempo completa é carregada sob demanda ao abrir o Card Modal (`GET /api/navegacao/paciente/{pac_codigo}/timeline`).

### 4. Composição da Linha do Tempo Única (`GET /api/navegacao/paciente/{pac_codigo}/timeline`)
- **Decisão**: Ao abrir o Card Modal de um paciente, o endpoint reúne em uma única lista ordenada **do evento mais recente para o mais antigo (`DESC` por `data_ordenacao`)**:
  1. **Observações** (`navegacao_observacoes` do `pac_codigo`):
     - `tipo_evento = "OBSERVACAO"`
     - `vigente = (status == 'VIGENTE')`, `texto`, `tabela_origem`, `tabela_nome`, `usuario`, `perfil`, `data_evento = data_criacao`, `data_encerramento`, `motivo_encerramento`.
     - Além de integrar a linha do tempo, a observação vigente (se existir) é retornada separadamente no topo do JSON (`observacao_vigente`) para renderização no banner amarelo destacado do Card Modal.
  2. **Classificações / Subclassificações manuais** (`solicitacoes` com `codigo_paciente == int(prontuario)` e `origem_menu IN ('Jornada Pré-operatória', 'Navegação')` e `tipo != 'NAV_OBSERVACAO'`):
     - `tipo_evento = "CLASSIFICACAO_MANUAL"`
     - Extrai `origem` ➔ `destino` de `Transição: ...` (ou resumo limpo para registros legados), `especialidade_indicada`, `usuario`, `perfil`, `data_evento = data_criacao`.
  3. **Eventos e Transições do AGHU (nova consulta EPO ou nova consulta APA)**:
     - Consulta read-only ao AGHU PostgreSQL buscando **todas as consultas EPO e APA do paciente** (`pac_codigo = :pac_codigo`, `sigla IN (siglas_epo + siglas_apa)`, ordenadas cronologicamente ASC — sem limitar apenas à mais recente, buscando no recorte ampliado ou completo do paciente no AGHU).
     - Para cada consulta EPO/APA, calcula o painel correspondente (`T1_1`..`T4` via `_mapear_status_consulta`) e compara com o painel do evento AGHU imediatamente anterior para identificar transições entre painéis (`tabela_origem` → `tabela_destino`, ex.: `Consulta EPO realizada ➔ APA agendada` ou `APA não realizada ➔ APA agendada`), gerando itens `tipo_evento = "EVENTO_AGHU"` com `data_evento = dt_consulta`, `grade_sigla`, `grade_nome`, `numero_consulta`, `status_consulta`, `tabela_origem_nome`, `tabela_destino_nome`.
     - Complementa com registros de `navegacao_transicoes_aghu` (que capturam transições de status da *mesma* consulta observadas ao longo do tempo, como `Agendada ➔ Realizada` ou `Agendada ➔ Falta`, deduplicando quando já representadas pelo mesmo `(numero_consulta, tabela_destino)`).
- **Alternativa considerada**: Mostrar apenas transições gravadas em `navegacao_transicoes_aghu` a partir de hoje. Rejeitada porque deixaria a linha do tempo de eventos AGHU vazia para pacientes já em andamento; combinar a leitura retrospectiva das consultas EPO/APA do AGHU com a detecção contínua em `navegacao_transicoes_aghu` entrega valor imediato desde o primeiro dia!

### 5. UX do Retângulo de Paciente, Filtro e Card Modal em `NavegacaoLec.vue`
- **Decisão**:
  - Nas 6 tabelas, unificar as colunas `Prontuário` e `Nome do Paciente` em uma única coluna **`Paciente`** (largura compacta ~`215px`–`235px`), onde o retângulo clicável envolve `#Prontuário`, **Nome do Paciente**, badge `Nome Social` e `Nasc.`:
    - Com observação vigente: `bg-amber-50 border-amber-300 hover:bg-amber-100/80` + badge **`Vigente`** (`bg-amber-400/90 text-amber-950`) no canto superior direito + prévia de 1 linha (ou tooltip) da observação.
    - Sem observação vigente: `bg-slate-50/70 border-slate-200 hover:bg-indigo-50/50 hover:border-indigo-300` + indicador discreto se houver histórico de observações anteriores (ex.: `📝 N`).
    - Botão discreto `🔎` (`@click.stop`) mantido para acionar a busca global por aquele prontuário.
  - Na barra de filtros de todos os 6 painéis, adicionar select **`Observação vigente`** (`Todas` | `Com observação vigente` | `Sem observação vigente`), aplicado em `aplicarFiltrosDaTela` (valendo para qualquer tabela, classificação e subclassificação) e incluído no resumo de filtros do Excel (mantendo no Excel as colunas `PRONTUÁRIO` e `NOME DO PACIENTE` separadas como hoje).
  - No Card Modal do Paciente:
    - Destaque amarelo fixo no topo para a **observação vigente** (com botão `Encerrar vigência`), seguido de área de texto + botão `Salvar observação` (para adicionar/atualizar a observação vigente).
    - Abas/filtros rápidos na linha do tempo (`Todos`, `Observações`, `Classificações`, `Eventos AGHU`) mantendo `Todos` selecionado por padrão (linha do tempo única, mais recente → mais antiga).

## Risks / Trade-offs

- **[Custo de sincronizar `navegacao_estado_paciente` em `/api/navegacao/paineis` com ~3.400 pacientes]** → **Mitigação**: fazer apenas 1 `SELECT` em lote de `navegacao_estado_paciente` + 1 `SELECT` em lote das observações `VIGENTE`, aplicando `UPDATE`/`INSERT` apenas para pacientes que efetivamente mudaram de painel (na prática pouquíssimos registros por ciclo, < 20ms em SQLite WAL).
- **[Duplicação visual entre eventos AGHU retrospectivos e `navegacao_transicoes_aghu`]** → **Mitigação**: deduplicar por `(numero_consulta, tabela_destino)` dando preferência ao registro que contenha informação explícita de `tabela_origem -> tabela_destino`.
- **[Ordenação cronológica de eventos AGHU futuros vs. ações realizadas hoje na linha do tempo]** → **Mitigação**: ordenar a linha do tempo por timestamp ISO (`data_ordenacao` DESC): consultas agendadas para data futura no AGHU ficam naturalmente no topo da linha do tempo (com selo visual `Agendamento futuro AGHU`) ou ordenadas pela data do evento, garantindo leitura imediata e intuitiva do mais recente para o mais antigo.
- **[Largura horizontal em `APA realizada` (`T4`) com 5 cards de classificação]** → **Mitigação**: usar `grid-cols-1 sm:grid-cols-2 lg:grid-cols-5` na barra de classificações de `T4`, e a unificação das colunas Prontuário + Nome em um único retângulo `Paciente` ainda libera espaço horizontal útil para as colunas de Exames, Consultas Pré-Op e Cirurgia pós-APA!

## Migration Plan

1. Adicionar modelos `NavegacaoObservacao`, `NavegacaoEstadoPaciente` e `NavegacaoTransicaoAghu` em `src/models/navegacao_config.py`.
2. Atualizar `src/routers/navegacao.py` (incluir `REAGENDAR_APA` em `T4`, sincronização de vigência/transições AGHU, endpoints de observações e timeline) e validar com `py_compile` e testes unitários.
3. Atualizar `frontend/src/views/NavegacaoLec.vue` (classificação `Reagendar consulta APA` em `T4`, retângulo de paciente nas 6 tabelas, filtro de observação vigente, Card Modal com linha do tempo única e Excel) e validar build limpo com `npm run build`.
4. Publicar na VM de produção (`10.34.0.202`) apenas `src/models/navegacao_config.py`, `src/routers/navegacao.py` e `src/static/dist/*`, reiniciar `sistemalec.service` (auto-criando as novas tabelas SQLite sem alterar `main.py`) e executar smoke tests ponta a ponta (incluindo criação/encerramento de observação em paciente de teste ou validação de timeline real + verificação de `/api/health = healthy`).
