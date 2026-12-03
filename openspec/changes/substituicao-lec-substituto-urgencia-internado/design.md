# Design

## Context

O módulo **Outras Solicitações** já possui uma tabela única `outras_solicitacoes` em SQLite com coluna `dados_json` extensível e três categorias independentes (`URGENCIA`, `INTERNADO` e `SUBSTITUICAO_LEC`), além de alertas por categoria em `GET /api/outras-solicitacoes/alertas/count` consumidos pelo menu lateral em `DefaultLayout.vue` via evento customizado `outras-solicitacoes-alertas-updated`.

Ver `proposal.md` para motivação e `specs/substituicao-lec-substituto-multiorigem/spec.md` para os requisitos comportamentais.

## Goals / Non-Goals

**Goals:**
- Permitir selecionar a origem do paciente substituto em `SubstituicaoLec.vue` entre `LEC` (padrão), `URGENCIA` e `INTERNADO`, mantendo o paciente predecessor sempre vinculado à LEC.
- Aplicar validação simétrica no frontend e no backend (`src/routers/outras_solicitacoes.py`) para os termos obrigatórios (`aviso_cirurgico_confirmado` quando `LEC`; `ciencia_solicitacao_complementar` quando `URGENCIA` ou `INTERNADO`).
- Redirecionar automaticamente após criação bem-sucedida de Substituição LEC com substituto `URGENCIA`/`INTERNADO` para `/outras-solicitacoes/urgencia` ou `/outras-solicitacoes/internado`, pré-carregando o prontuário do substituto no AGHU e carregando o vínculo `origem_substituicao`.
- Vincular bidirecionalmente a Substituição LEC e a solicitação complementar em `dados_json` sem alterar o schema relacional do SQLite.
- Garantir atualização imediata dos alertas pendentes nos dois submenus utilizados.

**Non-Goals:**
- Não alterar a estrutura de colunas da tabela `outras_solicitacoes` no SQLite (toda a extensão ocorre em `dados_json`).
- Não automatizar aprovação/rejeição em cascata entre os dois registros: cada solicitação permanece avaliada independentemente pela Gestão LEC no seu respectivo submenu (ambas com alerta próprio).
- Não modificar permissões de acesso do menu (mantém `ADMIN` e `GESTAO_LEC`).

## Decisions

### 1. Estrutura extensível em `outras_solicitacoes.dados_json`
- **Decisão**: Armazenar os novos campos dentro de `dados_json` em vez de criar novas colunas no SQLite:
  - Na solicitação `SUBSTITUICAO_LEC`:
    - `tipo_substituto`: `"LEC"` | `"URGENCIA"` | `"INTERNADO"` (ausente em registros legados ⇒ tratado como `"LEC"`).
    - `aviso_cirurgico_confirmado`: `bool` (`true` quando `LEC`, `false` quando `URGENCIA`/`INTERNADO`).
    - `ciencia_solicitacao_complementar`: `bool` (`true` quando `URGENCIA`/`INTERNADO`, `false` quando `LEC`).
    - `solicitacao_complementar_id`: `str | null` (preenchido automaticamente pelo backend assim que a solicitação de `URGENCIA` ou `INTERNADO` referenciando esta substituição for criada).
    - `solicitacao_complementar_categoria`: `"URGENCIA" | "INTERNADO" | null`.
  - Na solicitação `URGENCIA` ou `INTERNADO` criada a partir da substituição:
    - `substituicao_origem_id`: `str | null` (ID da Substituição LEC de origem).
    - `substituicao_predecessor_prontuario`: `str | null` (resumo para exibição rápida no card/detalhes).
    - `substituicao_predecessor_nome`: `str | null`.
- **Alternativa considerada**: Adicionar colunas FK dedicadas na tabela `outras_solicitacoes`. Descartada por exigir migração SQLite desnecessária para um relacionamento opcional entre categorias na mesma tabela, enquanto `dados_json` já é o padrão adotado para todos os dados específicos (ex.: `schema_versao == 2` em Urgência/Internado).

### 2. Validação e vínculo bidirecional no Backend (`src/routers/outras_solicitacoes.py`)
- **Decisão**:
  - Criar helper `_validar_e_normalizar_substituicao_lec(dados_dict)`:
    - Normaliza `tipo_substituto` para `LEC` | `URGENCIA` | `INTERNADO` (default `LEC` se ausente; `HTTP 400` se valor inválido).
    - Exige `observacoes` não vazia.
    - Se `tipo_substituto == "LEC"`: exige `aviso_cirurgico_confirmado is True` (caso contrário `HTTP 400`); força `ciencia_solicitacao_complementar = False`.
    - Se `tipo_substituto in ("URGENCIA", "INTERNADO")`: exige `ciencia_solicitacao_complementar is True` (caso contrário `HTTP 400`); força `aviso_cirurgico_confirmado = False`.
    - Preserva eventual `solicitacao_complementar_id` / `solicitacao_complementar_categoria` já existentes durante edições (`PUT`) quando `tipo_substituto` não muda; se mudar de categoria, limpa o vínculo anterior.
  - Em `POST /api/outras-solicitacoes` para `URGENCIA` ou `INTERNADO`:
    - Se `dados_dict.get("substituicao_origem_id")` estiver informado, busca a `OutraSolicitacao` correspondente (`categoria == "SUBSTITUICAO_LEC"`). Se encontrada, atualiza seu `dados_json` gravando `solicitacao_complementar_id = novo_id` e `solicitacao_complementar_categoria = cat` na mesma transação, e inclui os dados de resumo do predecessor (`substituicao_predecessor_prontuario`, `substituicao_predecessor_nome`) em `dados_dict` e na descrição do **Histórico**.
  - Enriquecer o texto gravado no **Histórico** em `SUBSTITUICAO_LEC` indicando explicitamente a origem do substituto (`Substituto da LEC`, `Substituto em Solicitação de Urgência` ou `Substituto em Solicitação de Internado`).
  - Adicionar `GET /api/outras-solicitacoes/existentes-por-prontuario?categoria=<URGENCIA|INTERNADO>&prontuario=<pront>` retornando inclusões ativas (`PENDENTE` ou `APROVADA`, excluindo as com exclusão aprovada) daquele prontuário. Quando `POST` ou `PUT` de `SUBSTITUICAO_LEC` informar `solicitacao_complementar_id`, validar via `_validar_solicitacao_complementar_preexistente` (existência, categoria compatível, status ativo, não excluída e mesmo prontuário do substituto), dispensar `ciencia_solicitacao_complementar` e atualizar bidirecionalmente a solicitação pré-existente na mesma transação.
- **Alternativa considerada**: Fazer o vínculo via uma segunda chamada HTTP do frontend após o `POST`. Descartada por risco de falha parcial entre duas requisições; vincular dentro da mesma transação `db.commit()` no backend garante atomicidade.

### 3. Fluxo de redirecionamento e pré-carregamento no Frontend
- **Decisão**:
  - Em `SubstituicaoLec.vue`, ao concluir `POST /api/outras-solicitacoes` (criação nova — não edição):
    - Dispara `window.dispatchEvent(new CustomEvent('outras-solicitacoes-alertas-updated'))` para atualizar de imediato o contador do submenu **Substituição LEC** na sidebar.
    - Se `tipo_substituto` for `URGENCIA` ou `INTERNADO`, executa `router.push({ path: destino, query: { origem_substituicao: created.id, prontuario: dadosPayload.substituto_prontuario } })`.
    - Em `PUT` (edição de pendente existente), mantém o usuário na tela de **Substituição LEC** para evitar redirecionamento inesperado durante correções; caso ainda não exista `solicitacao_complementar_id`, o card exibe um botão direto `"➔ Preencher Solicitação de Urgência/Internado"` que aciona a mesma rota com query params.
  - Em `OutrasSolicitacoesInclusao.vue`:
    - Monitora `route.query.origem_substituicao` e `route.query.prontuario` (no `onMounted` e via `watch` na rota/categoria).
    - Quando presentes (e não estiver em modo de edição), ativa o estado `vinculoSubstituicao = { id, prontuario }`, exibe banner no topo do formulário explicando a continuidade da Substituição `#<id>`, preenche `paciente.prontuario` e dispara `buscarPacienteAghu(false)` automaticamente (carregando nome, nascimento, mãe e leito/internação ativa do AGHU).
    - Ao enviar o formulário (`POST`), inclui `substituicao_origem_id: vinculoSubstituicao.id` em `dados`, limpa a query da URL com `router.replace({ path: route.path })` e dispara `outras-solicitacoes-alertas-updated`, fazendo os alertas aparecerem simultaneamente nos dois submenus!
    - Se o usuário clicar em **Limpar formulário** (ou no botão de desvincular no banner), limpa também `vinculoSubstituicao` e remove os query params da URL.
- **Alternativa considerada**: Usar `sessionStorage` ou Pinia store para passar o contexto entre as telas. Query params na URL foram escolhidos por serem inspecionáveis, resilientes a `F5`/recarregamento da página e funcionarem identicamente tanto no redirecionamento pós-envio quanto no botão de retomada no card da Substituição LEC.

### 4. Visualização nos cards de acompanhamento
- Em `SubstituicaoLec.vue`:
  - O cabeçalho do card do substituto mostra dinamicamente a origem (`Paciente da LEC — Aviso Cirúrgico no Sistema LEC`, `Paciente em Solicitação de Urgência` ou `Paciente em Solicitação de Internado`) com badge colorido distinto (esmeralda / rosa / azul-celeste).
  - Para `URGENCIA` e `INTERNADO`:
    - Se `dados.solicitacao_complementar_id` existir: mostra badge `🔗 Solicitação de Urgência/Internado #<id> vinculada`.
    - Se ainda não existir e a substituição não tiver sido rejeitada: mostra badge `⏳ Aguardando Solicitação de Urgência/Internado` + botão de atalho `➔ Preencher Solicitação de Urgência/Internado`.
- Em `OutrasSolicitacoesInclusao.vue`:
  - Nos cards de acompanhamento e no modal **Ver Detalhes**, quando `item.dados?.substituicao_origem_id` existir, exibe selo `🔗 Ref. Substituição LEC #<id>` (e, nos detalhes, o prontuário/nome do paciente substituído).

## Risks / Trade-offs

- **[Risco] Usuário abandonar a segunda tela antes de enviar a solicitação de Urgência/Internado** → Mitigação: a Substituição LEC já fica salva com alerta próprio, e seu card exibe um indicador explícito de pendência da solicitação complementar junto com botão de retomada de 1 clique que reabre o submenu com o prontuário e o vínculo preservados.
- **[Risco] Usuário trocar o prontuário na tela de Urgência/Internado após redirecionamento** → Mitigação: o banner mostra o prontuário originalmente vinculado e permite clicar em "Desvincular da Substituição" caso decida fazer uma solicitação avulsa; se mantiver o vínculo, o registro vinculado reflete exatamente o paciente enviado.
- **[Risco] Registros legados de Substituição LEC sem `tipo_substituto`** → Mitigação: fallback explícito para `"LEC"` no backend (`_validar_e_normalizar_substituicao_lec` e serialização) e no frontend (`iniciarEdicao` e template dos cards).

## Migration Plan

- Nenhuma migração de banco de dados necessária (somente chaves adicionais em `outras_solicitacoes.dados_json`).
- Deploy padrão: atualizar `src/routers/outras_solicitacoes.py`, compilar frontend (`npm run build`), publicar arquivos estáticos na VM (`10.34.0.202`) e reiniciar `sistemalec.service`.
- Rollback trivial: reverter os 3 arquivos alterados sem impacto em registros existentes.
