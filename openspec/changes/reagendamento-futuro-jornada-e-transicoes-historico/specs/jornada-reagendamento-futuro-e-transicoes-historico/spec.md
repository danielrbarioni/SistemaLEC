# Spec Delta

## Purpose

Introduzir o fluxo de **Reagendamento futuro** e **Reagendamento imediato** (com indicação opcional de especialidade cirúrgica) nas subtabelas **Reagendar consulta EPO** (Tabela 1.2) e **Reagendar consulta APA** (Tabela 3.2) do menu **Jornada Pré-operatória**, estruturando-as em três subdivisões com regras distintas de alerta, ordenação e transições direcionadas, além de exibir no menu **Histórico** (**Ver Detalhes**) a transição exata de origem para destino em todas as ações executadas na **Jornada Pré-operatória**.

## ADDED Requirements

### Requirement: Pergunta estruturada de destino ao classificar Reagendar EPO ou Reagendar APA na Lista Principal
Ao classificar um paciente a partir da **Lista Principal** da **Tabela 1.2 (Consulta EPO não realizada)** em **Reagendar consulta EPO** ou da **Tabela 3.2 (APA não realizada)** em **Reagendar consulta APA**, o sistema SHALL apresentar, em vez da confirmação simples tradicional, uma pergunta estruturada permitindo escolher exclusivamente entre:
1. **Em cima — `1. Reagendamento futuro`** (sem indicação de especialidade cirúrgica; não gera alerta);
2. **Abaixo — `2. Reagendamento imediato`** (com lista dropdown opcional de especialidade cirúrgica começando por **`Não indicar especialidade`** seguida pelas especialidades cirúrgicas cadastradas no menu **Usuários**; gera alerta vermelho).
O sistema SHALL NÃO oferecer transição direta da Lista Principal para **`3. Reagendamento solicitado`**, que só pode ser alcançada ao dar check na subdivisão **`2. Reagendamento imediato`**.

#### Scenario: Classificação da Lista Principal diretamente para 1. Reagendamento futuro
- **WHEN** o usuário clica em **Reagendar consulta EPO** na Lista Principal da Tabela 1.2 (ou **Reagendar consulta APA** na Lista Principal da Tabela 3.2) e seleciona a opção superior **`1. Reagendamento futuro`**
- **THEN** o paciente SHALL ser movido para a subdivisão **`1. Reagendamento futuro`** sem indicação de especialidade
- **AND** o sistema SHALL NÃO incrementar o contador de alertas pendentes
- **AND** o sistema SHALL registrar no **Histórico** a transição explícita da Lista Principal para `1. Reagendamento futuro`

#### Scenario: Classificação da Lista Principal diretamente para 2. Reagendamento imediato com ou sem especialidade indicada
- **WHEN** o usuário clica em **Reagendar consulta EPO** (ou **Reagendar consulta APA**) na Lista Principal, opcionalmente seleciona uma especialidade cirúrgica cadastrada no menu **Usuários** (ou mantém **`Não indicar especialidade`**) na opção inferior e confirma **`2. Reagendamento imediato`**
- **THEN** o paciente SHALL ser movido para a subdivisão **`2. Reagendamento imediato`** com a data/hora atual registrada como data da solicitação imediata e a especialidade indicada persistida (quando informada)
- **AND** o sistema SHALL incrementar o contador de alertas pendentes
- **AND** o sistema SHALL registrar no **Histórico** a transição explícita da Lista Principal para `2. Reagendamento imediato`

### Requirement: Subdivisão 1 — Reagendamento futuro (sem alerta, ordenação e ações)
Nas subtabelas **Reagendar consulta EPO** (Tabela 1.2) e **Reagendar consulta APA** (Tabela 3.2), a subdivisão **`1. Reagendamento futuro`** SHALL NÃO gerar alerta, SHALL ser ordenada pela **data da consulta EPO/APA** da mais antiga para a mais recente, e SHALL disponibilizar exatamente duas ações:
1. **Cancelar**, perguntando ao usuário entre (1) voltar para a **Lista Principal** ou (2) ir para **Sem seguimento cirúrgico**;
2. **Reagendar EPO** (em T1.2) ou **Reagendar APA** (em T3.2), apresentando a lista dropdown opcional de especialidade cirúrgica (começando por **`Não indicar especialidade`** seguida pelas especialidades cadastradas no menu **Usuários**) e enviando o paciente para **`2. Reagendamento imediato`** (passando a gerar alerta).

#### Scenario: Ordenação e ausência de alerta em 1. Reagendamento futuro
- **WHEN** o usuário abre a subdivisão **`1. Reagendamento futuro`** de Reagendar consulta EPO ou Reagendar consulta APA
- **THEN** os pacientes SHALL ser exibidos em ordem crescente da **data da consulta EPO/APA** (da mais antiga para a mais recente)
- **AND** nenhum paciente dessa subdivisão SHALL ser contabilizado nos alertas vermelhos de pendência

#### Scenario: Promoção de 1. Reagendamento futuro para 2. Reagendamento imediato com indicação opcional de especialidade
- **WHEN** o usuário aciona **Reagendar EPO** (ou **Reagendar APA**) em um paciente de **`1. Reagendamento futuro`**, escolhe opcionalmente uma especialidade cirúrgica (ou **`Não indicar especialidade`**) e confirma
- **THEN** o paciente SHALL ser movido para **`2. Reagendamento imediato`** com a data/hora atual registrada como data da solicitação imediata e a especialidade indicada visível na ação pendente
- **AND** o contador de alertas vermelhos SHALL ser incrementado
- **AND** o sistema SHALL registrar no **Histórico** a transição de `1. Reagendamento futuro` para `2. Reagendamento imediato`

#### Scenario: Cancelamento a partir de 1. Reagendamento futuro com escolha de destino
- **WHEN** o usuário aciona **Cancelar** em um paciente da subdivisão **`1. Reagendamento futuro`**
- **THEN** o sistema SHALL exibir pergunta com as opções: (1) voltar para a **Lista Principal** ou (2) ir para **Sem seguimento cirúrgico**
- **AND** ao confirmar o destino escolhido, o paciente SHALL ser movido diretamente para esse destino com registro da transição exata no **Histórico**

### Requirement: Subdivisão 2 — Reagendamento imediato (com alerta, especialidade indicada, ordenação e ações)
Nas subtabelas **Reagendar consulta EPO** (Tabela 1.2) e **Reagendar consulta APA** (Tabela 3.2), a subdivisão **`2. Reagendamento imediato`** SHALL gerar alerta vermelho, SHALL ser ordenada pela **data em que foi solicitado o reagendamento imediato** da mais antiga para a mais recente, SHALL exibir claramente na ação pendente a **especialidade cirúrgica indicada** (quando informada) para orientar a escolha da grade de agendamento, e SHALL disponibilizar exatamente duas ações:
1. **Cancelar**, perguntando ao usuário entre (1) voltar para a **Lista Principal**, (2) voltar para **`1. Reagendamento futuro`** ou (3) ir para **Sem seguimento cirúrgico**;
2. **Dar check na ação pendente** (marcar como solicitada), enviando o paciente para **`3. Reagendamento solicitado`** e baixando o alerta.

#### Scenario: Ordenação, alerta e exibição de especialidade indicada em 2. Reagendamento imediato
- **WHEN** o usuário abre a subdivisão **`2. Reagendamento imediato`**
- **THEN** os pacientes SHALL ser exibidos em ordem crescente da **data em que foi solicitado o reagendamento imediato** (da mais antiga para a mais recente)
- **AND** cada paciente nessa subdivisão SHALL gerar alerta vermelho nos contadores do menu lateral, da aba da tabela e da subtabela
- **AND** quando uma especialidade cirúrgica tiver sido indicada, ela SHALL aparecer visível no cartão da ação pendente a ser marcada com check

#### Scenario: Cancelamento a partir de 2. Reagendamento imediato com 3 opções de destino
- **WHEN** o usuário aciona **Cancelar** em um paciente da subdivisão **`2. Reagendamento imediato`**
- **THEN** o sistema SHALL exibir pergunta com as opções: (1) voltar para a **Lista Principal**, (2) voltar para **`1. Reagendamento futuro`** ou (3) ir para **Sem seguimento cirúrgico**
- **AND** ao confirmar qualquer uma dessas opções, o alerta vermelho SHALL ser removido e a transição exata SHALL ser registrada no **Histórico**

#### Scenario: Check na ação pendente move para 3. Reagendamento solicitado
- **WHEN** o usuário marca o check na ação pendente de um paciente em **`2. Reagendamento imediato`**
- **THEN** o paciente SHALL ser movido para **`3. Reagendamento solicitado`**, gravando a data/hora do check e baixando o alerta vermelho
- **AND** a transição exata de `2. Reagendamento imediato` para `3. Reagendamento solicitado` SHALL ser registrada no **Histórico**

### Requirement: Subdivisão 3 — Reagendamento solicitado (sem alerta, ordenação e desfazer direcionado)
Nas subtabelas **Reagendar consulta EPO** (Tabela 1.2) e **Reagendar consulta APA** (Tabela 3.2), a subdivisão **`3. Reagendamento solicitado`** SHALL NÃO gerar alerta, SHALL ser ordenada pela **data em que foi dado check no reagendamento imediato** da mais antiga para a mais recente, e SHALL disponibilizar a ação **Desfazer**, perguntando ao usuário entre:
1. voltar para a **Lista Principal**;
2. voltar para **`1. Reagendamento futuro`**;
3. voltar para **`2. Reagendamento imediato`** (voltando a gerar alerta);
4. ir para **Sem seguimento cirúrgico**.

#### Scenario: Ordenação e ausência de alerta em 3. Reagendamento solicitado
- **WHEN** o usuário abre a subdivisão **`3. Reagendamento solicitado`**
- **THEN** os pacientes SHALL ser exibidos em ordem crescente da **data em que foi dado check no reagendamento imediato** (da mais antiga para a mais recente)
- **AND** nenhum paciente dessa subdivisão SHALL gerar alerta vermelho

#### Scenario: Desfazer a partir de 3. Reagendamento solicitado com 4 opções de destino
- **WHEN** o usuário aciona **Desfazer** em um paciente da subdivisão **`3. Reagendamento solicitado`**
- **THEN** o sistema SHALL exibir pergunta com as 4 opções de destino (Lista Principal, `1. Reagendamento futuro`, `2. Reagendamento imediato`, `Sem seguimento cirúrgico`)
- **AND** ao escolher **`2. Reagendamento imediato`**, o paciente SHALL retornar à subdivisão imediata voltando a gerar alerta vermelho e preservando eventual especialidade indicada
- **AND** qualquer que seja o destino escolhido, a transição exata de `3. Reagendamento solicitado` para o destino SHALL ser registrada no **Histórico**

### Requirement: Exportação Excel, busca global e retrocompatibilidade das 3 subdivisões
A busca global de pacientes e a exportação Excel multi-abas das Tabelas 1.2 e 3.2 SHALL reconhecer e separar todas as 3 subdivisões (`1. Reagendamento futuro`, `2. Reagendamento imediato`, `3. Reagendamento solicitado`) respeitando suas respectivas ordenações e especialidade indicada, e registros pré-existentes de `Reagendar consulta EPO`/`Reagendar consulta APA` sem indicação explícita de subdivisão SHALL continuar funcionando normalmente (`IMEDIATO` se sem check; `SOLICITADO` se com check).

#### Scenario: Exportação Excel das Tabelas 1.2 e 3.2 inclui as 3 subdivisões ordenadas
- **WHEN** o usuário exporta para Excel a Tabela 1.2 ou a Tabela 3.2
- **THEN** a planilha gerada SHALL incluir abas distintas para `1. Reagendamento futuro`, `2. Reagendamento imediato` e `3. Reagendamento solicitado`, cada qual ordenada pelo seu critério temporal específico

### Requirement: Exibição explícita da transição em Histórico > Ver Detalhes para ações da Jornada Pré-operatória
Para todas as ações realizadas no menu **Jornada Pré-operatória** (Tabelas 1.2, 2, 3.2 e 4 — classificações, transições entre subdivisões, checks, cancelamentos, desfazimentos e promoções para T2/T4), o sistema SHALL registrar de forma padronizada a transição exata realizada (*tabela/subtabela/subdivisão de origem `➔` tabela/subtabela/subdivisão de destino*) e o modal **Ver Detalhes** do menu **Histórico** SHALL exibir destacadamente essa transição de origem para destino.

#### Scenario: Visualização da transição em Ver Detalhes no Histórico
- **WHEN** o usuário clica em **Ver Detalhes** de qualquer ação do menu **Jornada Pré-operatória** no menu **Histórico**
- **THEN** o modal SHALL exibir claramente a transição completa realizada, identificando a tabela/subtabela/subdivisão de **origem** (de onde saiu) e a tabela/subtabela/subdivisão de **destino** (para onde foi)

#### Scenario: Promoção Realizada (sem registro no AGHU) exibe transição entre tabelas
- **WHEN** o usuário aplica ou desfaz a classificação **Realizada (sem registro no AGHU)** em T1.2 (ou T3.2) e abre **Ver Detalhes** no **Histórico**
- **THEN** a transição SHALL indicar explicitamente a passagem entre a Lista Principal da Tabela 1.2 e a Lista Principal da Tabela 2 (ou entre a Tabela 3.2 e a Tabela 4, e o caminho inverso ao desfazer)
