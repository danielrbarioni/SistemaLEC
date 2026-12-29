# Tasks

## 1. Backend — Encerramento opcional de observação vigente e resgate em Listas Principais

- [x] 1.1 Adicionar o parâmetro opcional `encerrar_observacao_vigente: bool = False` nos endpoints `POST /api/navegacao/classificar`, `POST /api/navegacao/classificacao/transicao`, `POST /api/navegacao/classificacao/ticar` e `DELETE /api/navegacao/classificacao/{classificacao_id}` em `src/routers/navegacao.py`, encerrando a observação vigente do paciente na tabela atual e gravando o evento `NAV_OBSERVACAO` no Histórico na mesma transação quando `True`; validar via teste unitário local cobrindo manutenção (`False`) e encerramento (`True`) com verificação de histórico.
- [x] 1.2 Estender `GET /api/navegacao/paineis`, `_montar_listas_paineis_com_resgate` e `_sincronizar_estados_e_observacoes` em `src/routers/navegacao.py` para resgatar pacientes fora da `janela_meses` que possuam observação `VIGENTE` em Listas Principais (de qualquer um dos 6 painéis, com enriquecimento clínico em `T2`/`T4`), mantendo classificações verdes fora da janela ocultas e encerrando automaticamente observações vigentes de pacientes resgatados que foram realocados para outra tabela no AGHU; validar via bateria de testes unitários cobrindo todos os cenários.

## 2. Frontend — Pergunta nos modais de confirmação e atualização do informativo `(i)`

- [x] 2.1 Atualizar os 3 modais de ação em `frontend/src/views/NavegacaoLec.vue` (`modalConfirmacao`, `modalReagendamento` e `modalTransicaoDestino`) para exibir o texto da observação vigente atual e exigir a escolha explícita entre **Manter observação vigente** e **Encerrar observação vigente** sempre que o paciente possuir observação vigente e permanecer na mesma tabela (exibindo aviso informativo de encerramento automático nas ações que mudam de tabela), enviando `encerrar_observacao_vigente` ao backend; verificar com `npm run build` (`vue-tsc && vite build`) sem erros.
- [x] 2.2 Atualizar o balão informativo `(i)` ao lado de **Janela AGHU** e os tooltips da etiqueta `Fora da janela` em `frontend/src/views/NavegacaoLec.vue` para mencionar expressamente a permanência de pacientes nas **Listas Principais com observação vigente**; verificar com `npm run build` sem erros.

## 3. Publicação e Validação em Produção

- [x] 3.1 Publicar `src/routers/navegacao.py` e `src/static/dist/*` na VM de produção (`10.34.0.202`) sem tocar em arquivos gerenciados pela TI, reiniciar `sistemalec.service` e executar smoke tests verificando `/api/health`, `GET /api/navegacao/paineis?janela_meses=12&refresh=true`, consistência de `/api/navegacao/alertas/count` e integridade do novo bundle servido.
