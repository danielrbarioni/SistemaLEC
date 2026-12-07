# Proposal

## Why

As solicitações de Lista de Espera Cirúrgica (Solicitações LEC) passarão gradualmente a ser realizadas diretamente no Sistema LEC da Rede, especialidade por especialidade, enquanto o Comunicação Cirúrgica seguirá sendo utilizado para o acompanhamento histórico, gestão de usuários e, futuramente, o menu **Outras Solicitações** pelas especialidades. É necessário oferecer aos perfis **Admin** e **Gestão LEC** um controle único por especialidade, no menu **Usuários**, para habilitar ou desabilitar o acesso de cada especialidade aos menus **Solicitações LEC** e **Pacientes LEC** conforme a migração avance.

## What Changes

- **Persistência por perfil de especialidade**: adicionar o atributo booleano `acesso_menus_lec` (padrão `true`/habilitado para manter total compatibilidade com todas as especialidades existentes e novas) no modelo `Profile` (`perfis`), com migração idempotente no SQLite.
- **Ação única no menu Usuários (com confirmação)**: permitir exclusivamente aos perfis **Admin** e **Gestão LEC** habilitar ou desabilitar, em uma ação única com modal de confirmação explícito, o acesso de cada perfil do tipo `ESPECIALIDADE` à visualização e ações no menu **Solicitações LEC** e à visualização do menu **Pacientes LEC**, exibindo um indicador claro de status (`Habilitado` / `Desabilitado`) em cada especialidade.
- **Restrição baseada no perfil ativo (suporte a múltiplas especialidades)**: quando o perfil ativo for uma `ESPECIALIDADE` desabilitada (`acesso_menus_lec = false`), ocultar ambos os menus (**Solicitações LEC** e **Pacientes LEC**) na barra lateral, redirecionar tentativas de acesso às rotas `/interacoes` e `/pacientes` (inclusive login, recarregamento de página ou troca de perfil ativo) para um menu permitido (**Histórico**), e bloquear no backend (HTTP 403) quaisquer ações de escrita/cancelamento em **Solicitações LEC**; se o usuário possuir vínculo em 2 ou mais especialidades, ele só visualizará e poderá agir nesses menus quando estiver selecionada uma especialidade habilitada. Os menus **Histórico**, **Usuários** e o link **Acesso Sistema LEC** permanecem acessíveis normalmente.
- **Auditoria no Histórico**: cada habilitação ou desabilitação registrará evento no menu **Histórico** com Origem `Usuários`, Ação **`Edição de Perfil`** (`EDITAR_PERFIL`), Tipo de Evento **`Execução`** (`EXECUCAO`), Status `CONCLUIDO`, e descrição informando claramente o perfil/especialidade e se foi habilitada ou desabilitada nos menus **Solicitações LEC** e **Pacientes LEC**.

## Capabilities

### New Capabilities
- `controle-acesso-especialidade-menus-lec`: Controle único por especialidade (gerenciado por Admin e Gestão LEC no menu Usuários, com confirmação e auditoria no Histórico como `Edição de Perfil` / `Execução`) que habilita ou desabilita a visualização e ações no menu **Solicitações LEC** e a visualização do menu **Pacientes LEC** com base no perfil ativo do usuário.

### Modified Capabilities
<!-- Nenhuma capability existente tem seus requisitos alterados. -->

## Impact

- **Backend**:
  - `src/models/profile.py` (novo campo `acesso_menus_lec`).
  - `src/helpers/database_migration_helper.py` (migração idempotente `ALTER TABLE perfis ADD COLUMN acesso_menus_lec INTEGER NOT NULL DEFAULT 1`).
  - `src/routers/perfil.py` (campo no `PerfilResponse`, novo endpoint `PUT /api/perfis/{perfil_id}/acesso-menus-lec` com validação de perfil Admin/Gestão LEC e registro no Histórico, helper `verificar_acesso_menus_lec_especialidade`).
  - `src/routers/solicitacao.py` (verificação defensiva HTTP 403 nos endpoints de criação, edição, alteração de status, cancelamento de standby e status local quando o perfil ativo for uma especialidade desabilitada).
- **Frontend**:
  - `frontend/src/stores/perfis.ts` (campo `acesso_menus_lec`, computed `acessoMenusLecPermitido` e atualização silenciosa `fetchPerfis(true)`).
  - `frontend/src/views/Perfis.vue` (badge de status, botão único Habilitar/Desabilitar LEC para Admin e Gestão LEC, modal de confirmação e texto informativo em *Comportamento do Perfil Ativo*).
  - `frontend/src/layouts/DefaultLayout.vue` (visibilidade condicionada dos links **Solicitações LEC** e **Pacientes LEC**, redirecionamento automático ao trocar para especialidade desabilitada e sincronização silenciosa de perfis).
  - `frontend/src/router/index.ts` (guarda de navegação para `/interacoes` e `/pacientes` redirecionando para `/historico`).
  - `frontend/src/views/InteracoesLec.vue` e `frontend/src/views/Pacientes.vue` (proteção defensiva caso montados com especialidade desabilitada).
- **Sistemas externos / Produção**:
  - Sem escrita no banco AGHU PostgreSQL (somente SQLite local `/var/app/sistemalec/data/app.db`).
  - Preserva integralmente arquivos de monitoramento e autenticação mantidos pela TI (`health.py`, `version.py`, `auth.py`, `main.py`).
