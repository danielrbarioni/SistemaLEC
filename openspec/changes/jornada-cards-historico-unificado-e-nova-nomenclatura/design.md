# Design

## Context

Veja [proposal.md](proposal.md) para a motivação e escopo completo.

No estado atual:
- Em `src/routers/navegacao.py`:
  - `sql_preop` usa `SELECT DISTINCT ON (c.pac_codigo, e.sigla)` ordenando por `dt_consulta DESC` (descartando consultas anteriores na janela).
  - `sql_exames` usa `SELECT DISTINCT ON (atd.pac_codigo, ise.ufe_ema_exa_sigla)` ordenando por `COALESCE(ise.dthr_programada, soe.criado_em) DESC` (descartando exames anteriores na janela).
  - `sql_cirurgias` já traz todas as cirurgias (`DISTINCT ON (c.seq)`), porém monta 1 item por `crg_seq` em `cirurgias_pos_apa`, gerando cards duplicados quando o mesmo procedimento ocorreu mais de uma vez pós-APA.
  - `NOMES_TABELAS_NAVEGACAO` e `_descrever_local_navegacao` usam `"Tabela 1.1 (...)"`, `"Tabela 2 (...)"`, `"Subtabela: ..."`.
- Em `frontend/src/views/NavegacaoLec.vue`:
  - Os 6 painéis estão divididos em 4 containers (`Estágio 1`..`Estágio 4`) com `aba.codigo` (`Tabela 1.1`..`Tabela 4`) + `aba.titulo`.
  - Os cards de exame, consulta pré-op e cirurgia pós-APA exibem apenas 1 linha de status/data abaixo da linha divisória e usam uma única cor no card inteiro.

## Goals / Non-Goals

**Goals:**
- Retornar no backend todas as ocorrências dentro da janela temporal agrupadas em 1 objeto unificado por exame (`sigla`), consulta pré-op (`sigla`) e cirurgia pós-APA (`procedimento_id` / nome normalizado), com `ocorrencias` em ordem cronológica crescente (mais antiga → mais recente) e campos de topo preservados com a ocorrência mais recente.
- Renderizar no frontend os 3 tipos de cards unificados respeitando exatamente a regra de cor uniforme (status idênticos) vs. cabeçalho branco/transparente + retângulos coloridos por status (divergência de status).
- Reorganizar o topo da Jornada em **2 Estágios** (3 colunas cada), remover o termo `"Tabela"` / códigos numéricos visíveis e substituir `"Subtabela"` → `"Classificação"` e `"Subdivisão"` → `"Subclassificação"` em toda a UI, Excel, backend e Histórico.

**Non-Goals:**
- Não alterar IDs internos de banco (`T1_1`..`T4` em `navegacao_classificacoes`) nem chaves JSON principais do endpoint `/api/navegacao/paineis` (`tabela_1_1_epo_agendada` etc.), preservando compatibilidade total sem migração SQLite.
- Não alterar as regras de classificação, ordenação de subclassificações, alertas vermelhos nem a semântica dos filtros de exames/consultas/cirurgias (que seguem avaliando o status mais recente de cada item).

## Decisions

### 1. Estrutura de dados retrocompatível com `ocorrencias` em ordem crescente (ASC)
- **Decisão**: Em `src/routers/navegacao.py`, cada item de `exames_solicitados`, `consultas_preop` e `cirurgias_pos_apa` mantém todos os campos existentes no topo (representando a **ocorrência mais recente**, isto é, a última da lista cronológica crescente) e adiciona o array `ocorrencias` ordenado **da mais antiga para a mais recente (ASC)**:
  - **Exame** (agrupado por `(pac_codigo, exame_sigla)`):
    - SQL remove `DISTINCT ON` e ordena por `atd.pac_codigo, ise.ufe_ema_exa_sigla, COALESCE(ise.dthr_programada, soe.criado_em) ASC, ise.soe_seq ASC, ise.seqp ASC`.
    - `ocorrencias`: `[{ data, sit_codigo, status, status_categoria, cor }]`.
  - **Consulta Pré-Op** (agrupada por `(pac_codigo, grade_sigla)`):
    - SQL remove `DISTINCT ON` e ordena por `c.pac_codigo, e.sigla, c.dt_consulta ASC, c.numero ASC`.
    - `ocorrencias`: `[{ grd_seq, data, status, status_detalhe }]`.
  - **Cirurgia Pós-APA** (agrupada por `(procedimento_id ?? procedimento_nome.upper())` após filtrar `data_iso >= dt_apa_date`):
    - Ocorrências ordenadas ASC por `(data, crg_seq)`.
    - `ocorrencias`: `[{ crg_seq, data, data_iso, situacao_codigo, status, cor }]`.
    - Os cards unificados de `cirurgias_pos_apa` ficam ordenados pela data da ocorrência mais recente (DESC), mantendo o procedimento mais recente no topo.
- **Alternativa considerada**: Retornar lista plana e agrupar no frontend. Rejeitada para evitar tráfego repetitivo de nomes/grupos no payload JSON e centralizar o contrato no backend.

### 2. Regra visual de cor uniforme vs. divergente no frontend
- **Decisão**: Criar helper genérico em `NavegacaoLec.vue`:
  ```ts
  const obterOcorrenciasCard = (item: any): any[] =>
    Array.isArray(item?.ocorrencias) && item.ocorrencias.length > 0 ? item.ocorrencias : [item];

  const temDivergenciaStatusCard = (item: any): boolean => {
    const ocs = obterOcorrenciasCard(item);
    if (ocs.length <= 1) return false;
    const distintos = new Set(ocs.map((o: any) => String(o?.status || '').trim().toUpperCase()));
    return distintos.size > 1;
  };
  ```
  - **Sem divergência (`!temDivergenciaStatusCard`)**: o card inteiro recebe `getCardExameClass(ex.cor)` / `getCardConsultaPreopClass(cp.status)` / `getCardCirurgiaClass(crg.cor)`. Abaixo de `border-t border-black/10`, cada ocorrência aparece em ordem crescente (`mais antiga → mais recente`) com status + data e separação sutil entre linhas quando `ocorrencias.length > 1`.
  - **Com divergência (`temDivergenciaStatusCard`)**: o card recebe `bg-white border-slate-300 text-slate-900` (nomenclatura em fundo branco/transparente). Abaixo de `border-t border-slate-200`, cada ocorrência é renderizada em seu próprio retângulo (`px-1.5 py-0.5 rounded border flex items-center justify-between gap-1 text-[9.5px]`) colorido com `getCardExameClass(oc.cor)` / `getCardConsultaPreopClass(oc.status)` / `getCardCirurgiaClass(oc.cor)`.
- **Badge `Sim (N)` em Cirurgia pós-APA**: exibe `Sim (N)` com `N = total de registros cirúrgicos` (ou `Sim (X proc. · Y reg.)` quando houver múltiplos registros unificados no mesmo procedimento), mantendo leitura imediata.

### 3. Reorganização em 2 Estágios (2 fileiras x 3 colunas) e limpeza terminológica
- **Decisão**:
  - Substituir o grid de 4 estágios por 2 containers full-width empilhados:
    - **Estágio 1 — `Consulta de Enfermagem Pré-operatória (EPO)`** (`bg-indigo-50/30 border-indigo-200`, total `T1_1 + T1_2 + T2 pac.`) com `grid-cols-1 md:grid-cols-3 gap-2.5` contendo `Consulta EPO agendada`, `Consulta EPO não realizada` e `Consulta EPO realizada`.
    - **Estágio 2 — `Consulta de Avaliação Pré-Anestésica (APA)`** (`bg-emerald-50/30 border-emerald-200`, total `T3_1 + T3_2 + T4 pac.`) com `grid-cols-1 md:grid-cols-3 gap-2.5` contendo `APA agendada`, `APA não realizada` e `APA realizada`.
  - Nos 6 cards, o título do painel (`Consulta EPO agendada`, etc.) aparece diretamente na pílula/cabeçalho do card (eliminando a linha duplicada e o prefixo `Tabela X.Y`), mantendo o total discreto no canto superior direito, os badges nas 3 cores e o subtítulo descritivo.
  - Em `src/routers/navegacao.py`:
    - `NOMES_TABELAS_NAVEGACAO` atualizado para os 6 títulos limpos (`"Consulta EPO agendada"`, `"Consulta EPO não realizada"`, `"Consulta EPO realizada"`, `"APA agendada"`, `"APA não realizada"`, `"APA realizada"`).
    - `_descrever_local_navegacao` atualizado para usar `"Classificação: {label_sub}"` no lugar de `"Subtabela: {label_sub}"`, e textos de Histórico atualizados para `"classificação"` em vez de `"subtabela"`.
  - Em `frontend/src/views/Historico.vue`:
    - Manter parser explícito `Transição: <origem> ➔ <destino>` funcionando para qualquer formato (antigo ou novo) e estender o fallback para aceitar tanto `"na classificação da"` quanto `"na subtabela da"`.

## Risks / Trade-offs

- **[Aumento no volume de linhas retornadas pelas queries SQL de exames e consultas sem `DISTINCT ON`]** → **Mitigação**: as queries continuam filtrando por `pac_codigo = ANY(:pac_codigos)` e `janela_meses` (com cache TTL no endpoint `/paineis`), e o agrupamento em Python é `O(N)` em memória, mantendo tempo de resposta na casa de centenas de milissegundos; validar tempo real em produção no smoke test.
- **[Cards altos em pacientes com muitos exames repetidos na janela de 12 meses]** → **Mitigação**: padding compacto (`py-0.5`, `gap-0.5`, `text-[9.5px]`) nas linhas históricas abaixo da divisória e botão `Recolher ▲ / Ver todos` já existente nos cards de exames.
- **[Registros antigos no Histórico mencionando "Tabela 1.2" e "Subtabela"]** → **Mitigação**: registros já gravados preservam a auditoria original intacta e continuam sendo lidos perfeitamente pelo bloco `🧭 Transição na Jornada Pré-operatória` em `Historico.vue`, enquanto todas as novas ações já nascem com a nova nomenclatura.

## Migration Plan

1. Atualizar `src/routers/navegacao.py` (queries + agrupamento de `ocorrencias` + unificação de `cirurgias_pos_apa` + nova nomenclatura) e validar com `py_compile` e testes unitários.
2. Atualizar `frontend/src/views/NavegacaoLec.vue` e `frontend/src/views/Historico.vue`, validando build limpo com `npm run build` (`vue-tsc && vite build`).
3. Publicar na VM de produção (`10.34.0.202`) apenas `src/routers/navegacao.py` e `src/static/dist/*`, reiniciar `sistemalec.service` e executar smoke tests conferindo tempo de resposta de `/api/navegacao/paineis?refresh=true`, presença de `ocorrencias` em ordem crescente (ASC) e `/api/health = healthy`.
