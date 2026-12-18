# Spec Delta

## Purpose

Exibir todas as ocorrências repetidas de exames pré-operatórios, consultas pré-operatórias e cirurgias pós-APA dentro de cards unificados (ordenados do mais antigo para o mais recente), aplicando coloração uniforme quando todos os status coincidem ou cabeçalho branco/transparente com retângulos coloridos individuais quando há divergência de status.

## ADDED Requirements

### Requirement: Histórico unificado em cards de Exames Pré-Operatórios e Consultas Pré-Operatórias
Nas visões **Consulta EPO realizada** e **APA realizada** do módulo **Jornada Pré-operatória**, o sistema SHALL buscar e exibir **todas** as ocorrências registradas no AGHU dentro da janela temporal configurada (`janela_meses`), agrupadas em um único card por exame (sigla) ou por consulta pré-operatória (sigla da grade):
- Para **Exames Pré-Operatórios**:
  - Todas as solicitações não canceladas (`sit_codigo <> 'CA'`) da mesma sigla de exame dentro da janela temporal SHALL ser consolidadas em **1 único card** daquele exame (ex.: `Creatinina`).
  - Abaixo da linha divisória do card, todas as ocorrências SHALL aparecer ordenadas **da mais antiga para a mais recente** (de cima para baixo), exibindo status e data de cada uma.
  - O resumo de liberação (`X/Y Liberado(s)`) e os filtros de situação dos exames SHALL continuar considerando o status atual (ocorrência mais recente) de cada exame único.
- Para **Consultas Pré-Operatórias**:
  - Todas as consultas da mesma grade pré-operatória dentro da janela temporal SHALL ser consolidadas em **1 único card** daquela grade.
  - Abaixo da linha divisória do card, todas as ocorrências SHALL aparecer ordenadas **da mais antiga para a mais recente** (de cima para baixo), exibindo status e data/hora de cada uma.
  - Os filtros por situação da consulta pré-operatória SHALL continuar considerando o status atual (ocorrência mais recente) de cada grade.

#### Scenario: Mesmo exame solicitado duas vezes com o mesmo status
- **WHEN** um paciente possui duas solicitações de `Creatinina` na janela do AGHU, ambas com status `Liberado` (uma em 10/08 e outra em 15/12)
- **THEN** é exibido apenas **1 card** de `Creatinina`, colorido integralmente em verde (cor de `Liberado`), listando abaixo da linha divisória primeiro `LIBERADO · 10/08` e abaixo `LIBERADO · 15/12`

#### Scenario: Mesmo exame solicitado duas vezes com status divergentes
- **WHEN** um paciente possui duas solicitações de `Creatinina` na janela do AGHU, sendo a anterior `Liberado` (10/08) e a mais recente `Coletado` (15/12)
- **THEN** é exibido apenas **1 card** de `Creatinina` com a área da nomenclatura em fundo **branco/transparente**, e abaixo da linha divisória dois retângulos individuais na ordem cronológica crescente: o primeiro em verde (`LIBERADO · 10/08`) e o segundo em azul (`COLETADO · 15/12`)

#### Scenario: Mesma consulta pré-operatória com falta anterior e agendamento futuro
- **WHEN** um paciente possui duas consultas na grade `RIS`, sendo a primeira `Falta do paciente` (05/10) e a segunda `Agendado` (20/12)
- **THEN** é exibido apenas **1 card** de `RIS` com cabeçalho em fundo branco/transparente e, abaixo da linha divisória, primeiro o retângulo vermelho/rosa (`FALTA DO PACIENTE · 05/10`) e abaixo o retângulo azul (`AGENDADO · 20/12`)

---

### Requirement: Unificação de cards do mesmo procedimento em Cirurgia pós-APA
Na visão **APA realizada**, a coluna **Cirurgia pós-APA** (`data >= data da APA`) SHALL unificar múltiplos registros cirúrgicos do **mesmo procedimento** em **1 único card por procedimento**, obedecendo à mesma regra de ordenação e coloração:
- O agrupamento SHALL usar o identificador oficial do procedimento cirúrgico no AGHU (ou nome normalizado quando o identificador estiver ausente).
- Abaixo da linha divisória do card do procedimento, todas as ocorrências cirúrgicas daquele procedimento SHALL ser listadas **da mais antiga para a mais recente** (status e data/hora).
- Se todas as ocorrências do procedimento tiverem o **mesmo status**, todo o card SHALL receber a cor daquele status.
- Se houver **pelo menos uma divergência de status** entre as ocorrências do procedimento (por exemplo, `Cancelada` seguida de `Realizada`), a área superior (nomenclatura do procedimento e especialidade) SHALL ficar com fundo **branco/transparente** e cada linha de status/data abaixo da linha divisória SHALL aparecer dentro de um retângulo colorido na cor correspondente ao respectivo status.

#### Scenario: Mesmo procedimento cirúrgico cancelado anteriormente e realizado depois
- **WHEN** um paciente na visão `APA realizada` possui duas cirurgias pós-APA para o mesmo procedimento `#316 COLOSTOMIA`, sendo a primeira `Cancelada` (01/11) e a segunda `Realizada` (18/11)
- **THEN** a coluna `Cirurgia pós-APA` exibe **1 único card** para `#316 COLOSTOMIA` com a área superior branca/transparente e, abaixo da divisória, primeiro o retângulo vermelho/rosa (`CANCELADA · 01/11`) e abaixo o retângulo verde (`REALIZADA · 18/11`)

#### Scenario: Mesmo procedimento cirúrgico com duas ocorrências de mesmo status
- **WHEN** um paciente possui duas cirurgias pós-APA para o mesmo procedimento, ambas com status `Realizada`
- **THEN** é exibido **1 único card** integralmente verde listando as duas datas/status da mais antiga para a mais recente abaixo da divisória

---

### Requirement: Exportação Excel refletindo o histórico completo das ocorrências
Ao exportar para Excel (`.xlsx`) as visões **Consulta EPO realizada** ou **APA realizada**, o sistema SHALL expandir as ocorrências históricas (ordenadas da mais antiga para a mais recente) de exames pré-op, consultas pré-op e cirurgias pós-APA dentro da planilha exportada, preservando a mesclagem vertical das colunas de identificação do paciente.

#### Scenario: Planilha Excel inclui todas as ocorrências históricas do paciente
- **WHEN** o usuário exporta para Excel um paciente que possui 2 ocorrências de `Creatinina` na janela temporal
- **THEN** a planilha apresenta ambas as ocorrências em ordem cronológica crescente (mais antiga para mais recente) com suas respectivas datas e status
