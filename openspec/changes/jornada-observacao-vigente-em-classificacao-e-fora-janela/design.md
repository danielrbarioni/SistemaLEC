# Design

## Context

Veja [proposal.md](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/openspec/changes/jornada-observacao-vigente-em-classificacao-e-fora-janela/proposal.md) para a motivação.
A Jornada Pré-operatória já possui:
- Tabela `navegacao_observacoes` com status `VIGENTE` / `ENCERRADA`, encerramento automático em mudança de tabela (`_sincronizar_estados_e_observacoes` e `REALIZADA_SEM_REGISTRO_AGHU`) e encerramento manual via modal do paciente.
- Resgate complementar no AGHU em `GET /api/navegacao/paineis` via `_montar_listas_paineis_com_resgate` (hoje cobrindo ações pendentes vermelhas e `1. Reagendamento futuro` amarelo em `REAGENDAR_EPO`), com flag `fora_janela_aghu` e mini-queries dedicadas de enriquecimento clínico em `T2` e `T4`.

## Goals / Non-Goals

**Goals:**
- Permitir que o usuário decida explicitamente manter ou encerrar a observação vigente diretamente nos modais de confirmação de classificação/ação na mesma tabela.
- Estender o resgate fora da Janela AGHU para pacientes nas **Listas Principais** (dos 6 painéis) que possuam observação `VIGENTE` naquela tabela, com limpeza automática caso novo evento no AGHU os tenha realocado de tabela.
- Atualizar os textos dos tooltips `(i)` da **Janela AGHU** e `Fora da janela`.

**Non-Goals:**
- Alterar schema SQLite ou criar novas tabelas.
- Manter pacientes fora da janela em classificações **verdes** (`Sem seguimento cirúrgico`, `Procedimento já realizado`, `Paciente "liberado para cirurgia" no Sistema LEC`, `Reagendamento solicitado`, `Agendamento solicitado`), que continuam restritas à `janela_meses`.

## Decisions

### 1. Decisão explícita `Manter` vs. `Encerrar` observação vigente nos modais
- **Decisão**: Nos 3 modais de ação de [NavegacaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/NavegacaoLec.vue) (`modalConfirmacao`, `modalReagendamento`, `modalTransicaoDestino`), quando `row?.observacao_vigente` existir e a ação **não** for mudança de tabela (`REALIZADA_SEM_REGISTRO_AGHU` ou desfazer promoção):
  - Exibir um card amarelo destacado com o texto da observação vigente atual e dois botões de opção: **`⭐ Manter observação vigente`** e **`🗂️ Encerrar observação vigente`**.
  - Iniciar sem seleção prévia (`''`, escolha obrigatória antes de confirmar) para garantir que o usuário responda conscientemente à pergunta sem passar batido; se o paciente não tiver observação vigente, o bloco nem é exibido.
  - Em ações que mudam de tabela (`REALIZADA_SEM_REGISTRO_AGHU` ou desfazer promoção), se houver observação vigente, exibir apenas um aviso informativo discreto de que a observação será encerrada automaticamente pela mudança de tabela.
- **Alternativa considerada**: Pré-selecionar `Manter observação vigente` por padrão. Rejeitada para evitar que o usuário confirme no automático sem perceber que havia uma observação vigente a encerrar; ainda assim, exige apenas 1 clique e somente quando há observação vigente.

### 2. Encerramento opcional atômico nos 4 endpoints de ação do backend
- **Decisão**: Adicionar `encerrar_observacao_vigente: bool = False` nos 4 endpoints em [navegacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/navegacao.py):
  - `POST /api/navegacao/classificar` (`ClassificarPacientePayload`)
  - `POST /api/navegacao/classificacao/transicao` (`TransicaoClassificacaoPayload`)
  - `POST /api/navegacao/classificacao/ticar` (`TicarAcaoClassificacaoPayload`)
  - `DELETE /api/navegacao/classificacao/{classificacao_id}` (query param `encerrar_observacao_vigente: bool = False`)
- Quando `encerrar_observacao_vigente` for `True` (e não já tratado por `REALIZADA_SEM_REGISTRO_AGHU`), chamar um helper reutilizável `_encerrar_obs_vigente_com_historico(...)` que encerra a observação `VIGENTE` do paciente na tabela atual e registra o evento `NAV_OBSERVACAO` (`EXECUCAO` / `CONCLUIDO`) no Histórico na mesma transação (`db.commit()`), mantendo a Linha do Tempo e o Histórico 100% íntegros.

### 3. Extensão do resgate fora da janela para Listas Principais com observação vigente
- **Decisão**:
  1. Antes de montar `pacs_resgate` em `GET /api/navegacao/paineis`, consultar `navegacao_observacoes` onde `status == "VIGENTE"`, construindo `obs_vigente_tabs_por_pac: Dict[int, set]` (`pac_codigo -> {tabela_origem}`).
  2. Incluir em `pacs_resgate` todos os `pac_codigo` presentes em `obs_vigente_tabs_por_pac` que não vieram em `pacs_na_janela` (além dos que já entram por `_classificacao_isenta_janela`).
  3. Passar `obs_vigente_tabs_por_pac` para `_montar_listas_paineis_com_resgate`:
     - Quando `fora_janela == True` e o paciente cai na **Lista Principal** de uma tabela `tab` (em qualquer uma das 6: `T1_1`, `T1_2`, `T2`, `T3_1`, `T3_2`, `T4` — inclusive promovido via `REALIZADA_SEM_REGISTRO_AGHU` para a Lista Principal de `T2` ou `T4`): incluí-lo na tabela com `fora_janela_aghu = True` se e somente se `tab in obs_vigente_tabs_por_pac.get(pcod, set())`.
     - Se `fora_janela == True` e a tabela resolvida no AGHU (`tab_resolvida`) difere de alguma `tabela_origem` em `obs_vigente_tabs_por_pac[pcod]`, registrar `(pcod, tab_resolvida, item_resolvido)` em `realocados_fora_janela` retornado pela função.
  4. Passar `realocados_fora_janela` para `_sincronizar_estados_e_observacoes`, que encerra automaticamente as observações `VIGENTE` cuja `tabela_origem != tab_resolvida` e registra a transição detectada no AGHU — evitando que pacientes que mudaram de tabela fora da janela continuem sendo resgatados indevidamente.
  5. Os pacientes resgatados em `T2` e `T4` por observação vigente automaticamente herdam `fora_janela_aghu = True` e passam pelas mini-queries dedicadas de Exames Pré-Op, Consultas Pré-Op e Cirurgias pós-APA já existentes!

## Risks / Trade-offs

- **[Paciente resgatado por observação vigente cuja grade foi desativada]** → Se o `pcod` não retornar nenhuma linha na query do AGHU, ele não entra em `realocados_fora_janela`, preservando sua observação vigente sem encerramento acidental.
- **[Performance no AGHU]** → O volume de pacientes com observação vigente fora da janela é pequeno (dezenas no máximo), e o resgate usa exatamente a mesma query indexada por `c.pac_codigo = ANY(:pacs_resgate)`.

## Migration Plan

1. Sem migração de schema (apenas alteração de código em `src/routers/navegacao.py` e `frontend/src/views/NavegacaoLec.vue`).
2. Deploy envia `src/routers/navegacao.py` e `src/static/dist/*` sem alterar arquivos gerenciados pela TI.
