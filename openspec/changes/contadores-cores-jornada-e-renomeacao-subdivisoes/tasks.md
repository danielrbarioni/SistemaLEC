# Tasks

## 1. Backend — Nomenclatura das Subdivisões da Tabela 2 e Tabela 4 nas Transições do Histórico

- [x] 1.1 Atualizar `_descrever_local_navegacao` em `src/routers/navegacao.py` para nomear as subdivisões de `AGENDAR_APA` (Tabela 2) como `1. Agendamento imediato` e `2. Agendamento solicitado`, e as subdivisões de `PACIENTE_PRONTO_LEC` (Tabela 4) como `1. Reclassificação imediata` e `2. Reclassificação executada` (ajustando também as mensagens de Histórico correspondentes); verificar com `python -m py_compile src/routers/navegacao.py` e teste unitário validando todas as combinações de `_descrever_local_navegacao`.

## 2. Frontend — Contadores em 3 Cores, Total Discreto e Renomeação de Subdivisões

- [x] 2.1 Atualizar `frontend/src/views/NavegacaoLec.vue` para: (a) evoluir `contarResumoTabela(tabelaId, lista)` calculando exatamente `verde`, `amarelo`, `vermelho`, `total` e tooltips descritivos para cada uma das 6 tabelas conforme a especificação (garantindo `verde + amarelo + vermelho === total`); e (b) atualizar o layout dos 6 retângulos de tabela nos 4 estágios exibindo os badges coloridos (**verde claro**, **amarelo claro**, **vermelho** — omitindo qualquer cor com valor `0`) e o **número total geral de pacientes da tabela** em tamanho menor, sem badge colorido, no canto superior direito, acrescido de legenda discreta das 3 cores; verificar build limpo com `npm run build` em `frontend/`.
- [x] 2.2 Atualizar `frontend/src/views/NavegacaoLec.vue` e `frontend/src/views/Historico.vue` para propagar as novas nomenclaturas de subdivisões (`1. Agendamento imediato` / `2. Agendamento solicitado` na Tabela 2 → `Agendar consulta APA`; e `1. Reclassificação imediata` / `2. Reclassificação executada` na Tabela 4 → `Paciente pronto no Sistema LEC`) nos botões de subdivisão, textos auxiliares, cartões de ação/confirmações, busca global de pacientes, abas de exportação Excel multi-abas (respeitando o limite de 31 caracteres) e fallback de registros antigos em `Historico.vue`; verificar build limpo com `npm run build` em `frontend/`.

## 3. Deploy e Validação em Produção

- [x] 3.1 Publicar `src/routers/navegacao.py` e o bundle frontend compilado (`src/static/dist/*`) na VM de produção (`10.34.0.202`), reiniciar `sistemalec.service` e executar smoke tests confirmando `/api/health = healthy`, `/api/navegacao/paineis` (6 tabelas) e `/api/navegacao/alertas/count` íntegros.
