# Spec Delta

## Purpose

Disponibiliza o menu expansível "Outras Solicitações" na barra lateral (inicialmente restrito ao perfil ADMIN e sinalizado com ícone de reloginho) contendo os submenus "Urgência", "Internado" e "Substituição LEC", com fluxos completos de criação, edição enquanto pendente, aprovação/rejeição, solicitação de exclusão pós-aprovação com alerta, busca automática de paciente e cirurgias futuras no AGHU para Substituição LEC, e rastreamento no Histórico.

## ADDED Requirements

### Requirement: Menu expansível Outras Solicitações restrito inicialmente ao perfil ADMIN
O sistema SHALL exibir na barra lateral o menu `Outras Solicitações` com ícone de reloginho (`ClockIcon` em destaque) visível e acessível exclusivamente ao perfil `ADMIN`, expandindo ao clique os três submenus `Urgência`, `Internado` e `Substituição LEC`, acompanhados de contadores vermelhos de solicitações pendentes isolados dos demais menus.

#### Scenario: Acesso ao menu Outras Solicitações pelo perfil ADMIN
- **WHEN** um usuário com perfil `ADMIN` visualiza a barra lateral e clica em `Outras Solicitações`
- **THEN** o menu exibe o ícone de reloginho, expande os submenus `Urgência`, `Internado` e `Substituição LEC` e exibe o badge vermelho de alertas pendentes quando houver solicitações pendentes

#### Scenario: Ocultação e bloqueio de rota para perfis não-ADMIN
- **WHEN** um usuário com perfil diferente de `ADMIN` acessa o sistema ou tenta navegar diretamente para `/outras-solicitacoes/*`
- **THEN** o menu `Outras Solicitações` não é exibido na barra lateral e a rota redireciona o usuário para `/interacoes`

### Requirement: Fluxo de Inclusão e Acompanhamento para Urgência e Internado
O sistema SHALL disponibilizar nos submenus `Urgência` e `Internado` páginas com estrutura equivalente contendo a seção `Nova Solicitação de Inclusão` (exclusivamente inclusão) e a seção `Acompanhamento das Solicitações de Inclusão` dividida em `Solicitações Pendentes` (permitindo editar enquanto não aprovada, aprovar e rejeitar) e `Solicitações Concluídas` (permitindo solicitar exclusão apenas para solicitações aprovadas, gerando novo alerta pendente).

#### Scenario: Criação, edição enquanto pendente e aprovação de solicitação de Urgência ou Internado
- **WHEN** o usuário envia uma nova solicitação de inclusão em `Urgência` ou `Internado`
- **THEN** a solicitação aparece em `Solicitações Pendentes`, incrementa o alerta pendente, pode ser editada enquanto permanecer pendente e pode ser aprovada ou rejeitada pela equipe responsável

#### Scenario: Solicitação de exclusão apenas para solicitações aprovadas
- **WHEN** uma solicitação de inclusão em `Urgência` ou `Internado` está na subseção `Solicitações Concluídas` com status `Aprovada`
- **THEN** o sistema exibe a ação `Solicitar Exclusão` (não exibida em solicitações rejeitadas), que ao ser confirmada cria uma nova solicitação pendente de exclusão em `Solicitações Pendentes` gerando alerta para a equipe

### Requirement: Fluxo de Substituição LEC com consulta de paciente e cirurgias agendadas no AGHU
O sistema SHALL disponibilizar no submenu `Substituição LEC` o formulário de nova solicitação exigindo o prontuário do paciente a ser substituído (preenchendo automaticamente nome, data de nascimento e nome da mãe via AGHU e listando procedimentos agendados no AGHU para hoje ou data posterior com ID, nome, especialidade, data e horário) e o prontuário do paciente substituto (preenchendo automaticamente nome, data de nascimento e nome da mãe via AGHU), reforçando que o substituto já deve possuir Aviso Cirúrgico feito no Sistema LEC.

#### Scenario: Paciente substituído com múltiplos procedimentos agendados no AGHU
- **WHEN** o usuário informa o prontuário do paciente a ser substituído e o AGHU retorna mais de um procedimento cirúrgico agendado para a data atual ou posterior
- **THEN** o sistema exibe nome, data de nascimento e nome da mãe do paciente e apresenta todos os procedimentos agendados (com ID, nome, especialidade, data e horário) para que o usuário selecione exatamente qual será substituído

#### Scenario: Paciente substituído sem procedimento agendado no AGHU
- **WHEN** o usuário informa o prontuário do paciente a ser substituído e não há procedimento cirúrgico agendado no AGHU para a data atual ou posterior
- **THEN** o sistema informa claramente que não há procedimento agendado no AGHU para esse paciente, mas permite prosseguir com o envio da solicitação de substituição normalmente

#### Scenario: Preenchimento do paciente substituto e reforço do Aviso Cirúrgico
- **WHEN** o usuário informa o prontuário do paciente substituto no formulário de `Substituição LEC`
- **THEN** o sistema preenche automaticamente nome, data de nascimento e nome da mãe via AGHU e exibe aviso em destaque reforçando que o procedimento desse paciente substituto já deve ter tido o Aviso Cirúrgico feito no Sistema LEC

### Requirement: Rastreamento no Histórico e isolamento de alertas
O sistema SHALL registrar todas as criações, edições, aprovações, rejeições e solicitações de exclusão do menu `Outras Solicitações` no menu `Histórico` sob `Origem / Menu = Outras Solicitações`, mantendo seus contadores de pendências isolados dos contadores de `Solicitações LEC` e `Jornada Pré-operatória`.

#### Scenario: Consulta de eventos de Outras Solicitações no Histórico
- **WHEN** o usuário filtra o menu `Histórico` por `Origem / Menu = Outras Solicitações`
- **THEN** o sistema exibe os eventos de `Urgência`, `Internado` e `Substituição LEC` com seus respectivos tipos de ação e evento sem interferir nos badges de `Solicitações LEC`
