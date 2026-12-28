# Tasks

## 1. Backend — Critério de isenção, resgate no AGHU e limpeza de superados

- [x] 1.1 Implementar o helper `_classificacao_isenta_janela` em `src/routers/navegacao.py` (cobrindo ações pendentes vermelhas e `1. Reagendamento futuro` amarelo, excluindo Listas Principais, classificações verdes e `PACIENTE_PRONTO_LEC`) e validar via teste unitário local cobrindo todos os tipos de classificação e substatus.
- [x] 1.2 Estender `GET /api/navegacao/paineis` em `src/routers/navegacao.py` para resgatar no AGHU (sem corte de data) os `pac_codigo` com classificação isenta de janela ausentes na `janela_meses`, aplicar o mesmo fluxo de progressão de estágio (EPO/APA e promoção `REALIZADA_SEM_REGISTRO_AGHU`), marcar `fora_janela_aghu: true` nos itens mantidos, descartar resgatados que caíram em Lista Principal/verde e acionar a limpeza automática de classificações superadas por eventos mais recentes; validar com teste unitário/automatizado cobrindo: (a) pendente vermelho fora da janela mantido, (b) reagendamento futuro amarelo fora da janela mantido, (c) verde e Lista Principal fora da janela excluídos, (d) paciente fora da janela superado por nova consulta limpo e ocultado.
- [x] 1.3 Estender o enriquecimento de Exames Pré-Op, Consultas Pré-Op e Cirurgias pós-APA em `GET /api/navegacao/paineis` (`T2` e `T4`) com mini-queries dedicadas para pacientes com `fora_janela_aghu == True` a partir do horizonte de suas consultas de referência; validar via `py_compile` e teste unitário de montagem de payload.

## 2. Frontend — Sinalização visual e consistência de alertas na UI

- [x] 2.1 Atualizar `frontend/src/views/NavegacaoLec.vue` para exibir a etiqueta discreta `Fora da janela` na coluna de data da consulta quando `row.fora_janela_aghu` for `true` (com tooltip explicando a permanência por ação pendente ou reagendamento futuro) e adicionar nota/tooltip no seletor `Janela AGHU` esclarecendo a regra; verificar com `npm run build` (`vue-tsc && vite build`) sem erros.
- [x] 2.2 Garantir em `frontend/src/views/NavegacaoLec.vue` que o recarregamento dos painéis mantenha o badge lateral de alertas sincronizado caso a limpeza automática de pendências superadas ocorra no carregamento; verificar com `npm run build` sem erros.

## 3. Validação integrada e publicação em produção

- [x] 3.1 Publicar `src/routers/navegacao.py` e o bundle `src/static/dist/*` na VM de produção (`10.34.0.202`) sem alterar arquivos gerenciados pela TI, reiniciar `sistemalec.service` e executar smoke tests verificando `/api/health`, `GET /api/navegacao/paineis?janela_meses=12&refresh=true`, igualdade exata entre `/api/navegacao/alertas/count` e a soma dos alertas vermelhos nas tabelas em 12 meses, presença dos casos `FUTURO` fora da janela e ausência de verdes/Lista Principal fora da janela.
