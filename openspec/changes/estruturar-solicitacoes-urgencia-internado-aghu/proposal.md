# Proposal

## Why

As telas de inclusão de **Urgência** e **Internado** no menu **Outras Solicitações** atualmente possuem um formulário provisório com poucos campos livres. Para que a equipe responsável consiga efetuar o agendamento diretamente no AGHU sem retrabalho ou dados faltantes, o formulário dessas solicitações precisa espelhar fielmente a tela oficial do AGHUx do HC-UFPE (**Cirurgias / PDT > Agendar Cirurgias / PDT Eletivas e Não Previstas**, `/blococirurgico/agendaProcedimentos.xhtml`), puxando todas as opções dinamicamente do banco de dados do AGHU a cada nova solicitação.

## What Changes

- **Catálogos dinâmicos somente leitura do AGHU (`src/routers/outras_solicitacoes.py`)**: criação de endpoints autenticados para consultar em tempo real (a cada abertura/pesquisa) as opções atualizadas do AGHU:
  - Unidades Cirúrgicas ativas e Salas Cirúrgicas filtradas pela unidade;
  - Especialidades cirúrgicas ativas e Procedimentos Cirúrgicos/PDT filtrados por especialidade (incluindo contaminação, regime SUS, tempo mínimo e flag de lateralidade);
  - Profissionais atuantes na Unidade Cirúrgica selecionada (com função, conselho e número de registro);
  - Tipos de Anestesia ativos (com indicador de necessidade de anestesista);
  - Convênios e Planos ativos (`FAT_CONVENIOS_SAUDE` / `FAT_CONV_SAUDE_PLANOS`);
  - Leitos ativos (`AIN_LEITOS`) e detecção automática de leito/internação ativa (`AIN_INTERNACOES`) ao pesquisar o paciente;
  - Pesquisa de paciente por Prontuário, Código ou Nome (Pesquisa Fonética), retornando dados cadastrais somente leitura;
  - Projetos de Pesquisa ativos (`AEL_PROJETO_PESQUISAS`), busca de CIDs ativos (`AGH_CIDS`) e Necessidades Cirúrgicas/Solicitações Especiais ativas (`MBC_NECESSIDADE_CIRURGICAS`).
- **Formulário estruturado de Urgência e Internado (`frontend/src/views/OutrasSolicitacoesInclusao.vue`)**:
  - Espelhamento dos 4 blocos oficiais de `agendaProcedimentos.xhtml` (**Cirurgia**, **Procedimentos Cirúrgicos**, **Profissionais** e **Anestesias**), mais uma 5ª seção opcional para **Solicitações Especiais / Observações** (que no AGHUx ficam no `panelIntegracoes` liberado após clicar em **Gravar** e são amplamente utilizadas no HC-UFPE para OPME, CME, Farmácia, UTI, Hemocomponentes, etc.).
  - **Caráter de Atendimento** filtrado por submenu: somente **Urgência** e **Emergência** em **Solicitações de Urgência**, e somente **Eletiva** em **Solicitações de Internado** (habilitando o campo opcional **Mutirão** `Sim`/`Não` apenas para `Eletiva`, como no AGHU).
  - **Obrigatoriedade fiel ao AGHU (`*` vermelho)**: apenas os campos com asterisco vermelho no AGHU permanecem obrigatórios; os demais permanecem opcionais.
  - **Descrições de ajuda (`?`) literais do AGHUx**: inclusão de ícone `?` interativo com o texto exato das interrogações extraídas da tela `agendaProcedimentos.xhtml` do HC-UFPE.
  - Validações de formulário e backend compatíveis com o AGHU (incluindo exigência de paciente carregado do AGHU sem edição manual dos dados cadastrais, pelo menos 1 procedimento principal e 1 profissional responsável, e aviso de conferência quando `Tempo Previsto < Tempo Mínimo`).
- **Ação `Formulário Cirurgias / PDT` (canto superior direito) e sincronização via código-fonte HTML (exclusivo `ADMIN`)**:
  - Botão discreto no canto superior direito das páginas de **Urgência** e **Internado** que, ao clicar, pergunta: *"O formulário não está representando corretamente o menu Cirurgias / PDT > Agendar Cirurgias / PDT Eletivas e Não Previstas?"*
  - Em caso de **Sim**:
    - Para usuários **não-ADMIN**: exibe a orientação *"Solicite ao ADMIN o upload do código-fonte da página"* acompanhada das instruções de como o ADMIN deve obter o código-fonte do frame no AGHU e realizar o upload (sem exibir o controle de upload).
    - Para usuários **`ADMIN`**: exibe o passo a passo de 3 cliques no AGHU (*Exibir código-fonte do frame → Salvar `.html`*) e permite fazer upload do arquivo `.html`, comparando-o automaticamente com o formulário atual (identificando alterações de asteriscos `*`, textos `?`, opções fixas e eventuais campos novos/removidos) e aplicando as atualizações de `*`, `?` e opções fixas em 1 clique (com persistência em SQLite e opção de restaurar o padrão AGHUx `10.65.150`).
- **Acompanhamento e ações no padrão de Substituição LEC**:
  - Preservação integral da seção de acompanhamento (**Solicitações Pendentes** com edição antes da aprovação, **Aprovar** e **Rejeitar** com justificativa obrigatória; **Solicitações Concluídas** com **Solicitar Exclusão** gerando alerta para solicitações aprovadas), atualizando a tabela/cards e o detalhamento da solicitação para exibir de forma clara todos os blocos preenchidos (Cirurgia, Procedimentos, Profissionais, Anestesias e Solicitações Especiais), inclusive permitindo recarregar todos os blocos ao editar uma solicitação pendente.

## Capabilities

### New Capabilities
- `solicitacoes-urgencia-internado-aghu`: Formulário dinâmico espelhado na tela AGHUx *Agendar Cirurgias / PDT Eletivas e Não Previstas* (`agendaProcedimentos.xhtml`), catálogos somente leitura em tempo real do AGHU, regras de Caráter de Atendimento por categoria (`URGENCIA` vs `INTERNADO`), obrigatoriedade fiel, tooltips literais (`?`) e fluxo completo de acompanhamento/edição/aprovação/exclusão.

### Modified Capabilities
<!-- Nenhuma capability existente em openspec/specs/ tem requisito alterado -->

## Impact

- **Backend**: [src/routers/outras_solicitacoes.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/outras_solicitacoes.py) (novos endpoints `GET /api/outras-solicitacoes/aghu/*` estritamente read-only no PostgreSQL do AGHU + validação estruturada no `POST`/`PUT` de `URGENCIA` e `INTERNADO` armazenando todos os blocos em `dados_json`, sem alteração de schema SQLite).
- **Frontend**: [frontend/src/views/OutrasSolicitacoesInclusao.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/OutrasSolicitacoesInclusao.vue) (reestruturação completa do formulário com os 4 blocos do AGHU + seção opcional de Solicitações Especiais, tooltips `?`, autocompletes dinâmicos e visualização detalhada no acompanhamento).
- **Banco de Dados**: Nenhuma escrita no AGHU (estritamente somente leitura); nenhuma migração necessária no SQLite (`outras_solicitacoes.dados_json` já suporta payload estruturado extensível).
- **Segurança / Acesso**: Mantido acesso restrito ao perfil `ADMIN` (com ícone de reloginho em estruturação), conforme diretriz vigente do menu **Outras Solicitações**.
