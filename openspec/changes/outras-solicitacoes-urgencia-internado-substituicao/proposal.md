# Proposal

## Why

O fluxo cirúrgico do hospital demanda o gerenciamento estruturado de três tipos de solicitações que ficam fora da fila eletiva padrão de `Solicitações LEC`: inclusões cirúrgicas de **Urgência**, inclusões de pacientes **Internados** (ambas exigindo inclusão pela equipe responsável no AGHU) e **Substituição LEC** (troca de paciente em cirurgia agendada por outro que já possui Aviso Cirúrgico no Sistema LEC). Centralizar esses três fluxos em um novo menu **`Outras Solicitações`** — inicialmente restrito ao perfil `ADMIN` com ícone de reloginho enquanto os campos definitivos e a equipe executora são validados — permite estruturar o acompanhamento, alertas, aprovações, exclusões pós-aprovação e histórico sem interferir nos fluxos já em produção.

## What Changes

- **Novo menu expansível `Outras Solicitações` na barra lateral (restrito inicialmente a `ADMIN`)**:
  - Exibido na barra lateral com ícone de reloginho (`ClockIcon` âmbar pulsante, indicando desenvolvimento/aguardando liberação) e acessível inicialmente apenas para o perfil `ADMIN`.
  - Ao clicar em **`Outras Solicitações`**, expande 3 submenus:
    1. **`Urgência`** (`/outras-solicitacoes/urgencia`)
    2. **`Internado`** (`/outras-solicitacoes/internado`)
    3. **`Substituição LEC`** (`/outras-solicitacoes/substituicao-lec`)
  - Contadores de alertas (badge vermelho) para solicitações pendentes no menu pai e em cada submenu, isolados dos badges de `Solicitações LEC` e `Jornada Pré-operatória`.
- **Estrutura dos submenus `Urgência` e `Internado` (inicialmente idênticos e com campos extensíveis)**:
  - **Seção 1 — `Nova Solicitação de Inclusão (de Urgência / de Internado)`**: formulário dedicado exclusivamente a solicitações de inclusão para registro no AGHU, com estrutura base extensível (`dados_json` + campos básicos como prontuário com busca no AGHU, especialidade, procedimento, profissional responsável, lateralidade e justificativa/observações), pronto para ajustes nos campos assim que definidos.
  - **Seção 2 — `Acompanhamento das Solicitações de Inclusão (de Urgência / de Internado)`**:
    - Subseção **`Solicitações Pendentes`**: permite **Editar** a solicitação enquanto não aprovada, além das ações **`Aprovar`** e **`Rejeitar`** (com justificativa/confirmação) pela equipe responsável.
    - Subseção **`Solicitações Concluídas`**: exibe solicitações aprovadas, rejeitadas e canceladas; exclusivamente nas solicitações **Aprovadas**, disponibiliza a ação **`Solicitar Exclusão`**, gerando um novo alerta pendente de exclusão para a equipe tratar em `Solicitações Pendentes`.
- **Estrutura simplificada do submenu `Substituição LEC` com leitura no AGHU**:
  - **Seção 1 — `Nova Solicitação de Substituição LEC`**:
    - **Paciente a ser Substituído (Predecessor)**: busca por prontuário no AGHU (`agh.aip_pacientes`) preenchendo automaticamente **Nome** (com suporte a nome social), **Data de Nascimento** e **Nome da Mãe**; consulta automaticamente procedimentos agendados no AGHU (`agh.mbc_cirurgias`) para a **data atual ou data posterior** (`>= hoje`), exibindo **ID**, **Nome do procedimento**, **Data** e **Horário**:
      - Se houver 1 procedimento agendado, seleciona-o automaticamente;
      - Se houver mais de 1 procedimento agendado, permite ao usuário selecionar qual será substituído;
      - Se não houver procedimento agendado no AGHU, exibe aviso informativo claro e **permite prosseguir mesmo assim**.
    - **Paciente Substituto**: busca por prontuário no AGHU preenchendo automaticamente **Nome**, **Data de Nascimento** e **Nome da Mãe**, com destaque visual reforçando que o procedimento deste paciente substituto **já deve possuir o Aviso Cirúrgico feito no Sistema LEC**.
  - **Seção 2 — `Acompanhamento das Solicitações de Substituição LEC`**: subseções **`Solicitações Pendentes`** (com Editar, Aprovar e Rejeitar) e **`Solicitações Concluídas`** (com Solicitar Exclusão nas aprovadas).
- **Rastreamento no `Histórico` e isolamento de contadores**:
  - Todos os eventos (`Solicitação`, `Edição`, `Resposta` de Aprovação/Rejeição e `Exclusão`) são registrados no `Histórico` com `Origem / Menu = Outras Solicitações`, sem contaminar os contadores de `Solicitações LEC`.

## Capabilities

### New Capabilities
- `outras-solicitacoes-menu-e-fluxos`: Menu expansível `Outras Solicitações` (Urgência, Internado e Substituição LEC) com visibilidade inicial `ADMIN` + ícone de reloginho, fluxos de inclusão/aprovação/rejeição/edição/exclusão pós-aprovação, busca automática de pacientes e cirurgias futuras no AGHU para `Substituição LEC`, badges de alerta isolados e registro no `Histórico`.

### Modified Capabilities
<!-- Nenhuma spec arquivada em openspec/specs/ é alterada diretamente -->

## Impact

- **Backend**:
  - Novo modelo SQLite `src/models/outra_solicitacao.py` (`outras_solicitacoes`, com suporte a `dados_json` extensível para futuros campos de Urgência/Internado e metadados de Substituição LEC).
  - Novo roteador `src/routers/outras_solicitacoes.py` (endpoints de CRUD, aprovação/rejeição, solicitação de exclusão pós-aprovação, contagem de alertas por submenu e consulta somente leitura ao AGHU para dados do paciente e cirurgias agendadas `>= hoje`).
  - Atualizações em `src/main.py` (registro do modelo e router) e `src/routers/solicitacao.py` (exclusão de `Outras Solicitações` do contador `/pendentes-resumo` de `Solicitações LEC`).
- **Frontend**:
  - `frontend/src/layouts/DefaultLayout.vue`: novo menu expansível `Outras Solicitações` com ícone de reloginho, visibilidade inicial `ADMIN`, 3 submenus e badges de alerta.
  - `frontend/src/router/index.ts`: novas rotas `/outras-solicitacoes/urgencia`, `/outras-solicitacoes/internado` e `/outras-solicitacoes/substituicao-lec` com guard `ADMIN`.
  - Novas views/componentes: `frontend/src/views/OutrasSolicitacoesInclusao.vue` (reutilizada por `Urgência` e `Internado` via prop/rota) e `frontend/src/views/SubstituicaoLec.vue`.
  - `frontend/src/views/Historico.vue`: inclusão de `Outras Solicitações` no filtro `Origem / Menu` e dos novos tipos de ação no filtro `Ação`.
