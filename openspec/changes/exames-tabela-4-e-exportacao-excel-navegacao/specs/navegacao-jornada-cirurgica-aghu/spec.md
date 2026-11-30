# Spec Delta

## Purpose

Unifica o monitoramento de exames e consultas pré-operatórias entre a Tabela 2 (Consulta EPO realizada) e a Tabela 4 (APA realizada) filtrando eventos solicitados no mesmo dia ou em dia posterior à respectiva consulta, atualiza o modal Consultas e Exames monitorados para 4 categorias e adiciona a exportação para Excel (.xlsx) com abas por subtabela e mesclagem multi-linhas de exames e consultas pré-operatórias.

## ADDED Requirements

### Requirement: Regras da exibição de exames pré-op. e consultas pré-op. nas Tabelas 2 e 4
O sistema SHALL exibir tanto na `Tabela 2 - Consulta EPO realizada` quanto na `Tabela 4 - APA realizada` os cards e filtros de `Exames Pré-Operatórios Solicitados` e `Consultas Pré-Operatórias`, mantendo na `Tabela 2` os exames e consultas solicitados dentro do intervalo de dados buscado (`janela_meses`) e exibindo na `Tabela 4` apenas os novos exames e consultas pré-operatórias solicitados/agendados no dia da APA ou após a APA (`dt_evento.date() >= dt_apa.date()`).

#### Scenario: Exibição de exames e consultas pré-operatórias nas Tabelas 2 e 4
- **WHEN** o usuário visualiza a `Tabela 2` ou a `Tabela 4`
- **THEN** o sistema exibe na `Tabela 2` os exames e consultas pré-operatórias dentro do intervalo de dados buscado e na `Tabela 4` apenas os exames e consultas pré-operatórias com data maior ou igual à data da consulta APA do paciente, disponibilizando os mesmos filtros de grupo/exame, situação de exames, situação de consultas pré-op e grades pré-op em ambas as tabelas

### Requirement: Estrutura de 4 categorias em Consultas e Exames monitorados
O sistema SHALL exibir no modal `Consultas e Exames monitorados` quatro categorias: `1. Grades de Enfermagem (EPO)`, `2. Grupos e Exames Pré-Operatórios`, `3. Grades de Consultas Pré-Operatórias` e `4. Grades da Avaliação Pré-Anestésica (APA)`, removendo a categoria `5. Grades de Consultas Solicitadas pela APA` e indicando nas legendas que os itens 2 e 3 alimentam as Tabelas 2 e 4.

#### Scenario: Visualização das 4 categorias e legendas no modal Consultas e Exames monitorados
- **WHEN** o usuário abre o modal `Consultas e Exames monitorados`
- **THEN** o sistema exibe as 4 categorias sem barra de rolagem, com o item 3 nomeado `3. Grades de Consultas Pré-Operatórias` e com as legendas indicando os estágios e tabelas alimentados por cada categoria

### Requirement: Exportação das tabelas e subtabelas da Navegação para Excel (.xlsx)
O sistema SHALL permitir exportar a tabela selecionada da Navegação para planilha Excel (`.xlsx`) mantendo os filtros aplicados na tela, exibindo na primeira linha o estágio/tabela (e subtabela), data/hora da exportação e intervalo de dados, gerando uma aba por subtabela nas tabelas que possuem subtabelas, omitindo a coluna de classificação/ação e mesclando verticalmente os dados do paciente nas `N` linhas de exames e consultas pré-operatórias nas Tabelas 2 e 4.

#### Scenario: Exportação de tabela com subtabelas e múltiplos exames/consultas pré-op
- **WHEN** o usuário clica em exportar para Excel na `Tabela 2` ou `Tabela 4` (ou em `1.2` e `3.2`)
- **THEN** o sistema gera um arquivo `.xlsx` onde cada subtabela (Lista Principal e cada subtabela/subdivisão) é uma aba separada com os filtros da tela aplicados, com a primeira linha identificando a tabela, a subtabela, a data/hora da exportação e o intervalo de dados, e nas Tabelas 2 e 4 gera `max(1, qtd_exames, qtd_consultas_preop)` linhas por paciente com as colunas comuns do paciente mescladas e colunas individuais filtráveis para exames e consultas pré-operatórias
