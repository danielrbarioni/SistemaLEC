# Spec Delta

## Purpose

Define o controle explícito sobre a manutenção ou encerramento da observação vigente durante confirmações de classificações/ações na Jornada Pré-operatória e a permanência nas Listas Principais fora da Janela AGHU para pacientes que possuem observação vigente.

## ADDED Requirements

### Requirement: Escolha entre manter ou encerrar observação vigente ao confirmar classificação ou ação
The system SHALL prompt the user to explicitly choose whether to keep or close an active (`VIGENTE`) observation whenever confirming a classification or action on the same Jornada Pré-operatória panel for a patient who currently has a vigente observation.

#### Scenario: Classificação na mesma tabela de paciente com observação vigente
- **WHEN** o usuário abre o modal de confirmação para classificar, dar/desfazer check, cancelar, desfazer ou transicionar um paciente que possui observação vigente e permanece na mesma tabela
- **THEN** o modal exibe o texto da observação vigente atual e solicita a escolha explícita entre **Manter observação vigente** e **Encerrar observação vigente** antes de habilitar a confirmação

#### Scenario: Usuário opta por encerrar a observação vigente na confirmação
- **WHEN** o usuário seleciona **Encerrar observação vigente** e confirma a classificação ou ação
- **THEN** a classificação/ação é aplicada normalmente, a observação vigente é encerrada com motivo contextualizado e o encerramento é registrado no Histórico e na Linha do Tempo do paciente

#### Scenario: Usuário opta por manter a observação vigente na confirmação
- **WHEN** o usuário seleciona **Manter observação vigente** e confirma a classificação ou ação
- **THEN** a classificação/ação é aplicada e a observação permanece com status `VIGENTE` acompanhando o paciente

#### Scenario: Paciente sem observação vigente ou ação que muda de tabela
- **WHEN** o paciente não possui observação vigente, ou a ação move o paciente para outra tabela (`Realizada (sem registro no AGHU)` ou seu desfazimento)
- **THEN** nenhuma escolha adicional é exigida (e, em mudança de tabela, a observação vigente continua sendo encerrada automaticamente com aviso informativo no modal)

### Requirement: Pacientes com observação vigente permanecem visíveis nas Listas Principais fora da Janela AGHU
The system SHALL keep patients in Main Lists (`Listas Principais`) of all six Jornada Pré-operatória panels visible regardless of the selected `janela_meses` whenever they have an active (`VIGENTE`) observation for that panel.

#### Scenario: Paciente na Lista Principal com observação vigente anterior à janela de 12 meses
- **WHEN** o usuário acessa a Jornada Pré-operatória com a Janela AGHU em 12 meses e existe um paciente na Lista Principal de qualquer um dos 6 painéis cuja consulta EPO/APA ocorreu há mais de 12 meses, sem nova consulta EPO/APA no AGHU, porém com observação `VIGENTE` naquela tabela
- **THEN** o paciente permanece visível na Lista Principal da respectiva tabela (com a etiqueta `Fora da janela`, filtro de observação vigente funcional e enriquecimento clínico em `T2`/`T4`)

#### Scenario: Novo evento no AGHU muda de tabela paciente resgatado por observação vigente
- **WHEN** um paciente que possuía observação `VIGENTE` na Lista Principal de uma tabela (anterior à `janela_meses`) teve uma consulta EPO/APA mais recente no AGHU que o realoca para outra tabela (ainda que anterior à `janela_meses`)
- **THEN** a observação vigente da tabela antiga é encerrada automaticamente por mudança de tabela e o paciente não é exibido fora da janela na nova tabela caso não possua ação pendente/futura nem observação vigente nessa nova tabela

#### Scenario: Encerramento da observação vigente de paciente na Lista Principal fora da janela
- **WHEN** a observação vigente de um paciente na Lista Principal com consulta anterior à `janela_meses` é encerrada (manualmente ou durante uma classificação para categoria verde)
- **THEN** ao recarregar os painéis, o paciente deixa de ser exibido na visualização da janela atual, mantendo-se acessível ao ampliar a Janela AGHU

### Requirement: Atualização da dica informativa da Janela AGHU e etiqueta Fora da janela
The system SHALL inform users in the `Janela AGHU` info tooltip `(i)` and in the `Fora da janela` badge tooltip that patients in Main Lists with a vigente observation remain visible regardless of the selected window.

#### Scenario: Visualização do balão informativo (i) na Janela AGHU
- **WHEN** o usuário passa o mouse ou foca no ícone informativo `(i)` ao lado de `Janela AGHU`
- **THEN** o balão informa que permanecem sempre visíveis, mesmo fora da janela selecionada, os pacientes com ações pendentes (vermelho), reagendamento futuro (amarelo) e pacientes nas Listas Principais com observação vigente
