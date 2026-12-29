# Proposal

## Why

Atualmente, os usuários do Comunicação Cirúrgica não dispõem de um canal interno rastreável para enviar demandas, dúvidas ou solicitações de suporte diretamente aos perfis **Admin** ou **Gestão LEC** com registro de atendimento e auditoria no **Histórico**. A criação do módulo **Suporte** centraliza essa comunicação dentro do próprio sistema, com controle de fila por perfil destinatário, alertas de pendência e rastreabilidade completa.

## What Changes

- **Novo módulo `Suporte` na barra lateral (abaixo de `Usuários`)**: Disponível para todos os usuários autenticados (em todos os perfis), com rota própria `/suporte`.
- **Envio de solicitações de suporte**:
  - Perfis comuns (`Especialidade`, `EPO Generalista`, `Bloco Cirúrgico`, `Nenhum`/`Observador`): escolhem o perfil destinatário (**Admin** ou **Gestão LEC**) e escrevem uma mensagem em campo aberto.
  - Perfil **Gestão LEC**: pode enviar solicitação de suporte **sempre destinada ao perfil Admin**.
  - Perfil **Admin**: não pode enviar solicitações, atuando exclusivamente no atendimento das demandas destinadas ao Admin e no acompanhamento das demandas destinadas à Gestão LEC.
- **Acompanhamento de solicitações enviadas pelo próprio perfil**:
  - Todos os perfis (exceto **Admin**) acompanham exclusivamente as solicitações enviadas pelos usuários do **respectivo perfil específico** (cada especialidade visualiza apenas as solicitações feitas pela sua própria especialidade, nunca de outras especialidades), ordenadas de cima para baixo **da mais recente para a mais antiga**.
- **Atendimento, transferência e acompanhamento para `Admin` e `Gestão LEC`**:
  - **Admin** e **Gestão LEC** acompanham as solicitações destinadas ao respectivo perfil, podendo indicar **Atendida** ou **Não atendida** e registrar um **comentário de resposta** (**obrigatório** em caso de não atendimento; opcional em caso de atendimento).
  - **Transferência bidirecional (`Gestão LEC ⇄ Admin`)**: solicitações pendentes destinadas à **Gestão LEC** podem ser transferidas por ela para o **Admin**, e solicitações pendentes destinadas ao **Admin** (desde que não tenham sido originadas pela própria Gestão LEC) podem ser transferidas pelo Admin para a **Gestão LEC**, com campo opcional de comentário e registro completo do histórico de transferências no card e no menu **Histórico**.
  - **Admin** pode também acompanhar (em modo de visualização) as solicitações enviadas para a **Gestão LEC**, **sem** que as pendentes da Gestão LEC gerem alerta para o perfil Admin.
  - Ordenação das filas de atendimento/acompanhamento:
    - **Pendentes**: de cima para baixo, **da mais antiga para a mais recente**.
    - **Respondidas**: de cima para baixo, **da mais recente para a mais antiga**.
- **Alertas vermelhos na barra lateral**:
  - Exibir badge vermelho ao lado do menu **Suporte** para os perfis **Admin** e **Gestão LEC** indicando exatamente a quantidade de solicitações **pendentes** enviadas para o **respectivo perfil ativo**.
- **Auditoria no menu `Histórico`**:
  - Registrar tanto a abertura da solicitação quanto a resposta (atendida / não atendida) no Histórico como originárias do menu **Suporte** (`origem_menu = "Suporte"`), com filtros dedicados e sem interferir no contador de pendências do menu `Solicitações LEC`.

## Capabilities

### New Capabilities
- `suporte-solicitacoes-respostas`: Canal interno de Suporte com envio direcionado (`Admin` ou `Gestão LEC`), acompanhamento por perfil, atendimento com comentário obrigatório em não atendimento, ordenação específica por fila, alertas vermelhos individuais por perfil destinatário e registro no Histórico com origem `Suporte`.

### Modified Capabilities
<!-- Nenhuma spec existente em openspec/specs/ tem requisito alterado -->

## Impact

- **Backend**:
  - Novo modelo SQLite [suporte.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/models/suporte.py) (`suporte_solicitacoes`, criado automaticamente sem exigir alteração no `main.py` gerenciado pela TI).
  - Novo router [suporte.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/suporte.py) (prefixo `/suporte`, acoplado em [admin.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/admin.py) sob `/api/suporte/*` para compatibilidade total sem tocar em `src/main.py`).
  - Ajuste pontual em [solicitacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/solicitacao.py) (`/pendentes-resumo`) para excluir `origem_menu = "Suporte"` do contador de `Solicitações LEC`.
- **Frontend**:
  - Nova view [Suporte.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/Suporte.vue).
  - Atualizações em [DefaultLayout.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/layouts/DefaultLayout.vue) (item `Suporte` abaixo de `Usuários` + badge vermelho por perfil), [index.ts](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/router/index.ts) (rota `/suporte` liberada a todos os perfis autenticados) e [Historico.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/Historico.vue) (origem `Suporte`, ação `Solicitação de Suporte` e vinculação de resposta).
- **Banco AGHU (PostgreSQL)**: Nenhuma interação (módulo 100% no SQLite local).
