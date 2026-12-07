# Design

## Context

Veja [proposal.md](proposal.md) para a motivação e a tabela completa de regras.

No estado atual:
- Em `frontend/src/views/NavegacaoLec.vue`, a função `contarResumoTabela(lista)` computa apenas `{ total, totalPrincipal, totalSubtabelas, alertasPendentes }` sem distinguir a tabela de origem nem os substatus das subtabelas.
- Nos 4 blocos de estágios da tela (`abasEstagio1`, `abasEstagio2`, `abasEstagio3`, `abasEstagio4`), cada botão de tabela renderiza no topo direito o badge vermelho (`alertasPendentes`) e o número grande (`totalPrincipal`), com `· (X em subtabelas)` no rodapé.
- As subtabelas de 2 estágios (`AGENDAR_APA` na T2 e `PACIENTE_PRONTO_LEC` na T4) compartilham o mesmo bloco JSX com rótulos estáticos `"1. Ações Pendentes (Check ainda não dado)"` e `"2. Ações Solicitadas (Check dado)"`, refletidos também em `_descrever_local_navegacao` (`src/routers/navegacao.py`), na busca global, nos títulos das abas Excel e no fallback de `Historico.vue`.

## Goals / Non-Goals

**Goals:**
- Calcular com exatidão `verde`, `amarelo`, `vermelho` e `total` por tabela em `NavegacaoLec.vue`, garantindo que `verde + amarelo + vermelho === total` em todas as 6 tabelas e omitindo badges com contagem `0`.
- Exibir nos retângulos das 6 tabelas os badges em **verde claro**, **amarelo claro** e **vermelho** com contraste acessível tanto no card ativo quanto no inativo, além do **total geral** em tamanho menor e sem badge colorido no canto superior direito, e tooltips explicativos por cor.
- Parametrizar os nomes das 2 subdivisões por subtabela (`AGENDAR_APA` ➔ `1. Agendamento imediato` / `2. Agendamento solicitado`; `PACIENTE_PRONTO_LEC` ➔ `1. Reclassificação imediata` / `2. Reclassificação executada`) na UI, busca global, Excel, backend (`_descrever_local_navegacao`) e `Historico.vue`.

**Non-Goals:**
- Não alterar a lógica de alertas vermelhos em `/api/navegacao/alertas/count` nem as regras de transição/ordenação das 3 subdivisões de `REAGENDAR_EPO` / `REAGENDAR_APA` (já entregues).
- Não criar novas colunas ou migrações no banco SQLite nem alterar consultas ao AGHU PostgreSQL.

## Decisions

### 1. Função `contarResumoTabela(tabelaId, lista)` sensível à tabela de origem
- **Decisão**: Estender `contarResumoTabela` em `NavegacaoLec.vue` para receber `tabelaId: AbaTabelaId` e retornar `{ total, totalPrincipal, totalSubtabelas, alertasPendentes, verde, amarelo, vermelho, tooltipVerde, tooltipAmarelo, tooltipVermelho }`:
  - `T1_1` e `T3_1`: `verde = lista.length`, `amarelo = 0`, `vermelho = 0`.
  - `T1_2` e `T3_2`:
    - `sub === 'PRINCIPAL'` ➔ `amarelo++`
    - `sub === 'SEM_SEGUIMENTO'` ➔ `verde++`
    - `sub === 'REAGENDAR_EPO'` ou `'REAGENDAR_APA'`: usa `obterSubstatusReagendamentoRow(r)`:
      - `'FUTURO'` ➔ `amarelo++`
      - `'IMEDIATO'` ➔ `vermelho++`
      - `'SOLICITADO'` ➔ `verde++`
  - `T2`:
    - `sub === 'PRINCIPAL'` ➔ `amarelo++`
    - `sub === 'SEM_SEGUIMENTO'` ➔ `verde++`
    - `sub === 'AGENDAR_APA'`: `acao_realizada ? verde++ : vermelho++`
  - `T4`:
    - `sub === 'PRINCIPAL'` ➔ `amarelo++`
    - `sub === 'PROCEDIMENTO_JA_REALIZADO'` ou `'SEM_SEGUIMENTO'` ➔ `verde++`
    - `sub === 'PACIENTE_PRONTO_LEC'`: `acao_realizada ? verde++ : vermelho++`
- **Alternativa considerada**: Mover o cálculo para o backend (`/api/navegacao/paineis`). Rejeitada porque todos os registros das 6 tabelas já estão carregados no frontend com `subtabela` e `classificacao_info`, evitando redundância de payload e mantendo atualização instantânea na UI.

### 2. Layout visual do retângulo de cada tabela (badges em 3 cores + total discreto no canto superior direito)
- **Decisão**:
  - **Linha superior do retângulo**: à esquerda, a pílula do código (`Tabela 1.1`, `Tabela 1.2`, etc.); no **canto superior direito**, o número **total geral da tabela** (`aba.total`) em tamanho menor (`text-xs font-mono font-bold`, sem badge colorido, ex.: `title="Total geral de pacientes nesta tabela"`).
  - **Faixa de badges coloridos**: exibida de forma proeminente (à esquerda dos títulos ou logo abaixo da linha superior), contendo apenas os badges com valor `> 0`, na ordem fixa **verde claro** → **amarelo claro** → **vermelho**:
    - Verde claro: `bg-emerald-100 text-emerald-900 border border-emerald-300`
    - Amarelo claro: `bg-yellow-100 text-yellow-900 border border-yellow-300`
    - Vermelho: `bg-red-600 text-white border border-red-700` (com `ring-1 ring-white/50` quando o card estiver selecionado para destacar inclusive sobre o fundo `bg-rose-700` da T1.2)
  - Remover o antigo texto redundante `· (X em subtabelas)` do rodapé se poluir, ou manter o subtítulo limpo — deixando os 3 badges + o total discreto no canto superior direito + tooltips claros em cada badge.
  - Adicionar uma micro-legenda discreta logo acima dos 4 estágios explicando as 3 cores (`Verde claro: resolvido / agendado`, `Amarelo claro: aguardando análise / futuro`, `Vermelho: ação imediata pendente`).

### 3. Nomenclatura dinâmica das subdivisões de 2 estágios (`T2` e `T4`)
- **Decisão**:
  - Criar helper centralizado no frontend `rotulosSubdivisaoDupla` (computed/função) e atualizar `_descrever_local_navegacao` em `src/routers/navegacao.py`:
    - `AGENDAR_APA`: pendente = **`1. Agendamento imediato`**, concluída = **`2. Agendamento solicitado`**.
    - `PACIENTE_PRONTO_LEC`: pendente = **`1. Reclassificação imediata`**, concluída = **`2. Reclassificação executada`**.
  - Atualizar também:
    - Textos de explicação acima dos botões de subdivisão em `NavegacaoLec.vue`.
    - Diálogos de confirmação ao dar check ou desfazer (`abrirConfirmacaoTicarAcao`), tooltips dos botões na coluna de ações e mensagens de toast.
    - `resultadosBuscaGlobal` (label do substatus nos chips clicáveis).
    - Nomes e títulos das abas de exportação Excel de T2 (`Agendar APA - 1. Imediato`, `Agendar APA - 2. Solicitado`) e T4 (`Pronto LEC - 1. Imediata`, `Pronto LEC - 2. Executada`).
    - Fallback de `extrairTransicaoJornada` em `Historico.vue` para registros antigos sem `Transição:`.

## Risks / Trade-offs

- **[Contraste dos badges coloridos dentro de cards selecionados de cor escura (ex.: T1.2 `bg-rose-700`, T3.2 `bg-orange-700`, T4 `bg-emerald-700`)]** → **Mitigação**: fundos claros sólidos (`bg-emerald-100`, `bg-yellow-100`) com texto escuro (`text-emerald-900`, `text-yellow-900`) e borda bem definida mantêm alto contraste tanto sobre fundo branco quanto sobre fundos escuros; no badge vermelho (`bg-red-600 text-white`), usar `ring-1 ring-white/60` no estado ativo para separar visualmente do fundo `bg-rose-700` da Tabela 1.2.
- **[Nomes de aba do Excel com limite de 31 caracteres]** → **Mitigação**: manter nomes curtos e claros (`Agendar APA - 1. Imediato` = 25 chars, `Agendar APA - 2. Solicitado` = 27 chars, `Pronto LEC - 1. Imediata` = 24 chars, `Pronto LEC - 2. Executada` = 25 chars — todos <= 31 chars).

## Migration Plan

1. Atualizar `src/routers/navegacao.py`, `frontend/src/views/NavegacaoLec.vue` e `frontend/src/views/Historico.vue`.
2. Verificar backend com `py_compile` e teste unitário das novas descrições de `_descrever_local_navegacao` (T2 e T4), e compilar o frontend com `npm run build` (`vue-tsc && vite build`).
3. Publicar na VM (`10.34.0.202`) apenas `src/routers/navegacao.py` + `src/static/dist/*`, reiniciar `sistemalec.service` e executar smoke tests (`/api/health`, `/api/navegacao/paineis`, `/api/navegacao/alertas/count`).
