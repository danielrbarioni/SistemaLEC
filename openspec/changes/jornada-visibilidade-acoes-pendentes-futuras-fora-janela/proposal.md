# Proposal

## Why

No módulo **Jornada Pré-operatória**, o recorte padrão da **Janela AGHU** (12 meses) filtra todas as consultas EPO/APA anteriores ao horizonte escolhido. Porém, pacientes que já possuem classificações com **ações pendentes (vermelho)** ou **reagendamentos futuros (amarelo)** acabam desaparecendo das tabelas assim que sua consulta de referência ultrapassa os 12 meses — causando inconsistência visível com o contador de alertas da barra lateral (que considera todos os alertas ativos no banco, independentemente da janela) e fazendo sumir pacientes aguardando a vez na LEC em *1. Reagendamento futuro*.

## What Changes

- **Permanência de ações pendentes e futuras fora da Janela AGHU**: Garantir que pacientes com classificações ativas em **ações pendentes (vermelho)** (`2. Reagendamento imediato` em `T1_2`, `T3_2`, `T4` e `1. Agendamento imediato` em `T2`) ou **ações futuras (amarelo)** (`1. Reagendamento futuro` em `T1_2`, `T3_2`, `T4`) permaneçam visíveis em suas respectivas tabelas, classificações e subclassificações **independentemente da `janela_meses` selecionada** (ex.: 12 meses padrão).
- **Preservação rigorosa da Janela AGHU para Listas Principais e classificações verdes**: Manter o recorte da `janela_meses` para todas as **Listas Principais** (`T1_1`, `T1_2`, `T2`, `T3_1`, `T3_2`, `T4`) e todas as classificações/subclassificações concluídas ou sem ação pendente (**verde**: `3. Reagendamento solicitado`, `2. Agendamento solicitado`, `Paciente "liberado para cirurgia" no Sistema LEC`, `Procedimento já realizado`, `Sem seguimento cirúrgico`).
- **Revalidação contra o AGHU para pacientes resgatados fora da janela**: Consultar no AGHU a consulta EPO/APA mais recente (sem limite de data) apenas para os `pac_codigo` que possuam classificação pendente/futura e não retornaram na janela selecionada. Caso o paciente tenha tido uma nova consulta EPO/APA no AGHU (mesmo que anterior à janela atual), limpar automaticamente a classificação/pendência superada e não exibi-lo fora da janela.
- **Enriquecimento clínico coerente para resgatados em `T2` e `T4`**: Garantir que pacientes resgatados fora da janela em `Consulta EPO realizada` (`T2`) e `APA realizada` (`T4`) também tenham seus exames pré-operatórios, consultas pré-operatórias e cirurgias pós-APA carregados a partir do horizonte compatível com sua consulta de referência.
- **Sinalização discreta na interface**: Marcar no payload da API (`fora_janela_aghu: true`) e exibir uma etiqueta discreta na coluna de data da consulta (e nota explicativa no seletor da Janela AGHU) informando quando um paciente é exibido fora da janela por possuir ação pendente ou reagendamento futuro.

## Capabilities

### New Capabilities
- `jornada-janela-visibilidade-pendencias`: Regras de visibilidade temporal da Jornada Pré-operatória que mantêm ações pendentes (vermelho) e reagendamentos futuros (amarelo) sempre visíveis e consistentes com o contador de alertas, preservando o filtro da Janela AGHU para Listas Principais e classificações em verde.

### Modified Capabilities
<!-- Nenhuma spec existente em openspec/specs/ tem requisito alterado -->

## Impact

- **Backend**: [navegacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/navegacao.py) — endpoint `GET /api/navegacao/paineis` (helper `_classificacao_isenta_janela`, query complementar por `pac_codigo` no AGHU sem corte de data para resgate, revalidação/limpeza de classificações superadas fora da janela e enriquecimento de exames/consultas pré-op/cirurgias pós-APA).
- **Frontend**: [NavegacaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/NavegacaoLec.vue) — indicador visual discreto `Fora da janela` na coluna de data para itens com `fora_janela_aghu = true` e tooltip/dica no seletor `Janela AGHU`.
- **Banco AGHU (PostgreSQL)**: Somente leitura (`SELECT` adicional filtrado por lista pequena de `pac_codigo` indexados).
- **Banco local (SQLite)**: Nenhuma alteração de schema; utiliza a tabela existente `navegacao_classificacoes` e garante alinhamento exato com `GET /api/navegacao/alertas/count`.
