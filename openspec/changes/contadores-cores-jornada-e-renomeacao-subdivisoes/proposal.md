# Proposal

## Why

Nos retângulos das 6 tabelas do menu **Jornada Pré-operatória**, hoje são exibidos apenas o número de pacientes da Lista Principal (com o total de subtabelas em texto menor) e o badge vermelho de alertas pendentes, o que dificulta enxergar rapidamente quantos pacientes estão em situação resolvida/regular, quantos aguardam análise ou reagendamento futuro e quantos exigem ação imediata. Além disso, as subdivisões das Tabelas 2 (`Agendar consulta APA`) e 4 (`Paciente pronto no Sistema LEC`) ainda usam rótulos genéricos (`Ações Pendentes` / `Ações Solicitadas`) em vez de nomenclaturas específicas alinhadas ao padrão de `Reagendamento imediato` / `Reagendamento solicitado` das Tabelas 1.2 e 3.2.

## What Changes

- **Contadores em 3 cores nos retângulos das 6 tabelas da Jornada Pré-operatória**:
  - Substituir o contador principal atual por até 3 badges com fundos coloridos — **verde claro**, **amarelo claro** e **vermelho** — omitindo qualquer cor cuja contagem naquela tabela seja `0`, com tooltip explicativo ao passar o mouse detalhando o que compõe cada cor.
  - Manter o **número total geral de pacientes da tabela** (`Lista Principal + subtabelas`), em **tamanho menor**, no **canto superior direito** do retângulo, **sem badge colorido**.
  - Regras exatas por tabela:
    - **Tabela 1.1**: **verde claro** = todos os pacientes (não há ação a ser feita).
    - **Tabela 1.2**: **verde claro** = `3. Reagendamento solicitado` + `Sem seguimento cirúrgico`; **amarelo claro** = `Lista Principal` + `1. Reagendamento futuro`; **vermelho** = `2. Reagendamento imediato`.
    - **Tabela 2**: **verde claro** = `2. Agendamento solicitado` + `Sem seguimento cirúrgico`; **amarelo claro** = `Lista Principal`; **vermelho** = `1. Agendamento imediato`.
    - **Tabela 3.1**: **verde claro** = todos os pacientes (não há ação a ser feita).
    - **Tabela 3.2**: **verde claro** = `3. Reagendamento solicitado` + `Sem seguimento cirúrgico`; **amarelo claro** = `Lista Principal` + `1. Reagendamento futuro`; **vermelho** = `2. Reagendamento imediato`.
    - **Tabela 4**: **verde claro** = `2. Reclassificação executada` + `Procedimento já realizado` + `Sem seguimento cirúrgico`; **amarelo claro** = `Lista Principal`; **vermelho** = `1. Reclassificação imediata`.
- **Renomeação padronizada das subdivisões na Tabela 2 e na Tabela 4**:
  - **Tabela 2 → Subtabela `Agendar consulta APA`**: renomear `1. Ações Pendentes` para **`1. Agendamento imediato`** e `2. Ações Solicitadas` para **`2. Agendamento solicitado`**.
  - **Tabela 4 → Subtabela `Paciente pronto no Sistema LEC`**: manter as 2 subdivisões e renomear `1. Ações Pendentes` para **`1. Reclassificação imediata`** e `2. Ações Solicitadas/Concluídas` para **`2. Reclassificação executada`**.
  - Propagar as novas nomenclaturas de forma consistente em toda a interface da Jornada (botões de subdivisão, textos auxiliares, confirmações, busca global e abas da exportação Excel), nas transições gravadas pelo backend no Histórico (`Transição: <origem> ➔ <destino>`) e no fallback de leitura de registros antigos em `Historico.vue`.

## Capabilities

### New Capabilities
- `jornada-contadores-tres-cores-e-nomenclatura-subdivisoes`: Contadores semânticos em 3 faixas de cor (verde claro, amarelo claro, vermelho, ocultando zeros) acompanhados do total discreto sem badge no canto superior direito dos 6 retângulos da Jornada Pré-operatória, somados à renomeação consistente das subdivisões de `Agendar consulta APA` (T2) e `Paciente pronto no Sistema LEC` (T4) na UI, busca global, Excel e Histórico.

### Modified Capabilities
<!-- Nenhuma capability arquivada em openspec/specs/ tem seus requisitos alterados. -->

## Impact

- **Frontend**:
  - `frontend/src/views/NavegacaoLec.vue` (cálculo de contagens `verde`, `amarelo`, `vermelho` e `total` por tabela; layout dos 6 retângulos com badges coloridos + total discreto no canto superior direito; renomeação das subdivisões de T2 e T4 nos botões, tooltips, confirmações, busca global e exportação Excel).
  - `frontend/src/views/Historico.vue` (atualização do fallback para registros antigos de `NAV_AGENDAR_APA` e `NAV_PACIENTE_PRONTO_LEC` refletindo as novas nomenclaturas).
- **Backend**:
  - `src/routers/navegacao.py` (atualização de `_descrever_local_navegacao` e mensagens de Histórico/confirmação para usar `1. Agendamento imediato` / `2. Agendamento solicitado` em `AGENDAR_APA` e `1. Reclassificação imediata` / `2. Reclassificação executada` em `PACIENTE_PRONTO_LEC`).
- **Banco de Dados / Produção**:
  - Sem alterações de schema no SQLite nem escrita no AGHU PostgreSQL; totalmente retrocompatível com todas as classificações já persistidas.
  - Preserva integralmente os arquivos mantidos pela TI (`health.py`, `version.py`, `auth.py`, `main.py`).
