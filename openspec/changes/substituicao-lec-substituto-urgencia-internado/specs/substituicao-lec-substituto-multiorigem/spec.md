# Spec Delta

## Purpose

Permitir que, no submenu **Outras Solicitações > Substituição LEC**, o paciente substituto de um paciente da LEC possa ser indicado não apenas como outro paciente da LEC (caso principal), mas também como paciente em solicitação de **Urgência** ou de **Internado**, conduzindo o usuário com termo de ciência obrigatório, redirecionamento automático ao submenu complementar, rastreabilidade cruzada e geração de alertas pendentes nos dois submenus utilizados.

## ADDED Requirements

### Requirement: Origem do paciente substituto na Substituição LEC
O sistema SHALL manter o paciente a ser substituído (predecessor) como paciente da LEC e SHALL disponibilizar, no bloco do paciente substituto da **Substituição LEC**, três opções mutuamente exclusivas para identificar a origem do substituto:
- **Paciente da LEC** (opção padrão / caso principal);
- **Paciente em Solicitação de Urgência**;
- **Paciente em Solicitação de Internado**.

#### Scenario: Abertura inicial do formulário de Substituição LEC
- **WHEN** o usuário abre o submenu **Outras Solicitações > Substituição LEC** ou limpa o formulário
- **THEN** a origem do paciente substituto SHALL estar pré-selecionada em **Paciente da LEC**
- **AND** o sistema SHALL exibir os campos de busca do paciente substituto no AGHU (prontuário, nome, data de nascimento e nome da mãe)

#### Scenario: Troca da origem do paciente substituto pelo usuário
- **WHEN** o usuário alterna a origem do paciente substituto entre **Paciente da LEC**, **Paciente em Solicitação de Urgência** e **Paciente em Solicitação de Internado**
- **THEN** os dados cadastrais já carregados do paciente substituto SHALL ser preservados
- **AND** o termo obrigatório de confirmação/ciência SHALL alternar imediatamente para o correspondente à opção selecionada

### Requirement: Confirmação de Aviso Cirúrgico mantida para substituto da LEC
Quando a origem do paciente substituto for **Paciente da LEC**, o sistema SHALL manter a exigência obrigatória de confirmação explícita pelo usuário de que o procedimento cirúrgico do paciente substituto já teve o **Aviso Cirúrgico realizado no Sistema LEC**, rejeitando o envio na interface e no servidor caso a confirmação não esteja marcada.

#### Scenario: Tentativa de envio com substituto da LEC sem marcar Aviso Cirúrgico
- **WHEN** o usuário seleciona origem **Paciente da LEC**, preenche os pacientes e a justificativa, mas não marca a confirmação de Aviso Cirúrgico realizado no Sistema LEC
- **THEN** o sistema SHALL impedir o envio e informar que a confirmação do Aviso Cirúrgico no Sistema LEC é obrigatória

#### Scenario: Envio concluído com substituto da LEC
- **WHEN** o usuário seleciona origem **Paciente da LEC**, marca a confirmação do Aviso Cirúrgico no Sistema LEC, informa a justificativa e envia a solicitação
- **THEN** o sistema SHALL registrar a solicitação de Substituição LEC com status `PENDENTE`
- **AND** SHALL manter o usuário na tela de **Substituição LEC** sem redirecionamento para Urgência ou Internado
- **AND** SHALL atualizar o alerta de pendências do submenu **Substituição LEC**

### Requirement: Informação e ciência obrigatória para substituto de Urgência ou Internado
Quando a origem do paciente substituto for **Paciente em Solicitação de Urgência** ou **Paciente em Solicitação de Internado**, o sistema SHALL NÃO exigir a confirmação de Aviso Cirúrgico no Sistema LEC, SHALL exibir aviso claro de que ainda será necessário realizar a respectiva solicitação complementar (**Urgência** ou **Internado**) além de concluir a **Substituição LEC**, e SHALL exigir que o usuário marque ciência explícita dessa condição antes de enviar (validada tanto no cliente quanto no servidor).

#### Scenario: Seleção de substituto em Solicitação de Urgência
- **WHEN** o usuário seleciona **Paciente em Solicitação de Urgência** como origem do substituto
- **THEN** o sistema SHALL ocultar a confirmação de Aviso Cirúrgico no Sistema LEC
- **AND** SHALL exibir aviso em destaque e caixa de ciência obrigatória informando que, após concluir a Substituição LEC, o usuário será redirecionado para realizar a **Solicitação de Urgência** do paciente substituto

#### Scenario: Seleção de substituto em Solicitação de Internado
- **WHEN** o usuário seleciona **Paciente em Solicitação de Internado** como origem do substituto
- **THEN** o sistema SHALL ocultar a confirmação de Aviso Cirúrgico no Sistema LEC
- **AND** SHALL exibir aviso em destaque e caixa de ciência obrigatória informando que, após concluir a Substituição LEC, o usuário será redirecionado para realizar a **Solicitação de Internado** do paciente substituto

#### Scenario: Bloqueio de envio sem marcação de ciência
- **WHEN** o usuário tenta enviar uma Substituição LEC com substituto de **Urgência** ou **Internado** sem marcar a confirmação de ciência obrigatória
- **THEN** o sistema SHALL impedir o envio (retornando erro de validação HTTP `400` no servidor caso a requisição seja enviada diretamente) e orientar o usuário a registrar sua ciência

### Requirement: Redirecionamento automático e continuidade para Urgência ou Internado
Ao concluir uma **nova** solicitação de Substituição LEC com substituto de **Urgência** ou **Internado**, o sistema SHALL persistir a Substituição LEC como `PENDENTE` e redirecionar imediatamente o usuário para o submenu correspondente (**Urgência** ou **Internado**), levando a referência da substituição criada e o prontuário do paciente substituto para facilitar o preenchimento da segunda etapa.

#### Scenario: Conclusão da Substituição LEC com substituto de Urgência
- **WHEN** o usuário envia com sucesso uma nova Substituição LEC com substituto de origem **Urgência**
- **THEN** o sistema SHALL gravar a Substituição LEC como `PENDENTE` e atualizar o alerta do submenu **Substituição LEC**
- **AND** SHALL redirecionar automaticamente o usuário para o submenu **Outras Solicitações > Urgência** com a referência da substituição e o prontuário do paciente substituto
- **AND** a tela de **Urgência** SHALL exibir aviso de continuidade vinculado à Substituição LEC criada e pré-carregar os dados do paciente substituto a partir do AGHU

#### Scenario: Conclusão da Substituição LEC com substituto de Internado
- **WHEN** o usuário envia com sucesso uma nova Substituição LEC com substituto de origem **Internado**
- **THEN** o sistema SHALL gravar a Substituição LEC como `PENDENTE` e atualizar o alerta do submenu **Substituição LEC**
- **AND** SHALL redirecionar automaticamente o usuário para o submenu **Outras Solicitações > Internado** com a referência da substituição e o prontuário do paciente substituto
- **AND** a tela de **Internado** SHALL exibir aviso de continuidade vinculado à Substituição LEC criada e pré-carregar os dados do paciente substituto a partir do AGHU

### Requirement: Alertas nos dois submenus utilizados e rastreabilidade cruzada
Quando o usuário concluir ambas as solicitações (Substituição LEC e a respectiva solicitação de Urgência ou Internado), o sistema SHALL manter alertas pendentes ativos em **ambos os submenus utilizados** (e contabilizados no total de **Outras Solicitações**), SHALL vincular bidirecionalmente os dois registros para visualização nos cards de acompanhamento e SHALL registrar a origem e o vínculo no **Histórico**.

#### Scenario: Conclusão da solicitação complementar gera alerta nos dois submenus
- **WHEN** o usuário conclui a solicitação de **Urgência** (ou **Internado**) iniciada a partir de uma **Substituição LEC**
- **THEN** o submenu **Substituição LEC** e o submenu **Urgência** (ou **Internado**) SHALL ambos exibir seus respectivos contadores de solicitações pendentes no menu lateral, e o badge consolidado de **Outras Solicitações** SHALL refletir a soma de ambos
- **AND** o card da solicitação de **Urgência** (ou **Internado**) SHALL exibir a referência à Substituição LEC de origem
- **AND** o card da **Substituição LEC** SHALL exibir a origem do substituto e o identificador da solicitação de **Urgência** (ou **Internado**) vinculada

#### Scenario: Retomada de solicitação complementar ainda não preenchida
- **WHEN** uma solicitação de **Substituição LEC** com substituto de **Urgência** ou **Internado** estiver registrada sem que a solicitação complementar vinculada tenha sido enviada ainda
- **THEN** o card dessa **Substituição LEC** SHALL indicar visualmente que a solicitação complementar está pendente de preenchimento e SHALL oferecer atalho direto para abrir o submenu correspondente (**Urgência** ou **Internado**) com o vínculo e o prontuário do substituto pré-carregados

### Requirement: Detecção e vínculo direto de solicitação pré-existente (ordem inversa)
Quando o usuário selecionar **Paciente em Solicitação de Urgência** ou **Paciente em Solicitação de Internado** na **Substituição LEC** e informar um paciente substituto que já possua solicitação ativa (`PENDENTE` ou `APROVADA`, sem exclusão aprovada) naquela mesma categoria, o sistema SHALL detectar e exibir essas solicitações pré-existentes, permitindo ao usuário escolher entre vincular a Substituição LEC diretamente a uma delas ou prosseguir para cadastrar uma nova solicitação complementar.

#### Scenario: Usuário já enviou antes a solicitação de Urgência ou Internado e escolhe vincular diretamente
- **WHEN** o usuário informa na **Substituição LEC** um paciente substituto de origem **Urgência** (ou **Internado**) para o qual já existe solicitação ativa nessa categoria e seleciona vinculá-la diretamente
- **THEN** o sistema SHALL dispensar o termo de ciência de preenchimento futuro e SHALL NÃO redirecionar após o envio
- **AND** SHALL vincular bidirecionalmente a Substituição LEC recém-criada à solicitação pré-existente (validando que ambas pertencem ao mesmo prontuário do substituto)
- **AND** SHALL manter ativos os alertas nos submenus que possuem solicitações pendentes

#### Scenario: Usuário escolhe cadastrar nova solicitação mesmo existindo solicitação anterior
- **WHEN** existem solicitações pré-existentes de **Urgência** (ou **Internado**) para o paciente substituto, mas o usuário seleciona a opção de cadastrar uma **nova** solicitação complementar
- **THEN** o sistema SHALL voltar a exigir a marcação de ciência obrigatória e SHALL redirecionar automaticamente para o submenu correspondente após concluir a Substituição LEC

### Requirement: Edição de pendências e retrocompatibilidade de substituições existentes
O sistema SHALL preservar total compatibilidade com registros de **Substituição LEC** criados antes desta mudança (tratando registros sem origem explícita como **Paciente da LEC**) e SHALL suportar a edição completa de solicitações pendentes reidratando a origem do substituto e sua respectiva confirmação/ciência.

#### Scenario: Leitura e edição de substituição legada
- **WHEN** o sistema carrega ou abre para edição uma Substituição LEC gravada antes desta mudança (sem campo de origem do substituto)
- **THEN** o sistema SHALL assumir origem **Paciente da LEC** com confirmação de Aviso Cirúrgico marcada, exibindo o registro normalmente no acompanhamento e no histórico
