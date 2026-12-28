# Spec Delta

## Purpose

Define as regras de visibilidade temporal do módulo Jornada Pré-operatória entre a Janela AGHU selecionada pelo usuário e a permanência obrigatória de pacientes com ações pendentes (vermelho) ou reagendamentos futuros (amarelo), garantindo consistência entre os painéis e o contador global de alertas.

## ADDED Requirements

### Requirement: Ações pendentes e reagendamentos futuros permanecem visíveis fora da Janela AGHU
The system SHALL display every patient with an active pending action (red alert) or scheduled future rescheduling (yellow action) in their corresponding Jornada Pré-operatória panel, classification, and subclassification, regardless of the configured `janela_meses` horizon.

#### Scenario: Paciente com ação pendente (vermelho) anterior à janela de 12 meses
- **WHEN** o usuário acessa a Jornada Pré-operatória com a Janela AGHU em 12 meses e existe um paciente classificado em `2. Reagendamento imediato` (`T1_2`, `T3_2`, `T4`) ou `1. Agendamento imediato` (`T2`) cuja consulta EPO/APA de referência ocorreu há mais de 12 meses e não houve nova consulta EPO/APA no AGHU
- **THEN** o paciente permanece visível no respectivo painel, classificação e subclassificação, contabilizado nos badges vermelhos e acessível para dar check, cancelar ou abrir a linha do tempo

#### Scenario: Paciente em Reagendamento futuro (amarelo) anterior à janela de 12 meses
- **WHEN** o usuário acessa a Jornada Pré-operatória com a Janela AGHU em 12 meses e existe um paciente classificado em `1. Reagendamento futuro` (`T1_2`, `T3_2` ou `T4`) cuja consulta EPO/APA de referência ocorreu há mais de 12 meses e não houve nova consulta EPO/APA no AGHU
- **THEN** o paciente permanece visível em `1. Reagendamento futuro`, contabilizado nos badges amarelos e disponível para ser promovido para `2. Reagendamento imediato` ou cancelado

#### Scenario: Consistência entre contador de alertas da barra lateral e soma dos alertas na tela
- **WHEN** os painéis da Jornada Pré-operatória são carregados com qualquer valor de `janela_meses` (incluindo o padrão de 12 meses)
- **THEN** a soma dos alertas vermelhos exibidos nos painéis da Jornada Pré-operatória corresponde exatamente ao valor retornado pelo contador de alertas do menu lateral

### Requirement: Listas Principais e classificações verdes continuam restritas à Janela AGHU
The system SHALL apply the configured `janela_meses` temporal cutoff strictly to all Main Lists (Listas Principais) and all green (completed or non-pending) classifications and subclassifications.

#### Scenario: Paciente sem classificação manual (Lista Principal) fora da janela
- **WHEN** um paciente possui apenas consulta EPO ou APA anterior ao recorte de `janela_meses` e não possui classificação pendente ou futura ativa
- **THEN** o paciente não é exibido nas Listas Principais de nenhum dos 6 painéis (`T1_1`, `T1_2`, `T2`, `T3_1`, `T3_2`, `T4`)

#### Scenario: Paciente em classificação ou subclassificação verde fora da janela
- **WHEN** um paciente com consulta EPO/APA anterior à `janela_meses` está classificado em `Sem seguimento cirúrgico`, `Procedimento já realizado`, `Paciente "liberado para cirurgia" no Sistema LEC`, `3. Reagendamento solicitado` ou `2. Agendamento solicitado`
- **THEN** o paciente não é exibido na visualização da janela atual, mantendo-se acessível ao ampliar a Janela AGHU para um horizonte que cubra a data da consulta

#### Scenario: Conclusão ou cancelamento de ação de paciente fora da janela
- **WHEN** o usuário conclui (dá check, movendo para subclassificação verde) ou cancela (movendo para Lista Principal ou `Sem seguimento cirúrgico`) a ação de um paciente cuja consulta de referência é anterior à `janela_meses`
- **THEN** a ação é persistida e registrada no Histórico e o paciente deixa de ser exibido na janela atual ao recarregar os painéis

### Requirement: Revalidação contra novos eventos do AGHU para pacientes fora da janela
The system SHALL verify against the AGHU whether a patient rescued outside `janela_meses` has received a newer EPO or APA consultation, clearing superseded pending/future classifications automatically.

#### Scenario: Novo evento EPO/APA no AGHU supera classificação antiga fora da janela
- **WHEN** um paciente possuía uma ação pendente ou reagendamento futuro vinculado a uma consulta antiga (anterior à `janela_meses`) e realizou ou agendou uma consulta EPO/APA mais recente no AGHU (ainda que esta nova consulta também seja anterior à `janela_meses`)
- **THEN** a classificação/pendência superada é removida automaticamente, a solicitação pendente associada é marcada como concluída e o paciente não é exibido na janela atual caso o novo evento esteja fora de `janela_meses`

#### Scenario: Enriquecimento clínico de pacientes resgatados em T2 e T4
- **WHEN** um paciente fora da `janela_meses` é mantido visível em `Consulta EPO realizada` (`T2`, ex.: `1. Agendamento imediato`) ou `APA realizada` (`T4`, ex.: `1. Reagendamento futuro` ou `2. Reagendamento imediato`)
- **THEN** o sistema carrega seus exames pré-operatórios, consultas pré-operatórias e (em `T4`) cirurgias pós-APA cobrindo também o período a partir da consulta de referência do paciente

### Requirement: Sinalização visual de pacientes exibidos fora da Janela AGHU
The system SHALL clearly indicate in the Jornada Pré-operatória UI when a displayed patient row has its reference EPO/APA consultation earlier than the selected `janela_meses`.

#### Scenario: Indicação na linha do paciente fora da janela
- **WHEN** uma linha da tabela refere-se a um paciente mantido visível por possuir ação pendente ou reagendamento futuro com consulta anterior à `janela_meses`
- **THEN** a interface exibe uma etiqueta discreta junto à data da consulta sinalizando que a consulta é anterior à janela atual e o motivo da permanência em tooltip
