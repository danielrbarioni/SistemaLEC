# Spec Delta

## Purpose

Controlar, por perfil de especialidade cirúrgica, a habilitação ou desabilitação única do acesso aos menus Solicitações LEC (visualização e ações) e Pacientes LEC (visualização), gerenciada por Admin e Gestão LEC no menu Usuários com confirmação e auditoria no Histórico.

## ADDED Requirements

### Requirement: Ação única de habilitação/desabilitação por especialidade no menu Usuários
O sistema SHALL disponibilizar, no menu **Usuários** (lista de Perfis Disponíveis), uma ação única de habilitar ou desabilitar o acesso aos menus **Solicitações LEC** e **Pacientes LEC** para cada perfil do tipo `ESPECIALIDADE`, obedecendo às seguintes regras:
- A ação SHALL ser permitida exclusivamente para usuários atuando com perfil ativo `ADMIN` ou `GESTAO_LEC`; demais perfis (`ESPECIALIDADE`, `EPO_GENERALISTA`, `BLOCO_CIRURGICO`, `NENHUM`, `OBSERVADOR`) SHALL NOT visualizar o botão de alternância e SHALL receber HTTP 403 se tentarem acionar a API diretamente.
- A ação SHALL aplicar-se somente a perfis do tipo `ESPECIALIDADE`; tentativas na API contra perfis de outros tipos (`ADMIN`, `GESTAO_LEC`, etc.) SHALL ser rejeitadas com HTTP 400.
- Antes de efetivar a habilitação ou desabilitação na interface, o sistema SHALL exibir uma confirmação explícita identificando a especialidade alvo e informando o efeito conjunto sobre os menus **Solicitações LEC** (visualização e ações) e **Pacientes LEC** (visualização).
- Cada perfil do tipo `ESPECIALIDADE` SHALL exibir visualmente na lista de perfis seu estado atual de acesso aos menus LEC (`Habilitado` ou `Desabilitado`).
- Todos os perfis de especialidade já existentes no banco de dados e todos os novos perfis de especialidade criados SHALL iniciar com o acesso **habilitado** por padrão (`acesso_menus_lec = true`).

#### Scenario: Gestão LEC desabilita uma especialidade com confirmação
- **WHEN** um usuário com perfil ativo `GESTAO_LEC` clica na ação de desabilitar acesso LEC na especialidade `ORTOPEDIA` no menu **Usuários** e confirma no modal de confirmação
- **THEN** o sistema persiste `acesso_menus_lec = false` para o perfil `ORTOPEDIA`, atualiza o indicador visual para desabilitado e passa a exibir a ação de habilitar para essa especialidade

#### Scenario: Admin reabilita uma especialidade previamente desabilitada
- **WHEN** um usuário com perfil ativo `ADMIN` clica na ação de habilitar acesso LEC na especialidade `ORTOPEDIA` (atualmente desabilitada) e confirma no modal de confirmação
- **THEN** o sistema persiste `acesso_menus_lec = true` para o perfil `ORTOPEDIA`, atualiza o indicador visual para habilitado e restaura o acesso dessa especialidade aos menus **Solicitações LEC** e **Pacientes LEC**

#### Scenario: Cancelamento da confirmação não altera o estado
- **WHEN** um usuário `ADMIN` ou `GESTAO_LEC` clica na ação de habilitar/desabilitar uma especialidade e cancela o modal de confirmação
- **THEN** nenhuma requisição de alteração é enviada, o estado da especialidade permanece inalterado e nenhum registro é criado no Histórico

#### Scenario: Usuário de especialidade não pode alternar habilitação
- **WHEN** um usuário com perfil ativo `ESPECIALIDADE` acessa o menu **Usuários** ou tenta chamar diretamente o endpoint de alteração de acesso LEC
- **THEN** o botão de habilitar/desabilitar não é exibido na interface e a chamada direta à API retorna HTTP 403

#### Scenario: Especialidades existentes e novas iniciam habilitadas
- **WHEN** a migração é aplicada a um banco existente ou um novo perfil de especialidade é criado
- **THEN** o campo `acesso_menus_lec` assume valor `true` (habilitado) sem interromper o acesso atual das especialidades

---

### Requirement: Restrição de visualização e navegação baseada no perfil ativo (incluindo múltiplas especialidades)
O sistema SHALL controlar a visibilidade dos menus **Solicitações LEC** e **Pacientes LEC** e o acesso às suas rotas (`/interacoes` e `/pacientes`) exclusivamente a partir do **perfil ativo** selecionado pelo usuário:
- Quando o perfil ativo for do tipo `ESPECIALIDADE` com `acesso_menus_lec = false`, o sistema SHALL ocultar ambos os menus (**Solicitações LEC** e **Pacientes LEC**) na barra lateral e SHALL redirecionar qualquer tentativa de acesso às rotas `/interacoes` ou `/pacientes` (incluindo login, acesso à raiz `/`, digitação direta de URL, recarregamento de página ou troca de perfil enquanto estiver em uma dessas telas) para o menu **Histórico** (`/historico`).
- Quando o usuário possuir vínculos com 2 ou mais especialidades (por exemplo, uma habilitada e outra desabilitada), o sistema SHALL permitir visualizar e realizar ações em **Solicitações LEC** e visualizar **Pacientes LEC** apenas enquanto estiver selecionada uma especialidade habilitada, ocultando e bloqueando imediatamente ao alternar para a especialidade desabilitada.
- Mesmo com os menus **Solicitações LEC** e **Pacientes LEC** desabilitados para a especialidade ativa, os menus **Histórico**, **Usuários** e o link externo **Acesso Sistema LEC** SHALL permanecer visíveis e funcionais.
- Perfis que não são do tipo `ESPECIALIDADE` (`ADMIN`, `GESTAO_LEC`, `EPO_GENERALISTA`) SHALL NOT ter seu acesso aos menus **Solicitações LEC** e **Pacientes LEC** bloqueado por esta configuração (exceto se um `ADMIN` selecionar explicitamente um perfil de especialidade desabilitada no alternador de perfil, caso em que a interface espelha o comportamento daquela especialidade).

#### Scenario: Usuário com duas especialidades alterna entre habilitada e desabilitada
- **WHEN** um usuário vinculado a `ORTOPEDIA` (habilitada) e `UROLOGIA` (desabilitada) seleciona o perfil `ORTOPEDIA`
- **THEN** os menus **Solicitações LEC** e **Pacientes LEC** são exibidos na barra lateral e o usuário consegue visualizar ambas as telas e realizar ações em **Solicitações LEC**
- **WHEN** esse mesmo usuário altera o perfil ativo para `UROLOGIA` enquanto está em `/interacoes` ou `/pacientes`
- **THEN** ambos os menus desaparecem da barra lateral e o sistema redireciona o usuário imediatamente para `/historico`

#### Scenario: Login com especialidade desabilitada
- **WHEN** um usuário cujo perfil inicial é uma especialidade com `acesso_menus_lec = false` realiza login
- **THEN** o sistema não abre `/interacoes` nem exibe **Solicitações LEC** ou **Pacientes LEC** na barra lateral, direcionando-o para `/historico` mantendo acessíveis **Histórico**, **Usuários** e **Acesso Sistema LEC**

#### Scenario: Acesso direto por URL com especialidade desabilitada
- **WHEN** um usuário com especialidade ativa desabilitada tenta acessar diretamente `/interacoes` ou `/pacientes`
- **THEN** o roteador bloqueia a navegação para essas telas e redireciona o usuário para `/historico`

---

### Requirement: Bloqueio defensivo no backend para ações de Solicitações LEC com especialidade desabilitada
O backend SHALL validar em tempo real, consultando o estado persistido do perfil ativo no banco de dados SQLite, todas as operações de escrita e ação vinculadas ao menu **Solicitações LEC** (criação de solicitação, edição de solicitação, alteração/cancelamento de status de solicitação, cancelamento de standby e atualização de status local):
- Se o perfil ativo no token for do tipo `ESPECIALIDADE` e o registro correspondente em `perfis` possuir `acesso_menus_lec = false`, o backend SHALL rejeitar a operação com HTTP 403 e mensagem explicativa clara.
- A validação SHALL ter efeito imediato mesmo para usuários já autenticados antes da desabilitação, sem exigir novo login.
- Os endpoints de leitura necessários ao funcionamento do menu **Histórico** (`GET /api/solicitacoes`, `GET /api/pacientes`, `GET /api/usuarios`) SHALL continuar respondendo normalmente para a especialidade desabilitada.

#### Scenario: Tentativa de criar ou editar Solicitação LEC após especialidade ser desabilitada
- **WHEN** `GESTAO_LEC` desabilita a especialidade `UROLOGIA` e um usuário já logado com o perfil ativo `UROLOGIA` tenta enviar uma criação, edição ou cancelamento em `/api/solicitacoes`
- **THEN** o backend retorna HTTP 403 informando que a especialidade está desabilitada nos menus Solicitações LEC e Pacientes LEC e nenhuma alteração é persistida

#### Scenario: Usuário com especialidade desabilitada acessa o menu Histórico normalmente
- **WHEN** um usuário com perfil ativo `UROLOGIA` (desabilitada) abre o menu **Histórico**
- **THEN** o sistema carrega normalmente o histórico filtrado pela sua especialidade sem erros de autorização

---

### Requirement: Registro de auditoria no menu Histórico
Sempre que a habilitação ou desabilitação de uma especialidade nos menus **Solicitações LEC** e **Pacientes LEC** alterar efetivamente o estado persistido do perfil, o sistema SHALL registrar um evento no **Histórico** com os seguintes atributos:
- **Origem / Menu**: `Usuários`
- **Ação**: `Edição de Perfil` (código `EDITAR_PERFIL`)
- **Tipo de Evento**: `Execução` (`EXECUCAO`)
- **Status**: `CONCLUIDO`
- **Especialidade**: nome da especialidade alterada
- **Perfil Executor e Usuário Executor**: perfil ativo (`ADMIN` ou `GESTAO_LEC`) e usuário que realizou a ação
- **Descrição / Detalhes**: texto explícito contendo o nome do perfil/especialidade e informando se a especialidade foi **habilitada** ou **desabilitada** nos menus **Solicitações LEC** e **Pacientes LEC**.
- Caso o valor enviado seja igual ao estado já persistido (sem mudança efetiva), o sistema SHALL NOT registrar evento duplicado no Histórico.

#### Scenario: Auditoria de desabilitação exibida no Histórico
- **WHEN** um usuário `GESTAO_LEC` desabilita a especialidade `CARDÍACA` nos menus Solicitações LEC e Pacientes LEC
- **THEN** é gravado um registro no Histórico com Origem `Usuários`, Ação `Edição de Perfil`, Tipo de Evento `Execução`, Status `CONCLUIDO`, Especialidade `CARDÍACA` e descrição informando claramente que a especialidade `CARDÍACA` foi desabilitada nos menus Solicitações LEC e Pacientes LEC

#### Scenario: Auditoria de habilitação exibida no Histórico
- **WHEN** um usuário `ADMIN` habilita novamente a especialidade `CARDÍACA` nos menus Solicitações LEC e Pacientes LEC
- **THEN** é gravado um registro no Histórico com Origem `Usuários`, Ação `Edição de Perfil`, Tipo de Evento `Execução`, Status `CONCLUIDO`, Especialidade `CARDÍACA` e descrição informando claramente que a especialidade `CARDÍACA` foi habilitada nos menus Solicitações LEC e Pacientes LEC
