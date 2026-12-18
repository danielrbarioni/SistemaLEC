# Spec Delta

## Purpose

Disponibilizar a classificação/ação **Reagendar consulta APA** dentro do painel **APA realizada** (`T4`), posicionada entre **Lista Principal** e **Paciente pronto no Sistema LEC**, seguindo integralmente o mesmo fluxo de 3 subclassificações, alertas, especialidade indicada e transições direcionadas já adotado em **APA não realizada**.

## ADDED Requirements

### Requirement: Classificação "Reagendar consulta APA" no painel APA realizada
O painel **APA realizada** SHALL oferecer a classificação/ação **`Reagendar consulta APA`** com o mesmo comportamento operacional de **APA não realizada**:
- Na barra de classificações de **APA realizada**, **`Classificação: Reagendar consulta APA`** SHALL aparecer posicionada imediatamente **entre `Lista Principal` e `Classificação: Paciente pronto no Sistema LEC`**.
- Nos botões de ação da Lista Principal de **APA realizada**, a ação **`Reagendar consulta APA`** SHALL aparecer antes de **`Paciente pronto no Sistema LEC`**.
- Ao clicar em **`Reagendar consulta APA`** a partir da Lista Principal, o sistema SHALL apresentar o mesmo modal de escolha com:
  1. Em cima: **`1. Reagendamento futuro`** (sem indicação de especialidade e sem alerta);
  2. Abaixo: **`2. Reagendamento imediato`** (com lista dropdown opcional de especialidade cirúrgica iniciando em `'Não indicar especialidade'`, gerando alerta vermelho).
- A classificação SHALL possuir as 3 subclassificações com a mesma ordenação, ações e cores de **APA não realizada**:
  1. **`1. Reagendamento futuro`** (amarelo claro, sem alerta, ordenado pela data da APA da mais antiga para a mais recente; ações: cancelar com escolha de destino ou enviar para `2. Reagendamento imediato` com indicação opcional de especialidade);
  2. **`2. Reagendamento imediato`** (vermelho, gera alerta, exibe especialidade indicada se houver, ordenado pela data da solicitação imediata da mais antiga para a mais recente; ações: cancelar com escolha de destino ou dar check);
  3. **`3. Reagendamento solicitado`** (verde claro, sem alerta, ordenado pela data do check da mais antiga para a mais recente; ação: desfazer com escolha de destino).
- Os contadores em 3 cores do card **APA realizada** SHALL contabilizar:
  - **Amarelo claro**: Lista Principal + `1. Reagendamento futuro`;
  - **Vermelho**: `2. Reagendamento imediato` + `1. Reclassificação imediata`;
  - **Verde claro**: `3. Reagendamento solicitado` + `2. Reclassificação executada` + `Procedimento já realizado` + `Sem seguimento cirúrgico`.
- A exportação Excel de **APA realizada** SHALL incluir as abas de `Reagendar consulta APA` (`1. Futuro`, `2. Imediato` e `3. Solicitado`, com coluna de especialidade indicada nas duas últimas) posicionadas entre `Lista Principal` e `Pronto LEC - 1. Imediata`.
- As novas ações gravadas no **Histórico** SHALL registrar a transição exata com origem/destino em `APA realizada › Classificação: Reagendar consulta APA › <subclassificação>`.

#### Scenario: Classificar paciente de APA realizada para Reagendamento imediato
- **WHEN** o usuário na Lista Principal de `APA realizada` clica em `Reagendar consulta APA`, seleciona uma especialidade cirúrgica no dropdown e escolhe `2. Reagendamento imediato`
- **THEN** o paciente é movido para `APA realizada › Classificação: Reagendar consulta APA › 2. Reagendamento imediato`, incrementa o contador vermelho de `APA realizada` e o contador global de alertas, exibe a especialidade indicada no card da ação e registra a transição exata no Histórico

#### Scenario: Ordem das classificações em APA realizada
- **WHEN** o usuário seleciona o painel `APA realizada`
- **THEN** a barra de classificações exibe, nesta exata ordem da esquerda para a direita: `Lista Principal`, `Classificação: Reagendar consulta APA`, `Classificação: Paciente pronto no Sistema LEC`, `Classificação: Procedimento já realizado` e `Classificação: Sem seguimento cirúrgico`
