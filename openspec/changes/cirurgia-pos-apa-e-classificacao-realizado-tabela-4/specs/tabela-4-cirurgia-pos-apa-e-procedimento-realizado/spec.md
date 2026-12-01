# Spec Delta

## Purpose

Exibe na Tabela 4 (APA realizada) do menu Jornada Pré-operatória a indicação de cirurgias registradas no AGHU após a data da APA com filtro por presença e status, adiciona a classificação manual e subtabela "Procedimento já realizado" com reversão e histórico, e garante a relocalização automática diante de novas consultas EPO ou APA.

## ADDED Requirements

### Requirement: Coluna indicativa de cirurgia pós-APA (AGHU) na Tabela 4
O sistema SHALL exibir na `Tabela 4 - APA realizada` uma coluna indicando se há, no AGHU, alguma cirurgia registrada para o paciente com data igual ou posterior à data da consulta APA (`data da cirurgia >= data da APA`), mostrando quando houver a data da cirurgia, o ID/nome do procedimento cirúrgico e o status da cirurgia (`Realizada`, `Agendada`, `Em Preparo`, `Chamada`, `Em Transoperatório` ou `Cancelada`), ou indicando claramente quando não houver.

#### Scenario: Paciente com cirurgia registrada no AGHU no dia da APA ou após a APA
- **WHEN** o usuário visualiza a `Tabela 4 - APA realizada` para um paciente que possui uma ou mais cirurgias no AGHU com data igual ou posterior à data da consulta APA
- **THEN** a coluna exibe que há cirurgia pós-APA e apresenta para cada cirurgia a data, o ID e nome do procedimento cirúrgico e o status correspondente

#### Scenario: Paciente sem cirurgia registrada no AGHU a partir da data da APA
- **WHEN** o usuário visualiza a `Tabela 4 - APA realizada` para um paciente sem cirurgia no AGHU em data igual ou posterior à data da consulta APA (incluindo casos em que só existem cirurgias com data anterior à APA)
- **THEN** a coluna indica que não há cirurgia registrada a partir da APA

### Requirement: Filtro por presença e status da cirurgia pós-APA na Tabela 4
O sistema SHALL disponibilizar na `Tabela 4 - APA realizada` um filtro dedicado para a coluna de cirurgia pós-APA contemplando todas as possibilidades de resposta: todos os registros, com cirurgia pós-APA (qualquer status), sem cirurgia pós-APA e cada status individual de cirurgia (`Realizada`, `Agendada`, `Em Preparo`, `Chamada`, `Em Transoperatório` e `Cancelada`), mantendo esse filtro também na exportação Excel (`.xlsx`).

#### Scenario: Filtragem por presença ou status específico da cirurgia pós-APA
- **WHEN** o usuário seleciona uma opção no filtro `Cirurgia pós-APA (AGHU)` (por exemplo, `Sem cirurgia`, `Com cirurgia` ou `Realizada`)
- **THEN** a tabela exibe exclusivamente os pacientes que atendem ao critério selecionado e a exportação Excel (`.xlsx`) mantém o filtro aplicado e o registra no título da planilha

### Requirement: Classificação manual e subtabela Procedimento já realizado na Tabela 4
O sistema SHALL disponibilizar na `Tabela 4 - APA realizada` a classificação manual `Procedimento já realizado` (sem aplicação automática a partir da coluna do AGHU), com modal de confirmação, levando o paciente para a nova subtabela `Procedimento já realizado` (sem gerar alerta em número vermelho), permitindo reverter/desfazer a classificação de volta à `Lista Principal`, exportando essa subtabela em aba própria no Excel e registrando a execução e o cancelamento no menu `Histórico`.

#### Scenario: Classificação manual de paciente como Procedimento já realizado
- **WHEN** o usuário aciona e confirma a classificação `Procedimento já realizado` para um paciente na `Lista Principal` da `Tabela 4`
- **THEN** o paciente sai da `Lista Principal` e passa a constar na subtabela `Procedimento já realizado` (sem gerar alerta vermelho), sendo o evento registrado no `Histórico` com `Origem / Menu = Jornada Pré-operatória`, `Ação = Procedimento já realizado` e `Tipo de Evento = Execução`

#### Scenario: Reversão da classificação Procedimento já realizado para a Lista Principal
- **WHEN** o usuário aciona e confirma a opção de desfazer na subtabela `Procedimento já realizado`
- **THEN** o paciente retorna à `Lista Principal` da `Tabela 4` e o cancelamento é registrado no `Histórico` com `Tipo de Evento = Cancelamento`

### Requirement: Relocalização automática em novo evento EPO/APA e limpeza de cirurgias anteriores
O sistema SHALL relocalizar automaticamente o paciente sempre que surgir no AGHU um novo evento (nova consulta EPO ou nova consulta APA) posterior ao evento de referência atual, encerrando a classificação `Procedimento já realizado` do ciclo anterior e não exibindo na coluna de cirurgia pós-APA nenhum procedimento cuja data seja anterior à data da nova APA.

#### Scenario: Novo evento EPO ou nova APA após paciente classificado em Procedimento já realizado
- **WHEN** um paciente classificado em `Procedimento já realizado` na `Tabela 4` recebe uma nova consulta EPO ou nova consulta APA em data posterior no AGHU
- **THEN** o sistema relocaliza o paciente para a tabela correspondente ao novo evento (`1.1`, `1.2`, `2`, `3.1`, `3.2` ou `Lista Principal` da `4`), remove a classificação do ciclo anterior e, caso esteja na `Tabela 4` com a nova APA, não exibe cirurgias com data anterior à nova APA
