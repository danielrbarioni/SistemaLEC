# Tasks

## 1. Backend — Unificação de Exames e Consultas Pré-Op nas Tabelas 2 e 4 ("Regras da exibição de exames pré-op. e consultas pré-op.")

- [x] 1.1 Atualizar `src/routers/navegacao.py` para remover `grades_pos_apa` e enriquecer tanto `tabela_2` (`Consulta EPO realizada`) quanto `tabela_4` (`APA realizada`) com `exames_solicitados` (`grupos_exames`) e `consultas_preop` (`grades_preop`), mantendo na `Tabela 2` os exames/consultas dentro do intervalo de dados buscado (`janela_meses`) e filtrando na `Tabela 4` apenas os exames e consultas solicitados/agendados no dia da APA ou após a APA (`dt_evento.date() >= dt_apa.date()`), validando a compilação Python

## 2. Frontend — Colunas/Filtros na Tabela 4, Modal `Consultas e Exames monitorados` (4 Categorias) e Exportação Excel (`.xlsx`)

- [x] 2.1 Atualizar `frontend/src/views/NavegacaoLec.vue` para exibir na `Tabela 4` as mesmas colunas (`Exames Pré-Operatórios Solicitados` e `Consultas Pré-Operatórias`) e os mesmos 4 filtros (`Grupo/Exame`, `Situação dos Exames`, `Situação das Consultas Pré-Op` e `Grades de Consulta Pré-Op`) da `Tabela 2`
- [x] 2.2 Atualizar o modal `⚙️ Consultas e Exames monitorados` em `frontend/src/views/NavegacaoLec.vue` para exibir as 4 categorias (`1. Grades de Enfermagem (EPO)`, `2. Grupos e Exames Pré-Operatórios`, `3. Grades de Consultas Pré-Operatórias` e `4. Grades da Avaliação Pré-Anestésica (APA)`), removendo a categoria 5 e atualizando as legendas dos estágios/tabelas alimentados
- [x] 2.3 Implementar em `frontend/src/views/NavegacaoLec.vue` a exportação para Excel (`.xlsx`) com `xlsx-js-style`: 1ª linha com estágio/tabela (e subtabela), data/hora da exportação e intervalo de dados; 1 aba por subtabela nas tabelas que possuem subtabelas mantendo os filtros aplicados; omissão da coluna de classificação/ação; e geração de `max(1, qtd_exames, qtd_consultas_preop)` linhas por paciente nas Tabelas 2 e 4 com mesclagem vertical (`!merges`) das colunas do paciente e colunas filtráveis de exames e consultas pré-op, validando o build (`npm run build`)

## 3. Deploy e Verificação em Produção (VM)

- [x] 3.1 Implantar backend e frontend na VM (`10.34.0.202`), reiniciar `sistemalec.service` e verificar via API `/api/navegacao/paineis?refresh=true` o filtro temporal `>= data da consulta` nos exames e consultas pré-op das Tabelas 2 e 4
