# Proposal

## Why

Na reunião de alinhamento com a equipe da LEC sobre o módulo **Jornada Pré-operatória**, foram identificados dois ganhos práticos importantes de leitura clínica e usabilidade: (1) nas visões de **Consulta EPO realizada** e **APA realizada**, exames e consultas pré-operatórias repetidos dentro da janela do AGHU exibiam apenas a ocorrência mais recente (ocultando tentativas/resultados anteriores), enquanto cirurgias pós-APA para o mesmo procedimento apareciam em cards duplicados; e (2) a divisão em 4 estágios com códigos numéricos (`Tabela 1.1`, `1.2`, `2`, `3.1`, `3.2`, `4`) e os termos técnicos `Subtabela` e `Subdivisão` tornam a interface mais poluída do que agrupar claramente em **2 Estágios (EPO e APA)** usando os próprios títulos dos painéis e os termos **Classificação** e **Subclassificação**.

## What Changes

- **Histórico completo dentro de cards unificados (Exames Pré-Op, Consultas Pré-Op e Cirurgias Pós-APA)**:
  - **Exames Pré-Op** (em `Consulta EPO realizada` e `APA realizada`): passar a retornar todas as ocorrências não canceladas de cada exame (por sigla) dentro da janela do AGHU, unificadas em **um único card por exame**, listando abaixo da linha divisória todos os status/datas ordenados **do mais antigo para o mais recente**.
  - **Consultas Pré-Op** (em `Consulta EPO realizada` e `APA realizada`): passar a retornar todas as consultas da mesma grade dentro da janela do AGHU, unificadas em **um único card por grade**, listando abaixo da linha divisória todos os status/datas ordenados **do mais antigo para o mais recente**.
  - **Cirurgias Pós-APA** (em `APA realizada`): unificar múltiplos registros cirúrgicos do **mesmo procedimento** em **um único card por procedimento**, listando abaixo da linha divisória todas as ocorrências (status/data) ordenadas **do mais antigo para o mais recente**.
  - **Regra visual de cor dos cards unificados**:
    - Se todas as ocorrências dentro do card possuírem o **mesmo status**, todo o card recebe a cor correspondente àquele status.
    - Se houver **pelo menos uma divergência de status** entre as ocorrências do card, a parte superior (nomenclatura do exame/consulta/procedimento) fica com fundo **transparente/branco** e cada linha de status/data abaixo da divisória é exibida em um **retângulo colorido na cor correspondente ao respectivo status**.
  - **Exportação Excel**: expandir as ocorrências históricas (da mais antiga para a mais recente) nos relatórios de `Consulta EPO realizada` e `APA realizada`.
- **Reorganização para 2 Estágios e nova nomenclatura sem "Tabela", com "Classificação" e "Subclassificação"**:
  - **Estágio 1 — Consulta de Enfermagem Pré-operatória (EPO)**: engloba os 3 painéis lado a lado:
    1. **`Consulta EPO agendada`** (antes `Tabela 1.1`)
    2. **`Consulta EPO não realizada`** (antes `Tabela 1.2`)
    3. **`Consulta EPO realizada`** (antes `Tabela 2`)
  - **Estágio 2 — Consulta de Avaliação Pré-Anestésica (APA)**: engloba os 3 painéis lado a lado:
    1. **`APA agendada`** (antes `Tabela 3.1`)
    2. **`APA não realizada`** (antes `Tabela 3.2`)
    3. **`APA realizada`** (antes `Tabela 4`)
  - Remover o termo `"Tabela"` / códigos numéricos (`Tabela 1.1`, `1.2`, `2`, `3.1`, `3.2`, `4`) dos títulos exibidos ao usuário em toda a Jornada (cards dos estágios, filtros, modais, busca global, Excel e novas transições gravadas no Histórico), substituindo pelos próprios títulos dos 6 painéis.
  - Substituir em todos os textos visíveis (UI, modais, busca global, Excel e transições no Histórico) o termo **`Subtabela`** por **`Classificação`** (e plurais) e o termo **`Subdivisão`** por **`Subclassificação`** (e plurais).

## Capabilities

### New Capabilities
- `jornada-cards-historico-unificado`: Unificação em um único card por exame (sigla), consulta pré-op (grade) e cirurgia pós-APA (procedimento), exibindo todas as ocorrências da janela temporal do AGHU em ordem cronológica crescente (mais antiga → mais recente) com coloração uniforme quando todos os status coincidem ou cabeçalho branco/transparente com retângulos coloridos por status quando há divergência.
- `jornada-dois-estagios-e-nomenclatura-classificacao`: Reorganização da Jornada Pré-operatória em 2 estágios (Estágio 1 EPO e Estágio 2 APA, 3 painéis cada) usando os próprios títulos sem o termo "Tabela" e substituindo os termos `Subtabela` por `Classificação` e `Subdivisão` por `Subclassificação` em toda a interface, exportações e transições registradas no Histórico.

### Modified Capabilities
<!-- Nenhuma capability arquivada em openspec/specs/ tem seus requisitos alterados. -->

## Impact

- **Backend**:
  - `src/routers/navegacao.py`:
    - Remover `DISTINCT ON` nas consultas SQL de exames pré-op e consultas pré-op para buscar todas as ocorrências na janela temporal, agrupando em Python por `(pac_codigo, exame_sigla)` e `(pac_codigo, grade_sigla)` com `ocorrencias` em ordem crescente (mantendo os campos de topo com a ocorrência mais recente para compatibilidade de filtros).
    - Unificar `cirurgias_pos_apa` por procedimento (`procedimento_id` ou nome normalizado) com `ocorrencias` em ordem crescente.
    - Atualizar `NOMES_TABELAS_NAVEGACAO` e `_descrever_local_navegacao` / textos de Histórico para usar os títulos limpos sem `"Tabela X"` e `"Classificação:"` no lugar de `"Subtabela:"`.
- **Frontend**:
  - `frontend/src/views/NavegacaoLec.vue`: renderização dos 3 tipos de cards unificados com regra de cor uniforme vs. divergente, reorganização visual para 2 estágios (2 fileiras x 3 colunas), remoção de `"Tabela X"`, substituição completa de `Subtabela` → `Classificação` e `Subdivisão` → `Subclassificação`, e atualização da busca global e da exportação Excel.
  - `frontend/src/views/Historico.vue`: compatibilidade do parser de fallback com a nova e a antiga nomenclatura (`Classificação` / `Subtabela` e títulos com ou sem `Tabela`).
- **Banco de Dados / Produção**:
  - Sem alterações de schema no SQLite (IDs internos `T1_1`..`T4` preservados, garantindo 100% de compatibilidade com classificações já salvas) e leitura estritamente read-only no AGHU PostgreSQL.
  - Preserva integralmente os arquivos mantidos pela TI (`health.py`, `version.py`, `auth.py`, `main.py`).
