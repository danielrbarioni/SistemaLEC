# Design

## Context

Veja [proposal.md](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/openspec/changes/jornada-visibilidade-acoes-pendentes-futuras-fora-janela/proposal.md) para a motivação.
Atualmente, `GET /api/navegacao/paineis` em [navegacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/navegacao.py) executa `sql_principais` filtrando todas as consultas EPO/APA por `c.dt_consulta >= CURRENT_DATE - (:meses * INTERVAL '1 month')`. Já `GET /api/navegacao/alertas/count` contabiliza todos os registros pendentes em `navegacao_classificacoes` (`requer_acao = 1 AND acao_realizada = 0 AND classificacao != 'PACIENTE_PRONTO_LEC'`) sem recorte temporal.

Em produção (verificação read-only em 28/12/2026), isso provoca hoje uma divergência imediata de 10 alertas vermelhos (90 no menu lateral vs. 80 nos painéis de 12 meses, todos em `T2 > AGENDAR_APA` com consultas entre 07/2025 e 12/2025) e oculta 1 paciente em `T1_2 > REAGENDAR_EPO > 1. Reagendamento futuro` (amarelo), enquanto 15 pacientes em `SEM_SEGUIMENTO` (verde) > 12 meses devem continuar ocultos na janela padrão.

Restrições do ambiente:
- O banco AGHU (PostgreSQL) é estritamente somente leitura.
- Nenhum arquivo gerenciado pela TI (`health.py`, `version.py`, `auth.py`, `main.py`) deve ser alterado.
- O tempo de resposta de `GET /api/navegacao/paineis` deve permanecer baixo (~2s).

## Goals / Non-Goals

**Goals:**
- Garantir que todas as ações pendentes (vermelho) e reagendamentos futuros (amarelo) sejam sempre resgatados, revalidados contra o AGHU e exibidos nos painéis, mantendo a contagem dos painéis idêntica à do badge lateral `/alertas/count`.
- Preservar integralmente o recorte de `janela_meses` para Listas Principais (`T1_1`..`T4`), promoções isoladas para Lista Principal e todas as classificações/subclassificações em verde.
- Limpar automaticamente classificações pendentes/futuras antigas que tenham sido superadas por novas consultas EPO/APA no AGHU, mesmo que o novo evento também seja anterior à `janela_meses`.
- Garantir enriquecimento coerente de exames pré-op, consultas pré-op e cirurgias pós-APA para pacientes resgatados fora da janela em `T2` e `T4`.
- Indicar discretamente na UI (`NavegacaoLec.vue`) quais linhas pertencem a consultas anteriores à `janela_meses`.

**Non-Goals:**
- Alterar o comportamento padrão da `janela_meses` (continua 12 meses) ou criar novas tabelas no SQLite.
- Exibir pacientes de classificações verdes (`Sem seguimento cirúrgico`, `Procedimento já realizado`, `Paciente "liberado para cirurgia" no Sistema LEC`, `Reagendamento solicitado`, `Agendamento solicitado`) ou Listas Principais anteriores à `janela_meses`.
- Alterar as regras de encerramento automático de observações vigentes (`_sincronizar_estados_e_observacoes` continua seguro, pois só encerra observação quando o paciente muda de painel).

## Decisions

### 1. Critério centralizado de isenção da Janela AGHU (`_classificacao_isenta_janela`)
- **Decisão**: Criar uma função pura `_classificacao_isenta_janela(cls_obj: Optional[NavegacaoClassificacao]) -> bool` no backend:
  - Retorna `False` para `None` e para `PACIENTE_PRONTO_LEC`.
  - Retorna `True` se `bool(cls_obj.requer_acao) and not bool(cls_obj.acao_realizada)` (ações pendentes vermelhas: `REAGENDAR_EPO` imediato, `AGENDAR_APA` imediato, `REAGENDAR_APA` imediato).
  - Retorna `True` se `cls_obj.classificacao in CLASSIFICACOES_REAGENDAMENTO_TRIPLO` e `_resolver_substatus_reagendamento(cls_obj) == "FUTURO"` (`1. Reagendamento futuro`, amarelo).
  - Retorna `False` para todos os demais casos (verdes e `REALIZADA_SEM_REGISTRO_AGHU` isolada).
- **Alternativa considerada**: Filtrar apenas por `requer_acao == 1`. Rejeitada porque deixaria de fora `1. Reagendamento futuro` (amarelo), que tem `requer_acao = 0` e foi expressamente solicitado pelo usuário.

### 2. Query complementar cirúrgica no AGHU apenas para `pacs_resgate_fora_janela`
- **Decisão**:
  1. Executar normalmente `sql_principais` com filtro `c.dt_consulta >= CURRENT_DATE - (:meses * INTERVAL '1 month')`, coletando `pacs_na_janela`.
  2. Coletar `pacs_resgate = {int(c.pac_codigo) for c in classif_por_pac_tab.values() if _classificacao_isenta_janela(c) and int(c.pac_codigo) not in pacs_na_janela}`.
  3. Se `pacs_resgate` não for vazio, executar uma segunda query idêntica em projeção (`DISTINCT ON (p.prontuario, e.sigla) ... ORDER BY p.prontuario, e.sigla, c.dt_consulta DESC`), **sem filtro de data**, restringida por `c.pac_codigo = ANY(:pacs_resgate)`.
  4. Processar esses pacientes pelo **mesmo** algoritmo de progressão de estágio (EPO vs. APA) e compatibilidade (`_classificacao_compativel_com_evento`), incluindo suporte a pacientes promovidos via `REALIZADA_SEM_REGISTRO_AGHU` em `T1_2`/`T3_2` que depois receberam ação pendente/futura em `T2`/`T4`.
  5. Para pacientes de `pacs_resgate`:
     - Só incluir o item na respectiva tabela (`T1_2`, `T2`, `T3_2` ou `T4`) se a classificação efetiva aplicada no destino satisfizer `_classificacao_isenta_janela(cls_efetiva)`. Nesse caso, setar `item["fora_janela_aghu"] = True`.
     - Se a classificação antiga foi superada por uma nova consulta no AGHU (mesmo anterior à `janela_meses`), `pcod` entra em `todos_pacs` sem constar em `classificacoes_ativas_ids`, acionando automaticamente o bloco já existente de limpeza de `classificacoes_superadas` (remove `NavegacaoClassificacao` e marca `Solicitacao` pendente como `CONCLUIDO`), e o paciente **não** é adicionado a nenhuma tabela da janela atual.
- **Alternativa considerada**: Remover o filtro `dt_consulta` da query principal ou aumentar a janela global para 60 meses e filtrar no Python. Rejeitada porque degradaria significativamente o desempenho e o volume transferido do AGHU PostgreSQL. A query complementar consulta apenas ~10–50 `pac_codigo` indexados (poucos milissegundos).
- **Alternativa considerada**: Montar linhas sintéticas usando apenas os campos salvos no SQLite (`NavegacaoClassificacao`) sem ir ao AGHU. Rejeitada porque não detectaria novas consultas EPO/APA no AGHU (mantendo alertas fantasmas) nem carregaria `nome_paciente`, `dt_nascimento`, `nome_social`, exames e cirurgias atualizados.

### 3. Enriquecimento clínico (Exames Pré-Op, Consultas Pré-Op e Cirurgias pós-APA) para resgatados em `T2` e `T4`
- **Decisão**:
  - Manter as queries principais de `sql_preop`, `sql_exames` e `sql_cirurgias` inalteradas (filtradas por `janela_meses`) para os pacientes dentro da janela.
  - Quando houver pacientes com `fora_janela_aghu == True` em `tabela_2` ou `tabela_4` (`pacs_2_4_fora`), executar mini-queries dedicadas restritas a `pac_codigo = ANY(:pacs_2_4_fora)` com corte temporal baseado na menor `data_consulta` entre esses pacientes:
    - Exames e Consultas Pré-Op: a partir de `min_dt_fora_janela - 90 dias` (cobrindo pedidos feitos logo antes/durante a EPO/APA de referência até hoje, sem puxar histórico remoto de anos anteriores).
    - Cirurgias pós-APA (`tabela_4` fora da janela): a partir de `min_dt_apa_fora_janela` (mantendo o filtro por paciente `c_item["data_iso"] >= dt_apa_date`).
  - Mesclar os dicionários por `pac_codigo` (os `pacs_2_4_fora` são disjuntos dos pacientes dentro da janela).
- **Alternativa considerada**: Adicionar cláusula `OR` nas queries principais de exames/consultas/cirurgias. Rejeitada porque cláusulas `OR` sobre colunas de data + `pac_codigo` frequentemente impedem o PostgreSQL de escolher planos ótimos por índice nas tabelas grandes (`ael_item_solicitacao_exames`, `aac_consultas`).

### 4. Sincronização de alertas na UI e sinalização discreta (`fora_janela_aghu`)
- **Decisão**:
  - Cada item retornado pelo backend passa a incluir `"fora_janela_aghu": bool` (`False` para itens dentro da janela; `True` para itens resgatados).
  - Em [NavegacaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/NavegacaoLec.vue):
    - Na coluna **Data da Consulta**, quando `row.fora_janela_aghu` for `true`, exibir uma pequena pílula discreta (`Fora da janela`) com tooltip explicativo: `"Consulta anterior à janela AGHU de X meses — mantido visível por possuir ação pendente ou reagendamento futuro"`.
    - No seletor **Janela AGHU** no topo, adicionar tooltip (`title`) informando que o recorte se aplica às Listas Principais e classificações concluídas (verde), enquanto ações pendentes (vermelho) e reagendamentos futuros (amarelo) permanecem sempre visíveis.
    - Quando o usuário altera ou recarrega painéis e uma limpeza automática ocorre no backend, atualizar também o badge lateral se necessário (o `carregarPaineis` já roda na entrada da tela; podemos disparar o evento/refresh do badge de alertas após carregar os painéis caso o backend limpe pendências superadas).

## Risks / Trade-offs

- **[Paciente com grade desativada na configuração]** → Se uma especialidade EPO/APA estiver desativada em `config`, o paciente de resgate pode não retornar linhas em `sql_resgate` (`e.sigla = ANY(:siglas)`). **Mitigação**: Só considerar uma classificação como superada se o `pcod` efetivamente retornou pelo menos uma consulta na query do AGHU (`pcod in todos_pacs`), evitando apagar classificações caso uma grade seja temporariamente desativada.
- **[Filtro manual "Data da Consulta (De / Até)" na tela]** → O filtro manual de data preenchido pelo usuário continua funcionando sobre `row.data_consulta` normalmente, inclusive para pacientes fora da janela; ao limpar filtros, todos reaparecem.
- **[Paciente fora da janela que recebe check ou cancelamento]** → Ao dar check (passando para verde) ou cancelar (voltando para Lista Principal ou Sem seguimento), o paciente sairá da visualização de 12 meses no recarregamento imediato. **Mitigação**: A etiqueta `Fora da janela` com tooltip torna esse comportamento transparente e previsível para o usuário (e o paciente continua acessível se ampliar a janela AGHU ou consultar o Histórico).

## Migration Plan

1. Não há migração de banco de dados (schema SQLite inalterado; AGHU somente leitura).
2. Deploy envolve apenas `src/routers/navegacao.py` e o bundle compilado do frontend (`src/static/dist/*`).
3. Rollback trivial: restaurar a versão anterior de `src/routers/navegacao.py` e `src/static/dist/*` e reiniciar `sistemalec.service`.
