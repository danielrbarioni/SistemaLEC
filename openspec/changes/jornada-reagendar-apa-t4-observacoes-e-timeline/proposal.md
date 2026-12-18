# Proposal

## Why

Na operação cotidiana do módulo **Jornada Pré-operatória**, a equipe da LEC precisa lidar com dois cenários críticos ainda sem cobertura: (1) pacientes que já realizaram APA (`APA realizada`), mas cuja avaliação anestésica venceu ou requer nova avaliação, precisam da classificação/ação **`Reagendar consulta APA`** diretamente em `APA realizada`, seguindo o mesmo fluxo triplo já adotado em `APA não realizada`; e (2) a equipe precisa registrar e consultar rapidamente **observações clínicas/operacionais vigentes** vinculadas ao estágio atual do paciente, bem como visualizar em um único card a **linha do tempo unificada** de tudo o que ocorreu com o paciente (observações vigentes e anteriores, classificações/subclassificações manuais e transições entre painéis geradas por eventos do AGHU).

## What Changes

- **Classificação/ação `Reagendar consulta APA` em `APA realizada` (`T4`)**:
  - Adicionar `Reagendar consulta APA` (`REAGENDAR_APA`) às classificações de **`APA realizada`**, posicionada **entre `Lista Principal` e `Paciente pronto no Sistema LEC`** (tanto na barra de classificações quanto nos botões de ação da Lista Principal e nas abas da exportação Excel).
  - Reutilizar integralmente a mesma lógica de `APA não realizada`: modal de escolha com `1. Reagendamento futuro` (acima, sem alerta, sem indicação de especialidade, ordenado pela data da APA) e `2. Reagendamento imediato` (abaixo, com alerta vermelho, dropdown opcional de especialidade cirúrgica cadastrada em Usuários, ordenado pela data da solicitação imediata), além da subclassificação `3. Reagendamento solicitado` (verde claro, check dado, ordenado pela data do check) e das transições direcionadas de Cancelar/Desfazer.
  - Atualizar a contabilização em 3 cores do card `APA realizada` (`amarelo claro`: Lista Principal + Reagendamento futuro; `vermelho`: Reagendamento imediato + Reclassificação imediata; `verde claro`: Reagendamento solicitado + Reclassificação executada + Procedimento já realizado + Sem seguimento cirúrgico).
- **Observações vigentes e Card / Linha do Tempo Única do Paciente em todos os 6 painéis**:
  - **Retângulo de identificação do paciente (Prontuário + Nome)**: em todas as 6 tabelas (`Consulta EPO agendada`, `Consulta EPO não realizada`, `Consulta EPO realizada`, `APA agendada`, `APA não realizada`, `APA realizada`), envolver o **Prontuário** e o **Nome do Paciente** em um retângulo clicável.
  - **Destaque visual de observação vigente**: quando existir uma observação com status **`vigente`** para o paciente naquela tabela, o retângulo fica **amarelado** com o selo **`Vigente`** exibido no canto do retângulo.
  - **Ciclo de vigência automático**: uma observação nasce com status **`vigente`** vinculada à tabela em que o paciente se encontra no momento do registro e **deixa de ser vigente** automaticamente assim que o paciente for movimentado/realocado para outra tabela (por evento no AGHU ou promoção/desfazimento de `Realizada sem registro no AGHU`). Se uma nova observação for adicionada enquanto o paciente ainda está na mesma tabela, ela assume como vigente e a anterior passa a histórica (mantendo todas registradas). Também é permitido encerrar manualmente a vigência sem perder o histórico.
  - **Filtro por observação vigente**: adicionar filtro disponível em todos os 6 painéis (aplicável a qualquer tabela, classificação ou subclassificação) permitindo filtrar pacientes com observação vigente (e refletido na exportação Excel).
  - **Card Modal do Paciente com Linha do Tempo Única**: ao clicar no retângulo do paciente, abrir um card contendo:
    1. A **observação vigente** (se existir) com **destaque em amarelo** no topo;
    2. Formulário rápido para adicionar nova observação (e opção de encerrar vigência da atual);
    3. Uma **linha do tempo única**, ordenada **de cima para baixo, da mais recente para a mais antiga**, reunindo todas as **observações** (vigente e anteriores), todas as **transições por classificações/subclassificações manuais** e todas as **transições/eventos entre tabelas gerados pelo AGHU** (nova consulta EPO ou nova consulta APA).

## Capabilities

### New Capabilities
- `jornada-reagendar-apa-em-apa-realizada`: Suporte à classificação/ação `Reagendar consulta APA` dentro do painel `APA realizada` (`T4`), posicionada entre `Lista Principal` e `Paciente pronto no Sistema LEC`, com o mesmo fluxo de 3 subclassificações, alertas, especialidade indicada, transições direcionadas, contadores em 3 cores e exportação Excel.
- `jornada-observacoes-paciente-e-linha-do-tempo`: Gestão de observações de pacientes com status `vigente` vinculado à permanência na tabela atual, retângulo clicável envolvendo Prontuário e Nome com destaque amarelado e selo `Vigente`, filtro por observação vigente em todas as tabelas/classificações/subclassificações e Card Modal com linha do tempo única (mais recente → mais antiga) combinando observações, classificações/subclassificações manuais e transições por eventos do AGHU.

### Modified Capabilities
<!-- Nenhuma capability arquivada em openspec/specs/ tem seus requisitos alterados. -->

## Impact

- **Backend**:
  - `src/models/navegacao_config.py`: novos modelos SQLAlchemy `NavegacaoObservacao`, `NavegacaoEstadoPaciente` e `NavegacaoTransicaoAghu` (auto-criados no SQLite via `Base.metadata.create_all` sem alterar `src/main.py` mantido pela TI).
  - `src/routers/navegacao.py`:
    - Incluir `REAGENDAR_APA` em `CLASSIFICACOES_POR_TABELA["T4"]`.
    - No endpoint `GET /api/navegacao/paineis`, sincronizar mudanças de painel detectadas para encerrar automaticamente observações vigentes quando o paciente muda de tabela, persistir transições detectadas em `navegacao_transicoes_aghu` e anexar metadados leves de observação (`observacao_vigente`, `total_observacoes`) a cada linha dos 6 painéis.
    - Novos endpoints: `GET /api/navegacao/paciente/{pac_codigo}/timeline`, `POST /api/navegacao/observacoes` e `POST /api/navegacao/observacoes/{obs_id}/encerrar`.
- **Frontend**:
  - `frontend/src/views/NavegacaoLec.vue`:
    - Incluir `Reagendar consulta APA` em `APA realizada` (entre `Lista Principal` e `Paciente pronto no Sistema LEC`), grid de 5 colunas para classificações de `T4`, contadores em 3 cores e abas Excel.
    - Unificar Prontuário + Nome no retângulo clicável (amarelado + selo `Vigente` no canto quando aplicável) em todos os 6 painéis.
    - Adicionar filtro por observação vigente em todos os 6 painéis (e resumo no Excel).
    - Implementar Card Modal do Paciente com destaque amarelo da observação vigente, formulário de nova observação e linha do tempo única cronológica (mais recente → mais antiga).
- **Banco de Dados / Produção**:
  - Novas tabelas exclusivamente no SQLite da aplicação (`data/app.db`); leitura estritamente read-only no AGHU PostgreSQL.
  - Arquivos gerenciados pela TI (`health.py`, `version.py`, `auth.py`, `main.py`) permanecem intocados.
