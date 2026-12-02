# Spec Delta

## Purpose

Estruturar as solicitações de inclusão cirúrgica dos submenus **Urgência** e **Internado** do menu **Outras Solicitações** de forma fiel à tela oficial do AGHUx do HC-UFPE (**Cirurgias / PDT > Agendar Cirurgias / PDT Eletivas e Não Previstas**, `/blococirurgico/agendaProcedimentos.xhtml`), com catálogos dinâmicos atualizados em tempo real a partir do banco somente leitura do AGHU, obrigatoriedade exata dos campos, descrições literais das interrogações (`?`) e fluxo de acompanhamento idêntico ao submenu **Solicitações de Substituição LEC**.

## ADDED Requirements

### Requirement: Catálogos dinâmicos atualizados do AGHU a cada nova solicitação
O sistema SHALL consultar em tempo real (em modo somente leitura) o banco de dados do AGHU a cada abertura de tela, nova solicitação ou pesquisa nos campos de seleção/autocomplete, garantindo que todas as opções disponíveis reflitam os cadastros ativos atuais do hospital:
- **Unidade Cirúrgica**: unidades funcionais com salas cirúrgicas ativas;
- **Sala Cirúrgica**: salas ativas filtradas pela Unidade Cirúrgica selecionada;
- **Especialidade**: especialidades ativas vinculadas a procedimentos cirúrgicos;
- **Procedimento Cirúrgico**: procedimentos ativos filtrados pela Especialidade selecionada, incluindo código, descrição, classificação de contaminação, regime SUS, tempo mínimo e indicador de lateralidade;
- **Profissional**: profissionais ativos que atuam na Unidade Cirúrgica selecionada, incluindo sigla da função, descrição da função, nome, conselho e número de registro;
- **Anestesia**: tipos de anestesia ativos, incluindo indicador de necessidade de anestesista;
- **Convênio/Plano**: convênios e planos de saúde ativos, com código do convênio e código do plano;
- **Leito**: leitos ativos do hospital, com preenchimento automático do leito atual quando o paciente pesquisado estiver internado;
- **Projeto de Pesquisa**: projetos de pesquisa ativos (quando existirem);
- **CID**: códigos e descrições ativos da tabela de CIDs;
- **Solicitações Especiais (pós-Gravar do AGHU)**: necessidades cirúrgicas ativas, incluindo indicação de obrigatoriedade de descrição complementar.

#### Scenario: Carregamento de opções atualizadas ao iniciar nova solicitação
- **WHEN** o usuário acessa o submenu **Urgência** ou **Internado** (ou inicia uma nova solicitação)
- **THEN** o sistema consulta o AGHU em tempo real e popula os seletores de Unidade Cirúrgica, Especialidade, Convênio/Plano, Tipos de Anestesia, Projetos de Pesquisa e Necessidades Cirúrgicas com os registros ativos atuais

#### Scenario: Filtros dependentes da Unidade Cirúrgica e da Especialidade
- **WHEN** o usuário seleciona uma **Unidade Cirúrgica**
- **THEN** o sistema habilita e carrega dinamicamente as **Salas Cirúrgicas** e os **Profissionais** ativos vinculados àquela unidade
- **AND WHEN** o usuário seleciona uma **Especialidade** no bloco **Cirurgia**
- **THEN** o sistema pré-preenche a **Especialidade** do bloco **Procedimentos Cirúrgicos** e habilita a busca de **Procedimentos Cirúrgicos** daquela especialidade

### Requirement: Pesquisa somente leitura de paciente no AGHU (Prontuário, Código ou Pesquisa Fonética)
O sistema SHALL permitir localizar o paciente no AGHU por **Prontuário**, **Código** do paciente ou **Pesquisa Fonética** (por nome), preenchendo automaticamente os dados cadastrais (**Nome**, **Data de Nascimento**, **Nome da Mãe**, **Prontuário** e **Código**) em modo estritamente somente leitura (não editáveis manualmente) e preenchendo automaticamente o campo **Leito** quando o paciente possuir internação ativa no AGHU.

#### Scenario: Busca por prontuário de paciente internado
- **WHEN** o usuário informa um prontuário válido de um paciente com internação ativa no AGHU
- **THEN** o sistema preenche Nome (respeitando Nome Social quando aplicável), Data de Nascimento, Nome da Mãe, Código e o Leito atual em campos cadastrais bloqueados para edição manual

#### Scenario: Busca por nome (Pesquisa Fonética)
- **WHEN** o usuário aciona **Pesquisa Fonética** e digita parte do nome do paciente
- **THEN** o sistema exibe os pacientes correspondentes do AGHU com prontuário, nome, data de nascimento e nome da mãe, e ao selecionar um paciente preenche o bloco de identificação do paciente e eventual leito ativo

### Requirement: Regras de Caráter de Atendimento por submenu (Urgência vs Internado)
O sistema SHALL restringir as opções do campo obrigatório **Caráter de Atendimento** de acordo com o submenu selecionado, validando a regra tanto no frontend quanto no backend:
- No submenu **Urgência**: permitir exclusivamente **Urgência** e **Emergência**, mantendo o campo opcional **Mutirão** desabilitado.
- No submenu **Internado**: permitir exclusivamente **Eletiva** (pré-selecionada), habilitando o campo opcional **Mutirão** (`Sim` / `Não`), conforme comportamento do AGHUx.

#### Scenario: Opções de Caráter de Atendimento no submenu Urgência
- **WHEN** o usuário abre o submenu **Outras Solicitações > Urgência**
- **THEN** o campo **Caráter de Atendimento** exibe apenas as opções **Urgência** e **Emergência**, e o campo **Mutirão** permanece desabilitado

#### Scenario: Opções de Caráter de Atendimento no submenu Internado
- **WHEN** o usuário abre o submenu **Outras Solicitações > Internado**
- **THEN** o campo **Caráter de Atendimento** exibe apenas a opção **Eletiva** (já selecionada), e o campo opcional **Mutirão** (`Sim` / `Não`) fica habilitado

#### Scenario: Rejeição no backend de caráter incompatível com a categoria
- **WHEN** uma requisição `POST` ou `PUT` tenta salvar uma solicitação de categoria `URGENCIA` com caráter `Eletiva`, ou de categoria `INTERNADO` com caráter `Urgência` ou `Emergência`
- **THEN** o backend retorna HTTP `400` informando a incompatibilidade entre categoria e caráter de atendimento

### Requirement: Campos, blocos e obrigatoriedade fiéis à tela AGHUx `agendaProcedimentos.xhtml`
O sistema SHALL estruturar o formulário nos 4 blocos oficiais da tela **Agendar Cirurgias / PDT Eletivas e Não Previstas** do AGHUx (`10.65.150`), mantendo obrigatoriedade (asterisco vermelho `*`) **exclusivamente** nos campos obrigatórios do AGHU e mantendo os demais campos opcionais:
1. **Cirurgia**:
   - **Obrigatórios (`*`)**: `Unidade Cirúrgica`, `Especialidade`, `Data Cirurgia`, `Hora Início`, `Tempo Previsto`, `Convênio/Plano`, `Origem Paciente` (`Ambulatório` / `Internação`), `Caráter de Atendimento`, `Prontuário` (paciente carregado do AGHU).
   - **Opcionais (sem `*`)**: `Sala Cirúrgica`, `Projeto de Pesquisa`, `Código do Convênio` e `Código do Plano` (sincronizados bidirecionalmente com `Convênio/Plano`), `Mutirão` (`Sim` / `Não`), `Agenda` (informativo/somente leitura — número gerado pelo AGHU), `Leito`.
2. **Procedimentos Cirúrgicos**:
   - Campos para inclusão na lista (sem `*` individual no cabeçalho, exceto **Quantidade** ao editar que exige valor `>= 1`): `Especialidade`, `Procedimento Cirúrgico`, checkbox `Principal` (marcado por padrão para o 1º item), `Lado` (`Direito`, `Esquerdo`, `Bilateral`, `Não se aplica`) e `CID`.
   - Tabela de itens com colunas espelhando o AGHU (`Principal`, `Código`, `Esp.`, `Descrição`, `Lado`, `Contaminação`, `Regime SUS`, `Tempo Mínimo`, `Qtd.`, `CID`, `Ação`) permitindo alterar quantidade, alterar lado, definir principal e excluir item.
   - Ao enviar a solicitação, exige ao menos 1 procedimento cirúrgico principal na lista e exibe confirmação não bloqueante caso `Tempo Previsto` seja menor que o maior `Tempo Mínimo` cadastrado no AGHU para os procedimentos informados.
3. **Profissionais**:
   - Campo `Profissional` (sem `*` individual, habilitado após seleção da Unidade Cirúrgica) com adição à tabela espelhando o AGHU (`Responsável`, `Sigla`, `Função`, `Profissional`, `Conselho`, `Nro. Reg`, `Ação`), garantindo seleção exclusiva de 1 profissional **Responsável**.
   - Ao enviar a solicitação, exige ao menos 1 profissional marcado como **Responsável** na lista.
4. **Anestesias**:
   - Campo opcional `Anestesia` (sem `*`) com adição de 0, 1 ou mais tipos à tabela (`Código`, `Anestesia`, `Necessita Anestesista`, `Ação`).
5. **Solicitações Especiais e Observações (Opcional — integração pós-Gravar do AGHU)**:
   - Seção opcional (sem `*`) permitindo vincular 0, 1 ou mais itens de necessidades cirúrgicas ativas do AGHU (ex.: OPME, Instrumentais CME, Descartáveis Farmácia, UTI, Arco Cirúrgico, Torre de Vídeo, Hemocomponentes, etc.), exigindo descrição apenas para itens configurados com descrição obrigatória no AGHU, além de campo opcional de observações livres.

#### Scenario: Bloqueio de envio quando faltar campo obrigatório do AGHU
- **WHEN** o usuário tenta enviar a solicitação deixando vazio qualquer campo marcado com asterisco vermelho (`*`), ou sem paciente carregado do AGHU, ou sem procedimento principal, ou sem profissional responsável
- **THEN** o sistema impede o envio e informa claramente qual campo ou bloco obrigatório precisa ser preenchido

#### Scenario: Envio bem-sucedido com campos opcionais em branco
- **WHEN** o usuário preenche todos os campos obrigatórios (`*`), adiciona ao menos 1 procedimento principal e 1 profissional responsável, e deixa em branco campos opcionais (`Sala Cirúrgica`, `Projeto de Pesquisa`, `Mutirão`, `Leito`, `Lado`, `CID`, `Anestesias`, `Solicitações Especiais` e `Observações`)
- **THEN** o sistema aceita e registra a solicitação normalmente com status `PENDENTE`

#### Scenario: Aviso de Tempo Previsto menor que o Tempo Mínimo do procedimento
- **WHEN** o usuário informa um `Tempo Previsto` inferior ao `Tempo Mínimo` do procedimento cirúrgico adicionado e tenta enviar a solicitação
- **THEN** o sistema exibe um alerta de confirmação informando o tempo previsto versus o tempo mínimo cadastrado no AGHU, permitindo cancelar para ajustar ou confirmar o envio mesmo assim

### Requirement: Descrições literais das interrogações (`?`) do AGHUx
O sistema SHALL exibir o ícone de ajuda `?` ao lado de cada campo que possui interrogação na tela `agendaProcedimentos.xhtml` do AGHUx do HC-UFPE, apresentando o texto literal oficial do AGHU:
- `Unidade Cirúrgica`: `"Informe a unidade funcional."`
- `Especialidade` (Cirurgia): `"Informe a especialidade da cirurgia."`
- `Data Cirurgia`: `"Digite a data do agendamento."`
- `Hora Início`: `"Digite a hora de Início."`
- `Tempo Previsto`: `"Digite o tempo previsto."`
- `Código do Convênio`: `"Digite o código do convênio do paciente."`
- `Código do Plano`: `"Informe o convênio e plano."`
- `Convênio/Plano`: `"Selecione o convênio ou plano de saúde do paciente."`
- `Origem Paciente`: `"Origem do paciente que possui cirurgia."`
- `Caráter de Atendimento`: `"Informe o Caráter de Atendimento do agendamento da cirurgia."`
- `Leito`: `"Informe o código do leito."`
- `Prontuário` / `Código`: `"Pesquisa de Paciente: Utilize um dos campos 'Código' ou 'Prontuário' e tecle TAB para executar a pesquisa."`
- `Especialidade` (Procedimentos Cirúrgicos): `"Informe a especialidade do procedimento cirúrgico."`
- `Lado`: `"Lado da realização do procedimento cirúrgico."`
- `Anestesia`: `"Informe a anestesia que será utilizada na cirurgia."`
- `Quantidade` (no modal/edição de quantidade do procedimento): `"Informe a quantidade de ocorrências do procedimento dentro da mesma cirurgia (Múltiplos)"`

#### Scenario: Visualização da descrição de ajuda `?`
- **WHEN** o usuário passa o mouse ou clica no ícone `?` ao lado de qualquer um dos campos listados
- **THEN** o sistema exibe o texto literal correspondente extraído do AGHUx

### Requirement: Ação `Formulário Cirurgias / PDT` para conferência e atualização via código-fonte (ADMIN)
O sistema SHALL exibir uma ação no canto superior direito das páginas de **Urgência** e **Internado** rotulada **Formulário Cirurgias / PDT** que, ao ser clicada, abre um diálogo perguntando: *"O formulário não está representando corretamente o menu Cirurgias / PDT > Agendar Cirurgias / PDT Eletivas e Não Previstas?"*:
- Se o usuário responder **Não**, o diálogo é fechado.
- Se o usuário responder **Sim** e **não** possuir perfil `ADMIN`, o sistema exibe a mensagem orientando *"Solicite ao ADMIN o upload do código-fonte da página"*, explicando resumidamente como o `ADMIN` deve fazer esse upload, sem permitir o envio de arquivo.
- Se o usuário responder **Sim** e possuir perfil `ADMIN`, o sistema exibe o passo a passo para salvar o código-fonte do frame no AGHU e disponibiliza o upload de arquivo `.html`/`.htm`/`.xhtml` (com verificação estrita de perfil `ADMIN` também no backend).
- Ao receber o arquivo `.html`, o backend analisa o código-fonte da tela `agendaProcedimentos.xhtml` (suportando tanto HTML bruto quanto página salva via *Exibir código-fonte do frame*), exibe o relatório de diferenças (obrigatoriedades `*`, descrições `?`, opções fixas e alertas de campos novos/removidos) e permite ao `ADMIN` aplicar imediatamente as atualizações de obrigatoriedade, descrições `?` e opções fixas ao formulário (ou restaurar o padrão AGHUx `10.65.150`).

#### Scenario: Usuário não-ADMIN informa que o formulário diverge do AGHU
- **WHEN** um usuário sem perfil `ADMIN` clica em **Formulário Cirurgias / PDT** e responde **Sim**
- **THEN** o sistema exibe a mensagem *"Solicite ao ADMIN o upload do código-fonte da página"* com explicação do processo, sem disponibilizar o controle de upload

#### Scenario: Usuário ADMIN realiza upload do código-fonte do frame do AGHU
- **WHEN** um usuário `ADMIN` clica em **Formulário Cirurgias / PDT**, responde **Sim** e faz upload do arquivo HTML salvo de *Agendar Cirurgias / PDT Eletivas e Não Previstas*
- **THEN** o sistema compara os campos, asteriscos vermelhos (`*`), textos das interrogações (`?`) e opções fixas contra o schema ativo, exibe as diferenças detectadas e permite aplicar as atualizações com persistência imediata

#### Scenario: Rejeição de upload por perfil não-ADMIN no backend
- **WHEN** uma requisição tenta chamar os endpoints de análise, aplicação ou restauração do código-fonte sem perfil `ADMIN`
- **THEN** o backend retorna HTTP `403` bloqueando a operação

### Requirement: Acompanhamento, visualização detalhada, edição e ações no padrão de Substituição LEC
O sistema SHALL manter nas páginas de **Urgência** e **Internado** a mesma estrutura de acompanhamento e ciclo de vida do submenu **Solicitações de Substituição LEC**:
- Subseção **Solicitações Pendentes** com busca, resumo estruturado (caráter, unidade/sala, data/hora, paciente, procedimento principal, profissional responsável), botão para visualizar todos os detalhes preenchidos nos 5 blocos, ação **Editar** (recarregando integralmente todos os blocos no formulário enquanto pendente), ação **Aprovar** e ação **Rejeitar** (com justificativa obrigatória).
- Subseção **Solicitações Concluídas** com visualização completa, histórico de resposta e ação **Solicitar Exclusão** (gerando novo alerta pendente) exclusivamente para inclusões **Aprovadas** que não possuam exclusão pendente ou aprovada.
- Compatibilidade de leitura com solicitações antigas criadas antes desta reestruturação e registro de todas as ações no menu **Histórico**.

#### Scenario: Edição integral de uma solicitação pendente
- **WHEN** o usuário clica em **Editar** em uma solicitação de Urgência ou Internado ainda pendente
- **THEN** o sistema recarrega todos os campos preenchidos nos blocos Cirurgia, Procedimentos Cirúrgicos, Profissionais, Anestesias e Solicitações Especiais no formulário superior e permite salvar as alterações

#### Scenario: Visualização detalhada pela equipe responsável antes de aprovar
- **WHEN** o usuário responsável abre os detalhes de uma solicitação pendente ou concluída
- **THEN** o sistema apresenta de forma organizada todos os dados dos blocos (Cirurgia, Paciente, Procedimentos com código/lado/qtd/CID, Profissionais com função/conselho/responsável, Anestesias e Solicitações Especiais) prontos para conferência e lançamento no AGHU
