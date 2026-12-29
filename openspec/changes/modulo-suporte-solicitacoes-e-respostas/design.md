# Design

## Context

Veja [proposal.md](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/openspec/changes/modulo-suporte-solicitacoes-e-respostas/proposal.md) para a motivação e escopo.
O sistema é um monólito FastAPI + SQLite (`app.db`) + Vue 3 / TypeScript / Tailwind, com restrição operacional de **não alterar arquivos gerenciados pela TI na VM de produção** (`src/main.py`, `src/auth/auth.py`, `src/routers/health.py`, `src/version.py`). Na VM (`10.34.0.202`), `src/main.py` já registra `app.include_router(admin.router)` com prefixo `/api` e executa `Base.metadata.create_all` no `lifespan`.

## Goals / Non-Goals

**Goals:**
- Implementar o ciclo completo do módulo **Suporte** (envio, acompanhamento, atendimento, alertas por perfil destinatário e auditoria no Histórico) de forma limpa, segura e 100% compatível com o deploy sem alteração de `src/main.py`.
- Garantir isolamento rigoroso de permissões no backend (perfil ativo extraído do JWT + validação de envio/resposta).
- Evitar vazamento de pendências de Suporte para o contador de `Solicitações LEC` (`/api/solicitacoes/pendentes-resumo`).

**Non-Goals:**
- Chat em tempo real/múltiplas réplicas em thread (cada solicitação possui abertura + 1 resposta conclusiva `Atendida` ou `Não atendida` com comentário).
- Envio de e-mails ou notificações push externas.
- Interação com o banco AGHU (PostgreSQL).

## Decisions

### 1. Modelo de dados dedicado `suporte_solicitacoes` em SQLite
- **Decisão**: Criar `src/models/suporte.py` com a classe ORM `SuporteSolicitacao(Base)` mapeada para `suporte_solicitacoes`:
  - `id` (`String`, PK, 8 chars)
  - `perfil_origem_id` (`String`, not null, index) — ID do perfil ativo solicitante (ex.: `GESTAO_LEC`, `CIRURGIA_PLASTICA`, `EPO_GENERALISTA`, `BLOCO_CIRURGICO`, `NENHUM`)
  - `perfil_origem_nome` (`String`, not null) — nome legível do perfil solicitante
  - `perfil_origem_tipo` (`String`, not null) — tipo do perfil (`GESTAO_LEC`, `ESPECIALIDADE`, `EPO_GENERALISTA`, `BLOCO_CIRURGICO`, `NENHUM`, `OBSERVADOR`)
  - `especialidade_origem` (`String`, nullable) — especialidade associada quando `ESPECIALIDADE`
  - `usuario_solicitante` (`String`, not null) — login do usuário que enviou
  - `perfil_destino` (`String`, not null, index) — `"ADMIN"` ou `"GESTAO_LEC"`
  - `mensagem` (`Text`, not null)
  - `status` (`String`, not null, default `"PENDENTE"`, index) — `"PENDENTE"` | `"ATENDIDA"` | `"NAO_ATENDIDA"`
  - `data_criacao` (`String`, not null) — `YYYY-MM-DD HH:MM:SS`
  - `usuario_resposta` (`String`, nullable)
  - `perfil_resposta` (`String`, nullable) — `"Admin"` ou `"Gestão LEC"`
  - `data_resposta` (`String`, nullable) — `YYYY-MM-DD HH:MM:SS`
  - `comentario_resposta` (`Text`, nullable)
  - `transferencias_json` (`Text`, nullable) — lista JSON cronológica de transferências (`[{de, para, usuario, perfil, data, comentario}]`)
  - `historico_solicitacao_id` (`String`, nullable) — referência ao registro `Solicitacao` criado no Histórico para atualizar o status da linha original ao responder.
- **Criação idempotente sem tocar `main.py`**: Além do registro em `Base.metadata`, incluir helper `_garantir_tabela_suporte(db)` executando `CREATE TABLE IF NOT EXISTS suporte_solicitacoes (...)` na primeira chamada (mesmo padrão validado nas tabelas da Jornada Pré-operatória).
- **Alternativa considerada**: Armazenar apenas dentro da tabela `solicitacoes`. Rejeitada porque `solicitacoes` é voltada a histórico/procedimentos com paciente obrigatório conceitualmente e mistura eventos de solicitação/resposta, dificultando consultas eficientes de fila por `perfil_origem_id`, `perfil_destino` e `status`.

### 2. Registro do router `/api/suporte/*` sem modificar `src/main.py`
- **Decisão**: Criar `src/routers/suporte.py` com `router = APIRouter(prefix="/suporte", tags=["Suporte"], dependencies=[Depends(auth_handler.decode_token)])` e montá-lo dentro de `src/routers/admin.py` (que já possui `prefix="/api"` e já é incluído pelo `src/main.py` da TI) via `router.include_router(suporte_router)`. Assim todos os endpoints ficam disponíveis exatamente em `/api/suporte/...`:
  - `GET /api/suporte/alertas/count` — retorna `{"count": N, "perfil_ativo_tipo": ...}` contando apenas `status == "PENDENTE"` onde `perfil_destino == perfil_ativo_tipo` (apenas para `ADMIN` ou `GESTAO_LEC`; retorna `0` para os demais perfis; para `ADMIN`, **nunca** conta pendências de `GESTAO_LEC`).
  - `GET /api/suporte/solicitacoes` — retorna payload estruturado conforme o perfil ativo no JWT:
    - `perfil_ativo`: `{id, nome, tipo, especialidade}`
    - `enviadas_meu_perfil`: lista (para todos exceto `ADMIN`) filtrada por `perfil_origem_id == perfil_ativo_id`, ordenada `data_criacao DESC`
    - `recebidas_pendentes`: lista (para `ADMIN` -> destino `ADMIN`; para `GESTAO_LEC` -> destino `GESTAO_LEC`), ordenada `data_criacao ASC`
    - `recebidas_respondidas`: lista (para `ADMIN` -> destino `ADMIN`; para `GESTAO_LEC` -> destino `GESTAO_LEC`), ordenada `data_resposta DESC, data_criacao DESC`
    - `acompanhamento_gestao_lec_pendentes`: lista (exclusiva para `ADMIN`, destino `GESTAO_LEC`), ordenada `data_criacao ASC`
    - `acompanhamento_gestao_lec_respondidas`: lista (exclusiva para `ADMIN`, destino `GESTAO_LEC`), ordenada `data_resposta DESC, data_criacao DESC`
  - `POST /api/suporte/solicitacoes` — valida que o perfil ativo **não** é `ADMIN` (`403`), que `GESTAO_LEC` só envia para `ADMIN` (`400`), que `mensagem` não está vazia (`400`), grava em `suporte_solicitacoes` e registra evento `SOLICITACAO` no Histórico (`origem_menu="Suporte"`, `tipo="SUPORTE_SOLICITACAO"`).
  - `POST /api/suporte/solicitacoes/{id}/responder` — valida que a solicitação existe (`404`), está `PENDENTE` (`400`), que o perfil ativo corresponde exatamente ao `perfil_destino` (`403`), que `decisao` é `"ATENDIDA"` ou `"NAO_ATENDIDA"` (`400`), e que `comentario_resposta` é obrigatório quando `decisao == "NAO_ATENDIDA"` (`400`); atualiza `suporte_solicitacoes`, atualiza o status do registro original no Histórico (`APROVADO`/`REJEITADO`) e registra evento `RESPOSTA` no Histórico (`origem_menu="Suporte"`, `tipo="SUPORTE_SOLICITACAO"`).
  - `POST /api/suporte/solicitacoes/{id}/transferir` — valida que a solicitação existe (`404`), está `PENDENTE` (`400`), que o perfil ativo corresponde ao `perfil_destino` atual (`403`), define o destino oposto (`GESTAO_LEC -> ADMIN` ou `ADMIN -> GESTAO_LEC`), bloqueia transferência para `GESTAO_LEC` se `perfil_origem_tipo == "GESTAO_LEC"` (`400`), registra o item em `transferencias_json` (com comentário opcional), atualiza `perfil_destino` e grava evento `ALTERACAO` no Histórico (`origem_menu="Suporte"`, `tipo="SUPORTE_TRANSFERENCIA"`).
- **Resolução confiável do perfil ativo no backend**: Extrair `perfil_id`, `perfil_tipo`, `especialidade` do token JWT (sempre atualizado pelo `/api/perfis/ativar`), consultando `Profile` no SQLite para resolver `perfil_nome` exato quando não estiver no token (com fallbacks para perfis virtuais `EPO_GENERALISTA`, `BLOCO_CIRURGICO`, `NENHUM`, `OBSERVADOR`).
- **Alternativa considerada**: Alterar `src/main.py` na VM. Rejeitada para respeitar a fronteira de arquivos mantidos pela TI.

### 3. Integração limpa com `Solicitações LEC` e `Histórico`
- **Decisão**:
  - Em `src/routers/solicitacao.py` (`GET /api/solicitacoes/pendentes-resumo`): incluir `"Suporte"` na cláusula `Solicitacao.origem_menu.notin_(["Navegação", "Jornada Pré-operatória", "Outras Solicitações", "Suporte"])`.
  - Nos eventos de Histórico gerados pelo Suporte (`origem_menu = "Suporte"`, `tipo = "SUPORTE_SOLICITACAO"`):
    - Gravar `especialidade = especialidade_origem or "—"` para que usuários de perfis `ESPECIALIDADE` visualizem suas solicitações e respostas de Suporte no menu `Histórico` (respeitando o filtro automático por especialidade do `Historico.vue`).
    - Na resposta, gravar detalhes iniciando com `Atendeu a solicitação #<id>` ou `Não atendeu a solicitação #<id>` e estender `extrairSolicitacaoAlvoResposta` em `Historico.vue` para reconhecer `Atendeu|Não atendeu`, exibindo o selo `Resp. #<id>` e o card de solicitação avaliada com textos `Solicitação Atendida` / `Solicitação Não Atendida` quando `origem_menu === 'Suporte'`.
    - Adicionar opção `Suporte` em `Origem / Menu` e `Solicitação de Suporte` (`SUPORTE_SOLICITACAO`) em `Ação` no `Historico.vue`.

### 4. Estrutura da interface `Suporte.vue` por perfil
- **Perfis comuns (`ESPECIALIDADE`, `EPO_GENERALISTA`, `BLOCO_CIRURGICO`, `NENHUM`/`OBSERVADOR`)**:
  - Card superior: Formulário de nova solicitação (seletor de destinatário `Admin` ou `Gestão LEC` + textarea de mensagem + botão enviar).
  - Card inferior: **Solicitações enviadas pelo meu perfil** (mais recente → mais antiga), com filtro rápido por status/texto e exibição completa da mensagem e da resposta (quando houver).
- **Perfil `GESTAO_LEC`**:
  - Abas claras no topo:
    1. **Recebidas — Gestão LEC** (com sub-abas **Pendentes** `[badge vermelho]` ordenada mais antiga → mais recente e **Respondidas** ordenada mais recente → mais antiga; cada pendente permite clicar em **Atender** ou **Não atender** abrindo modal com comentário — opcional para Atendida, obrigatório para Não atendida).
    2. **Enviar / Minhas solicitações ao Admin**: formulário com destinatário fixo em **Admin** + lista das solicitações enviadas pela **Gestão LEC** (mais recente → mais antiga).
- **Perfil `ADMIN`**:
  - Sem formulário de envio.
  - Abas claras no topo:
    1. **Recebidas — Admin** (com sub-abas **Pendentes** `[badge vermelho]` mais antiga → mais recente com ações **Atender** / **Não atender** e **Respondidas** mais recente → mais antiga).
    2. **Acompanhamento — Enviadas para Gestão LEC** (com sub-abas **Pendentes** `[badge neutro/informativo, sem alerta para Admin]` mais antiga → mais recente e **Respondidas** mais recente → mais antiga, em modo somente acompanhamento).
- Ao trocar o perfil ativo no switcher do cabeçalho (ex.: `Admin` ➔ `Gestão LEC` ➔ `Especialidade`), um `watch(() => perfisStore.perfilAtivoId)` em `Suporte.vue` recarrega os dados e ajusta automaticamente a aba padrão do perfil, e o `DefaultLayout.vue` recarrega `/api/suporte/alertas/count`.

## Risks / Trade-offs

- **[Admin tentando responder solicitação da Gestão LEC sem trocar de perfil]** → O botão de responder não é exibido na aba de acompanhamento da Gestão LEC (e o backend bloqueia com `403`), deixando claro que o perfil Admin apenas acompanha essa fila; caso queira atuar como Gestão LEC, o Admin pode alternar o perfil no seletor superior.
- **[Usuários com perfil `NENHUM`/`OBSERVADOR` ou `BLOCO_CIRURGICO` bloqueados pelo router guard]** → **Mitigação**: Atualizar explicitamente `frontend/src/router/index.ts` para liberar `/suporte` junto com `/perfis`.
- **[Pendências de Suporte inflando badge de `Solicitações LEC`]** → **Mitigação**: Atualizar a exclusão `notin_` em `src/routers/solicitacao.py` (`/pendentes-resumo`) e validar em teste unitário/smoke test.

## Migration Plan

1. A tabela `suporte_solicitacoes` é criada automaticamente (tanto via `Base.metadata.create_all` quanto via `_garantir_tabela_suporte` idempotente).
2. Deploy envia `src/models/suporte.py`, `src/routers/suporte.py`, `src/routers/admin.py`, `src/routers/solicitacao.py` e o bundle `src/static/dist/*`, sem modificar nenhum arquivo da TI (`main.py`, `auth.py`, `health.py`, `version.py`).
3. Rollback simples removendo o include em `admin.py`, restaurando `solicitacao.py` e o bundle anterior (a tabela `suporte_solicitacoes` permanece inofensiva no SQLite).
