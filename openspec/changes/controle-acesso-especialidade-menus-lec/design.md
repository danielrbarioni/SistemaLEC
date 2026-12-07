# Design

## Context

Veja [proposal.md](proposal.md) para a motivação e o escopo funcional.

No estado atual da aplicação:
- Os perfis de acesso ficam na tabela SQLite `perfis` (`src/models/profile.py`) com colunas `id`, `nome`, `tipo`, `cor` e `especialidade`.
- O gerenciamento de perfis ocorre em `src/routers/perfil.py` (`GET /api/perfis`, `POST /api/perfis/ativar`, `POST/PUT/DELETE /api/perfis`) e na tela `frontend/src/views/Perfis.vue` (menu **Usuários**).
- Usuários com múltiplas especialidades alternam o perfil ativo via `perfisStore.setPerfilAtivo(id)` (`POST /api/perfis/ativar`), que emite um novo JWT contendo `perfil_id`, `perfil_tipo` e `especialidade` atualizados.
- O menu **Histórico** (`frontend/src/views/Historico.vue`) consome `GET /api/solicitacoes`, `GET /api/pacientes` e `GET /api/usuarios` para enriquecer nomes de pacientes/profissionais, e já possui mapeamento nativo para `tipo = "EDITAR_PERFIL"` (`Edição de Perfil`), `evento_tipo = "EXECUCAO"` (`Execução`) e extração do nome do perfil via regex `perfil "([^"]+)"` nos detalhes.
- Os arquivos `src/auth/auth.py`, `src/routers/auth.py`, `src/routers/health.py`, `src/version.py` e `src/main.py` contêm customizações de monitoramento/autenticação mantidas pela TI na VM de produção (`10.34.0.202`) e não precisam ser modificados por esta entrega.

## Goals / Non-Goals

**Goals:**
- Persistir em `perfis` um único flag booleano `acesso_menus_lec` (padrão `1`/`True`) com migração idempotente no startup sem alterar `src/main.py` nem `src/auth/auth.py`.
- Fornecer endpoint dedicado e seguro (`PUT /api/perfis/{perfil_id}/acesso-menus-lec`) restrito a `ADMIN` e `GESTAO_LEC`, apenas para perfis `ESPECIALIDADE`, com registro de auditoria no formato exigido no Histórico.
- Refletir o estado de `acesso_menus_lec` imediatamente na interface (sidebar, roteamento, troca de perfil e sincronização silenciosa periódica) e nas rotas de escrita/ação de Solicitações LEC no backend (leitura ao vivo no SQLite).

**Non-Goals:**
- Não habilitar neste momento o menu **Outras Solicitações** para especialidades (permanecerá restrito a `ADMIN` e `GESTAO_LEC` até mudança futura específica).
- Não bloquear o acesso das especialidades desabilitadas aos menus **Histórico**, **Usuários** ou ao link **Acesso Sistema LEC**.
- Não criar controles separados para **Solicitações LEC** e **Pacientes LEC** (o controle é estritamente único para ambos).

## Decisions

### 1. Coluna única `acesso_menus_lec` em `perfis` com migração idempotente em `ensure_diagnosticos_lec_table`
- **Decisão**: Adicionar `acesso_menus_lec = Column(Boolean, nullable=False, default=True, server_default="1")` em `src/models/profile.py` e realizar `PRAGMA table_info(perfis)` + `ALTER TABLE perfis ADD COLUMN acesso_menus_lec INTEGER NOT NULL DEFAULT 1` em `src/helpers/database_migration_helper.py` dentro de `ensure_diagnosticos_lec_table(conn)` (já invocado automaticamente no startup da aplicação).
- **Alternativa considerada**: Criar tabela auxiliar `perfil_permissoes` ou arquivo JSON separado. Rejeitada por aumentar complexidade sem ganho, já que o controle é um atributo único 1:1 de cada perfil de especialidade.
- **Benefício**: Retrocompatibilidade imediata (todas as especialidades já cadastradas e futuras iniciam habilitadas = `1`) e zero alteração necessária em `src/main.py`.

### 2. Endpoint dedicado `PUT /api/perfis/{perfil_id}/acesso-menus-lec` em vez de sobrecarregar `PUT /api/perfis/{perfil_id}`
- **Decisão**: Criar rota explícita `PUT /api/perfis/{perfil_id}/acesso-menus-lec` recebendo `{ "acesso_menus_lec": bool }`.
- **Alternativa considerada**: Reutilizar `PUT /api/perfis/{perfil_id}` (que renomeia especialidades e dispara `UPDATE` em cascata em `usuarios`, `solicitacoes`, `pacientes` e `categorizacoes_profissionais`). Rejeitada para evitar efeitos colaterais de renomeação e garantir semântica clara, mensagem de auditoria dedicada e proteção contra no-op duplicado.
- **Formato de auditoria no Histórico**:
  - `tipo="EDITAR_PERFIL"`, `origem_menu="Usuários"`, `evento_tipo="EXECUCAO"`, `status="CONCLUIDO"`.
  - `detalhes`: `Perfil "{existing.nome}": especialidade {esp_label} {habilitada|desabilitada} para visualização e ações nos menus Solicitações LEC e Pacientes LEC.`
  - Começar com `Perfil "{existing.nome}"` garante compatibilidade imediata com `obterAlvoAcaoPerfis()` e com o card **Detalhes Administrativos** (`Caso C`) em `Historico.vue`, sem disparar falsamente `isAcaoEdicaoProcedimento()` (pois não usa `->` nem `➔`).

### 3. Validação defensiva ao vivo no SQLite sem alterar `src/auth/auth.py` nem bloquear leituras usadas pelo Histórico
- **Decisão**: Criar helper assíncrono `verificar_acesso_menus_lec_especialidade(db, user_info)` em `src/routers/perfil.py` e aplicá-lo nos endpoints de ação em `src/routers/solicitacao.py`:
  - `POST /api/solicitacoes`
  - `PUT /api/solicitacoes/{id_solicitacao}`
  - `PUT /api/solicitacoes/{id_solicitacao}/status`
  - `POST /api/solicitacoes/{id_solicitacao}/cancelar-standby`
  - `POST /api/pacientes/{codigo_paciente}/status-local`
- **Alternativa considerada**: Confiar apenas em claim no JWT ou bloquear `GET /api/solicitacoes` e `GET /api/pacientes`. Rejeitada porque: (a) claim no JWT ficaria desatualizada até o próximo login/troca de perfil; (b) `Historico.vue` depende de `GET /api/solicitacoes` e `GET /api/pacientes` para carregar o menu **Histórico**, que deve continuar funcionando para a especialidade desabilitada.
- **Comportamento para multi-especialidade**: Como `POST /api/perfis/ativar` grava `perfil_id`, `perfil_tipo` e `especialidade` no JWT ativo, `verificar_acesso_menus_lec_especialidade` consulta exatamente o perfil ativo do usuário — permitindo ações quando a especialidade habilitada está selecionada e retornando HTTP 403 quando a especialidade desabilitada está selecionada.

### 4. Controle unificado no frontend (`acessoMenusLecPermitido`) + redirecionamento para `/historico` + refresh silencioso
- **Decisão**:
  - Expor `acessoMenusLecPermitido` em `frontend/src/stores/perfis.ts`: retorna `false` se `perfilAtivo.tipo` for `NENHUM`/`OBSERVADOR`/`BLOCO_CIRURGICO` ou se for `ESPECIALIDADE` com `acesso_menus_lec === false`; retorna `true` nos demais casos.
  - Adicionar parâmetro `silent = false` em `fetchPerfis(silent)` para atualizar `perfis.value` sem acionar o spinner global `loading` nem resetar `perfilAtivoId` válido.
  - Em `DefaultLayout.vue`: condicionar os links **Solicitações LEC** e **Pacientes LEC** a `perfisStore.acessoMenusLecPermitido`, manter **Histórico**, **Usuários** e **Acesso Sistema LEC** visíveis, monitorar mudanças em `perfisStore.perfilAtivo` / `route.path` para redirecionar imediatamente para `/historico` se o usuário estiver em `/interacoes` ou `/pacientes` com especialidade desabilitada, e chamar `perfisStore.fetchPerfis(true)` no intervalo de atualização já existente (10s) para refletir desabilitações feitas por Admin/Gestão LEC em tempo quase real.
  - Em `router/index.ts`: bloquear `/interacoes` e `/pacientes` quando `perfilTipo === 'ESPECIALIDADE'` e `!perfisStore.acessoMenusLecPermitido`, redirecionando para `/historico`.
  - Em `InteracoesLec.vue` e `Pacientes.vue`: adicionar guarda defensiva em template/watch para impedir renderização/envio caso a página seja montada antes de `fetchPerfis()` concluir.
  - Em `Perfis.vue`: exibir badge de status em cada perfil `ESPECIALIDADE`, botão único **Desabilitar LEC** / **Habilitar LEC** para `ADMIN` e `GESTAO_LEC`, modal de confirmação dedicado e texto atualizado no card *Comportamento do Perfil Ativo*.

## Risks / Trade-offs

- **[Race condition em recarregamento direto (F5) de `/interacoes` ou `/pacientes`]** → `router.beforeEach` pode rodar antes do `fetchPerfis()` concluir. **Mitigação**: `DefaultLayout.vue` (via `watch` reativo pós-`fetchPerfis`) e as próprias views `InteracoesLec.vue` / `Pacientes.vue` verificam `acessoMenusLecPermitido` e redirecionam imediatamente para `/historico` sem expor o formulário.
- **[Spinner piscando na tela `Usuários` durante polling de perfis]** → **Mitigação**: `fetchPerfis(true)` executa em modo silencioso sem alterar `loading.value`.
- **[Sessão já aberta no momento em que Admin/Gestão LEC desabilita a especialidade]** → **Mitigação**: backend valida no SQLite ao vivo (HTTP 403 imediato) e polling silencioso de 10s no `DefaultLayout.vue` remove os menus e redireciona automaticamente para `/historico`.
- **[Admin testando o sistema com perfil de especialidade desabilitada]** → `perfil_tipo` no token passa a ser `ESPECIALIDADE`, portanto a UI e o backend espelham fielmente a experiência do usuário daquela especialidade, enquanto `authStore.isAdmin` continua permitindo ao Admin retornar ao perfil `ADMIN` a qualquer momento pelo seletor de perfil no cabeçalho ou no menu **Usuários**.

## Migration Plan

1. Aplicar as alterações no modelo (`src/models/profile.py`), migração (`src/helpers/database_migration_helper.py`), roteadores (`src/routers/perfil.py`, `src/routers/solicitacao.py`) e frontend (`perfis.ts`, `router/index.ts`, `DefaultLayout.vue`, `Perfis.vue`, `InteracoesLec.vue`, `Pacientes.vue`).
2. Validar com testes unitários/integração em SQLite em memória (banco antigo sem coluna e banco novo) e `npm run build` em `frontend/`.
3. Publicar na VM de produção (`10.34.0.202`) apenas os 4 arquivos backend modificados + bundle compilado `src/static/dist/*`, mantendo intactos `health.py`, `version.py`, `auth.py` e `main.py`.
4. Reiniciar `sistemalec.service` e confirmar migração da coluna `acesso_menus_lec` com valor padrão `1` em todos os perfis existentes, `/api/health = healthy`, e endpoints de perfis/solicitações íntegros.
5. **Rollback**: caso necessário, restaurar a versão anterior dos arquivos backend/frontend; a coluna adicional `acesso_menus_lec` com `DEFAULT 1` no SQLite é totalmente inofensiva para versões anteriores.
