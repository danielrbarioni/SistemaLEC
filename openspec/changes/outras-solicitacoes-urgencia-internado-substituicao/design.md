# Design

## Context

Veja `proposal.md` para a motivação e escopo funcional. O sistema já possui o padrão de solicitações em `Solicitações LEC` (`InteracoesLec.vue` + tabela `solicitacoes` no SQLite) e leitura direta somente leitura do AGHU PostgreSQL (`agh.aip_pacientes` para dados demográficos e `agh.mbc_cirurgias` + `agh.mbc_proc_esp_por_cirurgias` + `agh.mbc_procedimento_cirurgicos` para cirurgias).

Como os 3 novos fluxos (`Urgência`, `Internado` e `Substituição LEC`) possuem estrutura própria — com `Urgência` e `Internado` ainda sujeitos a refinamento dos campos do formulário e `Substituição LEC` envolvendo dois pacientes (predecessor + substituto) e seleção de cirurgia agendada no AGHU — isolar a persistência em uma tabela própria (`outras_solicitacoes`) com coluna `dados_json` garante flexibilidade total sem risco de regressão em `Solicitações LEC`.

## Goals / Non-Goals

**Goals:**
- Criar o modelo SQLite `OutraSolicitacao` (`outras_solicitacoes`) e o router FastAPI `/api/outras-solicitacoes` com:
  - Listagem filtrada por categoria (`URGENCIA`, `INTERNADO`, `SUBSTITUICAO_LEC`);
  - Criação de nova solicitação (`acao = 'INCLUSAO'` ou `'SUBSTITUICAO'`);
  - Edição de solicitação enquanto `status == 'PENDENTE'`;
  - Aprovação e Rejeição (`status = 'APROVADA'` / `'REJEITADA'`, com justificativa, usuário e data/hora de resposta);
  - Solicitação de Exclusão (`acao = 'EXCLUSAO'`, vinculada via `solicitacao_origem_id`) permitida exclusivamente para solicitações com `status == 'APROVADA'` (impedindo duplicidade se já houver exclusão pendente/aprovada);
  - Contagem leve de pendências (`GET /api/outras-solicitacoes/alertas/count`) retornando `{ total, URGENCIA, INTERNADO, SUBSTITUICAO_LEC }`;
  - Consulta somente leitura ao AGHU (`GET /api/outras-solicitacoes/aghu/paciente/{prontuario}?incluir_cirurgias=true|false`) retornando `prontuario`, `pac_codigo`, `nome` (com nome social), `dt_nascimento`, `nome_mae` e, quando solicitado, a lista de cirurgias agendadas/ativas no AGHU com `c.data::date >= CURRENT_DATE` e `c.situacao <> 'CANC'` (`crg_seq`, `procedimento_id`, `procedimento_nome`, `data`, `horario`, `status`).
- Reutilizar um único componente Vue parametrizado (`OutrasSolicitacoesInclusao.vue`) para `Urgência` e `Internado`, garantindo paridade estrutural e facilidade de manutenção quando os campos definitivos forem ajustados.
- Criar `SubstituicaoLec.vue` com dois cards claros (Paciente a ser Substituído + Seleção de Cirurgia no AGHU `>= hoje` e Paciente Substituto + destaque do Aviso Cirúrgico no Sistema LEC) e a seção de Acompanhamento (`Solicitações Pendentes` / `Solicitações Concluídas`).
- Registrar todos os eventos no `Histórico` via `registrar_evento_historico` (`origem_menu="Outras Solicitações"`), garantindo exclusão de `"Outras Solicitações"` no contador `/api/solicitacoes/pendentes-resumo`.

**Non-Goals:**
- Não escrever ou modificar nenhum dado no AGHU PostgreSQL nem na tabela de pacientes eletivos (`pacientes`) do Sistema LEC.
- Não liberar acesso a outros perfis além de `ADMIN` nesta entrega inicial (mantendo o ícone de reloginho).

## Decisions

### 1. Tabela Dedicada `outras_solicitacoes` com `dados_json` Extensível
- **Decisão**: Criar `src/models/outra_solicitacao.py` (`__tablename__ = "outras_solicitacoes"`) com colunas relacionais para filtros/consultas rápidas (`id`, `categoria`, `acao`, `status`, `prontuario`, `nome_paciente`, `especialidade`, `procedimento`, `solicitacao_origem_id`, `usuario_solicitante`, `perfil_solicitante`, `data_criacao`, `usuario_resposta`, `perfil_resposta`, `data_resposta`, `justificativa_resposta`, `dados_json`).
- **Racional**: Permite que o usuário ajuste os campos de `Urgência` e `Internado` futuramente (ex.: leito, enfermaria, CID, prioridade clínica, OPME, reserva de sangue, etc.) sem precisar de migrações destrutivas no SQLite, além de armazenar nativamente os dois pacientes e o procedimento selecionado da `Substituição LEC`.
- **Alternativa descartada**: Reutilizar a tabela `solicitacoes` de `Solicitações LEC` — rejeitada porque `Solicitações LEC` tem lógica fortemente acoplada à fila eletiva (`pacientes`, `status_local`, especialidade de perfil e contadores próprios).

### 2. Consulta AGHU para `Substituição LEC` (`>= hoje`)
- **Decisão**: No endpoint `GET /api/outras-solicitacoes/aghu/paciente/{prontuario}`, buscar primeiro em `agh.aip_pacientes` (`prontuario`, `codigo`, `nome`, `nome_social`, `dt_nascimento`, `nome_mae`) e, se `incluir_cirurgias=true`, buscar em `agh.mbc_cirurgias` com `DISTINCT ON (c.seq)` priorizando `DESC` → `NOTA` → `AGND` e `ind_principal = 'S'`, filtrando:
  - `c.pac_codigo = :pac_codigo`
  - `c.data::date >= CURRENT_DATE`
  - `c.situacao <> 'CANC'`
  - Ordenação: `c.data ASC, COALESCE(c.dthr_inicio_cirg, c.dthr_prev_inicio) ASC`.
- **Regra quando não houver cirurgia agendada**: Retorna `cirurgias_agendadas: []`. A interface exibe banner informativo âmbar (*"Não há procedimento agendado no AGHU (para hoje ou data posterior) para este prontuário. Você pode prosseguir com a solicitação mesmo assim."*), mantendo o botão de envio totalmente habilitado (com campo opcional para descrever o procedimento/data manualmente se o usuário desejar).

### 3. Fluxo de Exclusão Pós-Aprovação (com Alerta)
- **Decisão**: Em `Solicitações Concluídas`, toda solicitação de `INCLUSAO` (ou `SUBSTITUICAO`) cujo `status == 'APROVADA'` e que ainda não possua uma solicitação de `EXCLUSAO` pendente ou aprovada vinculada exibe o botão **`🗑️ Solicitar Exclusão`**. Ao confirmar (com justificativa), o backend cria um novo registro em `outras_solicitacoes` com `acao = 'EXCLUSAO'`, `status = 'PENDENTE'` e `solicitacao_origem_id = <id_original>`, fazendo o item aparecer em `Solicitações Pendentes` com badge vermelho de alerta e botões `Aprovar Exclusão` / `Rejeitar Exclusão`.

### 4. Controle de Acesso Inicial e Facilidade de Liberação Futura
- **Decisão**: Centralizar a checagem de permissão em uma função auxiliar `_verificar_permissao_outras_solicitacoes(user_info)` (inicialmente exigindo `ADMIN`) e no guard de rota `/outras-solicitacoes/*` no frontend. Assim, quando a equipe responsável for definida, bastará liberar o perfil correspondente em um único ponto e remover o `ClockIcon`.

## Risks / Trade-offs

- **[Risk] Campos iniciais de `Urgência` e `Internado` serem alterados após validação com a equipe** → **Mitigação**: Uso de `dados_json` no banco e componente compartilhado `OutrasSolicitacoesInclusao.vue`, permitindo adicionar, remover ou reordenar campos de forma trivial sem migração de esquema.
- **[Risk] Contaminação dos badges de `Solicitações LEC` ao gravar eventos no `Histórico` (`solicitacoes`)** → **Mitigação**: Atualizar `src/routers/solicitacao.py` (`/pendentes-resumo`) para excluir `origem_menu IN ("Navegação", "Jornada Pré-operatória", "Outras Solicitações")`.

## Open Questions

- **Campos definitivos de `Urgência` e `Internado`**: O usuário confirmou que ainda definirá os campos exatos; esta versão já nasce com um conjunto base completo (Prontuário com busca AGHU, Especialidade, Procedimento AGHU, Médico/Dentista Responsável, Lateralidade e Observações/Justificativa) armazenado de forma extensível.
- **Perfil/equipe responsável pela inclusão no AGHU e aprovação**: Inicialmente restrito a `ADMIN` (com ícone de reloginho); será liberado ao perfil definido posteriormente.
