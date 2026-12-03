# Proposal

## Why

Na rotina do bloco cirúrgico e da Gestão LEC, o paciente a ser substituído em **Outras Solicitações > Substituição LEC** é sempre um paciente da LEC, mas o **paciente substituto** nem sempre provém da fila eletiva (LEC) — frequentemente trata-se de um paciente que entrará via **Urgência** ou **Internado**. Hoje a tela de Substituição LEC exige que o substituto seja obrigatoriamente um paciente da LEC com Aviso Cirúrgico realizado, impedindo registrar corretamente substituições em que a vaga liberada será ocupada por um paciente de Urgência ou Internado e desconectando o preenchimento obrigatório da respectiva solicitação complementar.

## What Changes

- **Seletor de origem do paciente substituto em Substituição LEC (`frontend/src/views/SubstituicaoLec.vue`)**:
  - Mantém o **Paciente a ser Substituído (Predecessor)** como paciente da LEC (busca no AGHU + seleção de procedimento agendado).
  - No bloco **Paciente Substituto**, passa a oferecer 3 opções de origem do substituto, mantendo **`LEC`** como padrão (caso principal):
    1. **Paciente da LEC** *(padrão)*: mantém integralmente o fluxo atual, exigindo o checkbox de confirmação de que o paciente substituto já teve o **Aviso Cirúrgico realizado no Sistema LEC**.
    2. **Paciente em Solicitação de Urgência**: oculta a exigência de Aviso Cirúrgico na LEC e apresenta aviso destacado + checkbox obrigatório de **ciência** de que o usuário ainda deverá concluir a solicitação no submenu **Urgência** após concluir a Substituição LEC.
    3. **Paciente em Solicitação de Internado**: oculta a exigência de Aviso Cirúrgico na LEC e apresenta aviso destacado + checkbox obrigatório de **ciência** de que o usuário ainda deverá concluir a solicitação no submenu **Internado** após concluir a Substituição LEC.
- **Redirecionamento automático e pré-preenchimento do substituto (`SubstituicaoLec.vue` → `OutrasSolicitacoesInclusao.vue`)**:
  - Ao concluir uma nova solicitação de Substituição LEC cujo substituto seja de **Urgência** ou **Internado**, a solicitação de Substituição LEC é gravada como `PENDENTE` (gerando alerta imediato no submenu **Substituição LEC**) e o usuário é redirecionado automaticamente para `/outras-solicitacoes/urgencia` ou `/outras-solicitacoes/internado`.
  - A tela de destino (**Urgência** ou **Internado**) recebe os parâmetros da substituição recém-criada (`origem_substituicao` e `prontuario`), exibe um banner de continuidade do fluxo e pré-carrega automaticamente os dados do paciente substituto no AGHU (prontuário, nome, data de nascimento, nome da mãe e leito/internação ativa).
  - Ao concluir a segunda solicitação (**Urgência** ou **Internado**), esta também é gravada como `PENDENTE`, resultando em alertas pendentes ativos nos **dois submenus utilizados** (e contabilizados no badge total de **Outras Solicitações**).
- **Validação backend, rastreabilidade cruzada e histórico (`src/routers/outras_solicitacoes.py`)**:
  - Valida `tipo_substituto` (`LEC`, `URGENCIA` ou `INTERNADO`, padrão retrocompatível `LEC`), exigindo `aviso_cirurgico_confirmado=True` quando `LEC` e `ciencia_solicitacao_complementar=True` quando `URGENCIA` ou `INTERNADO`, tanto em `POST` quanto em `PUT`.
  - Registra a origem do substituto e eventual vínculo cruzado (`substituicao_origem_id` ↔ `solicitacao_complementar_id`) em `dados_json` e na descrição gravada no **Histórico**, sem exigir migração destrutiva no SQLite.
  - Nos cards de acompanhamento da **Substituição LEC**, exibe a origem do substituto (`LEC`, `Urgência` ou `Internado`), o status/ID da solicitação complementar vinculada e um atalho direto para preenchê-la caso o usuário tenha interrompido o fluxo antes de concluir a segunda etapa.
- **Detecção e vinculação de solicitação pré-existente (ordem inversa)**:
  - Quando o usuário selecionar origem **Urgência** ou **Internado** em **Substituição LEC** para um paciente substituto que já possui uma solicitação de **Urgência** ou **Internado** pendente/aprovada (não excluída), o sistema detecta e lista automaticamente essa(s) solicitação(ões), permitindo escolher entre **vincular diretamente** à solicitação já existente (dispensando nova ciência, evitando redirecionamento/duplicidade e realizando o vínculo bidirecional) ou **cadastrar uma nova solicitação complementar**.

## Capabilities

### New Capabilities
- `substituicao-lec-substituto-multiorigem`: Suporte a paciente substituto originário da LEC, Urgência ou Internado em **Outras Solicitações > Substituição LEC**, com termo de ciência específico, redirecionamento automático para o submenu complementar, pré-preenchimento do paciente substituto, rastreabilidade bidirecional e geração de alertas pendentes em ambos os submenus utilizados.

### Modified Capabilities
<!-- Nenhuma capability em openspec/specs/ é alterada por esta mudança. -->

## Impact

- **Backend**: [outras_solicitacoes.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/outras_solicitacoes.py) — validação de `tipo_substituto` e termos de confirmação/ciência em `POST` e `PUT`, vínculo cruzado em `dados_json` quando uma inclusão de `URGENCIA`/`INTERNADO` referencia `substituicao_origem_id`, e enriquecimento do texto salvo no `Histórico`.
- **Frontend**:
  - [SubstituicaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/SubstituicaoLec.vue) — seletor de origem do substituto (`LEC` / `Urgência` / `Internado`), alternância entre confirmação de Aviso Cirúrgico LEC e ciência de solicitação complementar, redirecionamento automático pós-envio, edição com reidratação e exibição nos cards de acompanhamento (com atalho de retomada caso pendente de envio complementar).
  - [OutrasSolicitacoesInclusao.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/OutrasSolicitacoesInclusao.vue) — leitura de query params `origem_substituicao` e `prontuario`, banner de continuidade de substituição, pré-busca automática do paciente substituto no AGHU, envio de `substituicao_origem_id` em `dados` e selo de vínculo nos cards/modal de detalhes.
- **Banco de Dados e Alertas**: nenhuma alteração de schema necessária no SQLite (`outras_solicitacoes.dados_json` armazena os novos metadados com retrocompatibilidade total para registros antigos); os alertas por submenu (`/api/outras-solicitacoes/alertas/count` e `DefaultLayout.vue`) passam automaticamente a refletir os dois submenus pendentes ao concluir o fluxo.
