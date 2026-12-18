# Spec Delta

## Purpose

Permitir registrar e consultar observações de pacientes com vigência automática vinculada ao painel atual na Jornada Pré-operatória, destacar visualmente pacientes com observação vigente por meio de um retângulo clicável envolvendo Prontuário e Nome (com filtro dedicado em todas as visões) e apresentar um Card Modal com linha do tempo única unificando observações, classificações/subclassificações manuais e transições entre painéis geradas por eventos do AGHU.

## ADDED Requirements

### Requirement: Retângulo clicável de Prontuário e Nome com destaque de observação vigente em todos os 6 painéis
Em todos os 6 painéis da **Jornada Pré-operatória** (`Consulta EPO agendada`, `Consulta EPO não realizada`, `Consulta EPO realizada`, `APA agendada`, `APA não realizada`, `APA realizada`):
- O **Prontuário** e o **Nome do Paciente** SHALL ser apresentados envolvidos por um mesmo **retângulo clicável**.
- Quando o paciente possuir uma observação com status **`vigente`** para o painel atual, o retângulo SHALL assumir aparência **amarelada** e exibir o selo **`Vigente`** em seu canto.
- Quando o paciente não possuir observação vigente, o retângulo SHALL exibir aparência neutra e continuar clicável para consultar a linha do tempo ou adicionar uma nova observação.
- Clicar no retângulo SHALL abrir o **Card Modal do Paciente** com suas observações e linha do tempo única.

#### Scenario: Paciente com observação vigente exibe retângulo amarelado
- **WHEN** um paciente no painel `Consulta EPO realizada` possui uma observação vigente registrada nesse painel
- **THEN** o retângulo que envolve seu Prontuário e Nome do Paciente é renderizado com fundo/borda amarelados e exibe o selo `Vigente` no canto do retângulo

#### Scenario: Paciente sem observação vigente exibe retângulo neutro
- **WHEN** um paciente não possui observação vigente no painel atual (mesmo que possua observações anteriores encerradas)
- **THEN** o retângulo que envolve seu Prontuário e Nome é renderizado em cor neutra, sem o selo `Vigente`, permanecendo clicável para abrir o Card Modal

---

### Requirement: Ciclo de vida e perda automática de vigência das observações
As observações de pacientes na **Jornada Pré-operatória** SHALL obedecer às seguintes regras de vigência:
- Ao adicionar uma observação para um paciente em determinado painel (`T1_1`, `T1_2`, `T2`, `T3_1`, `T3_2` ou `T4`), a observação SHALL ser criada com status **`vigente`**, associada ao painel atual, usuário autor, perfil executor e data/hora de registro.
- Enquanto o paciente permanecer no mesmo painel (mesmo que mude entre Lista Principal, classificações ou subclassificações internas daquele painel), a observação SHALL manter o status **`vigente`**.
- Assim que o paciente for movimentado/realocado para **outro painel** (seja por novo evento/atualização de consulta EPO ou APA no AGHU, seja por promoção manual `Realizada (sem registro no AGHU)` ou desfazimento dela), qualquer observação vigente vinculada ao painel anterior SHALL deixar de ser vigente automaticamente (passando a observação anterior/encerrada com registro de data e motivo), preservando integralmente seu texto no histórico.
- Se o usuário registrar uma nova observação enquanto o paciente já possui uma observação vigente no mesmo painel, a nova observação SHALL tornar-se a vigente e a anterior SHALL passar para o histórico de observações anteriores (da mais recente para a mais antiga).
- O usuário autorizado (`ADMIN` ou `GESTAO_LEC`) SHALL também poder encerrar manualmente a vigência da observação atual sem apagar o registro do histórico.

#### Scenario: Observação perde vigência quando paciente muda de painel no AGHU
- **WHEN** um paciente em `Consulta EPO realizada` possui observação vigente e, após atualização do AGHU, recebe uma consulta APA agendada passando para o painel `APA agendada`
- **THEN** a observação anteriormente vigente é encerrada automaticamente (deixando de ser vigente), o retângulo do paciente em `APA agendada` deixa de aparecer amarelado e a observação antiga continua visível como observação anterior na linha do tempo do paciente

#### Scenario: Mudança de classificação interna não encerra vigência
- **WHEN** um paciente em `Consulta EPO não realizada › Lista Principal` possui observação vigente e é classificado manualmente para `Classificação: Reagendar consulta EPO › 1. Reagendamento futuro`
- **THEN** a observação permanece com status `vigente`, pois o paciente continua no mesmo painel (`Consulta EPO não realizada`)

---

### Requirement: Filtro por observação vigente em todas as tabelas, classificações e subclassificações
Em todos os 6 painéis da **Jornada Pré-operatória**, a barra de filtros SHALL disponibilizar um filtro de **Observação vigente** aplicável independentemente da tabela, classificação ou subclassificação selecionada:
- O usuário SHALL poder escolher entre visualizar todos os pacientes, apenas os pacientes **com observação vigente** ou apenas os pacientes **sem observação vigente**.
- O filtro SHALL atuar em conjunto com os demais filtros ativos da tela e ser refletido no resumo de filtros da exportação Excel.

#### Scenario: Filtrar pacientes com observação vigente dentro de uma subclassificação
- **WHEN** o usuário está em `APA realizada › Classificação: Reagendar consulta APA › 2. Reagendamento imediato` e seleciona o filtro `Com observação vigente`
- **THEN** a tabela exibe exclusivamente os pacientes daquela subclassificação que possuem observação vigente

---

### Requirement: Card Modal do Paciente com observação vigente destacada e linha do tempo única
Ao clicar no retângulo do paciente em qualquer painel, o sistema SHALL abrir o **Card Modal do Paciente** contendo:
- **Cabeçalho do paciente**: Prontuário, Nome (com selo Nome Social quando aplicável), Data de Nascimento, painel atual (+ classificação/subclassificação atual se houver) e dados da consulta atual no AGHU.
- **Destaque de observação vigente**: quando existir observação vigente, exibi-la no topo do card em um bloco **destacado em amarelo** (com texto completo, autor, data/hora, painel de origem e ação para encerrar vigência).
- **Adição de nova observação**: formulário no próprio card permitindo escrever e salvar uma nova observação vigente para o paciente no painel atual.
- **Linha do tempo única (de cima para baixo, da mais recente para a mais antiga)**: lista cronológica unificada integrando os três tipos de eventos do paciente:
  1. **Observações** (vigente destacada em amarelo e anteriores em estilo histórico, exibindo texto, autor, painel e encerramento se houver);
  2. **Transições manuais de classificação/subclassificação** (exibindo origem ➔ destino, autor, perfil e especialidade cirúrgica indicada quando aplicável);
  3. **Transições e eventos entre tabelas gerados pelo AGHU** (nova consulta EPO ou nova consulta APA, grade, data/hora, status e transição entre painéis quando houver mudança de tabela).

#### Scenario: Abertura do Card Modal exibe linha do tempo única em ordem decrescente
- **WHEN** o usuário clica no retângulo de um paciente que teve uma consulta EPO realizada (AGHU), foi classificado para `Agendar consulta APA`, recebeu uma nova consulta APA agendada (AGHU) e possui uma observação anterior (encerrada) mais uma observação vigente atual
- **THEN** o Card Modal destaca a observação vigente em amarelo no topo e lista, na linha do tempo única de cima para baixo (da mais recente para a mais antiga), todos esses eventos — observação vigente, transição AGHU para `APA agendada`, classificação manual anterior, observação anterior encerrada e evento AGHU da EPO — em ordem cronológica decrescente
