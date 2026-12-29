# Spec Delta

## Purpose

Define o comportamento completo do módulo Suporte, permitindo o envio de solicitações direcionadas aos perfis Admin ou Gestão LEC, o acompanhamento das solicitações enviadas e recebidas conforme as regras de cada perfil, o atendimento com indicação de status e comentário obrigatório em não atendimento, a exibição de alertas vermelhos individuais na barra lateral e a auditoria no menu Histórico.

## ADDED Requirements

### Requirement: Acesso ao módulo Suporte na barra lateral
The system SHALL display a `Suporte` navigation item in the sidebar immediately below `Usuários` and allow every authenticated user (regardless of active profile) to access the `/suporte` view.

#### Scenario: Usuário autenticado visualiza e acessa o módulo Suporte
- **WHEN** qualquer usuário autenticado (incluindo perfis de Especialidade, EPO Generalista, Bloco Cirúrgico, Nenhum/Observador, Gestão LEC ou Admin) acessa o sistema
- **THEN** o menu `Suporte` aparece abaixo do menu `Usuários` na barra lateral e navega para a tela `/suporte` sem redirecionamento indevido

### Requirement: Envio de solicitações de suporte conforme o perfil ativo
The system SHALL allow all non-Admin profiles to submit open-text support requests targeted to `Admin` or `Gestão LEC`, restricting `Gestão LEC` to send only to `Admin` and forbidding `Admin` from submitting requests.

#### Scenario: Perfil comum envia solicitação para Admin ou Gestão LEC
- **WHEN** um usuário com perfil diferente de `Admin` e `Gestão LEC` (ex.: Especialidade, EPO Generalista, Bloco Cirúrgico ou Nenhum) seleciona o destinatário (`Admin` ou `Gestão LEC`), preenche a mensagem de campo aberto e envia
- **THEN** a solicitação é registrada com status `PENDENTE`, vinculada ao perfil solicitante e ao destinatário escolhido

#### Scenario: Perfil Gestão LEC envia solicitação sempre para Admin
- **WHEN** um usuário com perfil ativo `Gestão LEC` acessa o formulário de envio do Suporte
- **THEN** o destinatário é fixado exclusivamente em `Admin` (sem opção de envio para `Gestão LEC`), e qualquer tentativa de envio destinada a `Gestão LEC` é rejeitada pelo backend

#### Scenario: Perfil Admin não pode enviar solicitações
- **WHEN** um usuário com perfil ativo `Admin` acessa o módulo Suporte
- **THEN** o formulário de envio de nova solicitação não é exibido e qualquer requisição direta de criação de solicitação por `Admin` é bloqueada pelo backend com erro de permissão (`403`)

#### Scenario: Mensagem vazia bloqueada
- **WHEN** um usuário tenta enviar uma solicitação com o campo de mensagem vazio ou contendo apenas espaços
- **THEN** o sistema impede o envio e informa que a mensagem é obrigatória

### Requirement: Acompanhamento das solicitações enviadas pelo próprio perfil
The system SHALL allow every profile except `Admin` to track all support requests submitted by users of their active profile, ordered from newest to oldest.

#### Scenario: Visualização das solicitações enviadas pelo perfil ativo
- **WHEN** um usuário com perfil diferente de `Admin` (incluindo `Gestão LEC`, Especialidades específicas e demais perfis) consulta suas solicitações enviadas no módulo Suporte
- **THEN** são exibidas exclusivamente as solicitações (pendentes e respondidas) originadas por usuários daquele perfil específico ativo (uma especialidade nunca visualiza solicitações de outra especialidade), ordenadas de cima para baixo da mais recente para a mais antiga, mostrando destinatário atual, eventuais transferências, data/hora, usuário solicitante, mensagem, status e eventual resposta/comentário

### Requirement: Transferência de solicitação pendente entre Gestão LEC e Admin
The system SHALL allow `Gestão LEC` to transfer a pending request addressed to `Gestão LEC` to `Admin`, and `Admin` to transfer a pending request addressed to `Admin` (not originated by `Gestão LEC`) to `Gestão LEC`, with an optional transfer comment.

#### Scenario: Gestão LEC transfere solicitação pendente para Admin
- **WHEN** um usuário com perfil ativo `Gestão LEC` transfere uma solicitação `PENDENTE` destinada à `Gestão LEC` para `Admin`, informando ou não um comentário de transferência
- **THEN** o destinatário atual muda para `Admin`, a solicitação continua `PENDENTE`, o histórico de transferências (origem, destino, usuário, data/hora e comentário) fica registrado e visível na solicitação, o alerta vermelho diminui em `Gestão LEC` e soma em `Admin`, e um evento de transferência é gravado no `Histórico` com origem `Suporte`

#### Scenario: Admin transfere solicitação pendente para Gestão LEC
- **WHEN** um usuário com perfil ativo `Admin` transfere uma solicitação `PENDENTE` destinada ao `Admin` (originada por outro perfil que não `Gestão LEC`) para `Gestão LEC`, informando ou não um comentário de transferência
- **THEN** o destinatário atual muda para `Gestão LEC`, a solicitação continua `PENDENTE`, a transferência e seu comentário ficam visíveis na solicitação, o alerta vermelho diminui em `Admin` e soma em `Gestão LEC`, e um evento de transferência é gravado no `Histórico` com origem `Suporte`

#### Scenario: Bloqueio de transferência de volta para o próprio solicitante
- **WHEN** uma solicitação `PENDENTE` destinada ao `Admin` foi enviada originalmente pelo perfil `Gestão LEC`
- **THEN** o sistema não permite transferi-la de volta para `Gestão LEC` (evitando que o solicitante receba a própria demanda para atendimento)

### Requirement: Atendimento e acompanhamento das solicitações por Admin e Gestão LEC
The system SHALL allow `Admin` and `Gestão LEC` to view and answer support requests addressed to their respective profile with an attended or not-attended decision and response comment (mandatory when not attended), and SHALL allow `Admin` to view (without generating Admin alerts) support requests addressed to `Gestão LEC`.

#### Scenario: Atendimento de solicitação destinada ao próprio perfil (Atendida)
- **WHEN** um usuário com perfil ativo `Admin` (para solicitações destinadas a `Admin`) ou `Gestão LEC` (para solicitações destinadas a `Gestão LEC`) marca uma solicitação pendente como `Atendida`, com ou sem comentário opcional
- **THEN** a solicitação passa para o status `ATENDIDA`, registra usuário, perfil, data/hora e comentário de resposta, sai da lista de pendentes e passa para a lista de respondidas

#### Scenario: Não atendimento exige comentário obrigatório
- **WHEN** um usuário `Admin` ou `Gestão LEC` tenta marcar uma solicitação pendente como `Não atendida` sem informar comentário de resposta
- **THEN** o sistema bloqueia o envio (no frontend e no backend) exigindo o preenchimento obrigatório do comentário

#### Scenario: Ordenação de pendentes e respondidas
- **WHEN** `Admin` ou `Gestão LEC` visualiza as filas de solicitações recebidas (ou `Admin` visualiza a fila destinada à `Gestão LEC`)
- **THEN** a lista de **Pendentes** é ordenada de cima para baixo **da mais antiga para a mais recente** (por data de envio), e a lista de **Respondidas** é ordenada de cima para baixo **da mais recente para a mais antiga** (por data de resposta)

#### Scenario: Admin acompanha solicitações destinadas à Gestão LEC sem gerar alerta para Admin
- **WHEN** o usuário com perfil ativo `Admin` abre a seção de acompanhamento das solicitações enviadas para `Gestão LEC`
- **THEN** o Admin visualiza tanto as pendentes (mais antiga → mais recente) quanto as respondidas (mais recente → mais antiga) da `Gestão LEC` em modo de acompanhamento (somente leitura para o perfil Admin), e essas pendências não somam no alerta vermelho do perfil Admin

### Requirement: Alerta vermelho individual por perfil na barra lateral
The system SHALL display a red alert badge next to `Suporte` in the sidebar exclusively for `Admin` and `Gestão LEC`, showing the count of `PENDENTE` requests addressed to the currently active profile.

#### Scenario: Contagem de alerta para Admin e Gestão LEC
- **WHEN** existem 2 solicitações pendentes para `Admin` e 5 pendentes para `Gestão LEC`
- **THEN** o perfil `Admin` vê o alerta vermelho `2` ao lado de `Suporte`, o perfil `Gestão LEC` vê o alerta vermelho `5`, e os demais perfis não exibem badge de alerta

#### Scenario: Atualização imediata do alerta após envio ou resposta
- **WHEN** uma solicitação é enviada para o perfil destinatário ou respondida por `Admin` ou `Gestão LEC`
- **THEN** o contador de alertas da barra lateral é atualizado imediatamente refletindo o novo total de pendências

### Requirement: Registro das solicitações e respostas no menu Histórico
The system SHALL record both the creation and the response of every support request in the `Histórico` module with `origem_menu` equal to `Suporte`, without polluting the pending counter of `Solicitações LEC`.

#### Scenario: Solicitação e resposta exibidas no Histórico com origem Suporte
- **WHEN** uma solicitação de suporte é criada e posteriormente respondida (atendida ou não atendida)
- **THEN** ambos os eventos aparecem no menu `Histórico` com `Origem / Menu` = `Suporte` (filtráveis por `Suporte` e por ação `Solicitação de Suporte`), exibindo origem, destino, mensagem e comentário de resposta em `Ver Detalhes`, sem incrementar o contador de pendências do menu `Solicitações LEC`
