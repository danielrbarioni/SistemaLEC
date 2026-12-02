# Tasks

## 1. Backend — Modelo SQLite, Router `/api/outras-solicitacoes`, Consulta AGHU e Isolamento de Contadores

- [x] 1.1 Criar o modelo `OutraSolicitacao` (`outras_solicitacoes` com `dados_json` extensível) em `src/models/outra_solicitacao.py`, registrar em `src/main.py` e atualizar `src/routers/solicitacao.py` (`/pendentes-resumo`) para excluir `origem_menu = "Outras Solicitações"` do contador de `Solicitações LEC`
- [x] 1.2 Criar `src/routers/outras_solicitacoes.py` com controle de acesso inicial restrito a `ADMIN`, endpoints de listagem por categoria (`URGENCIA`, `INTERNADO`, `SUBSTITUICAO_LEC`), criação, edição enquanto `PENDENTE`, aprovação/rejeição com justificativa, solicitação de exclusão pós-aprovação (com alerta pendente), contagem de alertas por submenu (`/alertas/count`), registro de eventos no `Histórico` (`origem_menu = "Outras Solicitações"`) e consulta somente leitura ao AGHU (`/aghu/paciente/{prontuario}?incluir_cirurgias=true|false`) trazendo nome/nascimento/nome da mãe e cirurgias agendadas `>= hoje`, validando a compilação Python (`py_compile`)

## 2. Frontend — Menu Expansível, Rotas, Views e Histórico

- [x] 2.1 Atualizar `frontend/src/layouts/DefaultLayout.vue` e `frontend/src/router/index.ts` para adicionar o menu expansível `Outras Solicitações` (restrito inicialmente a `ADMIN`, com ícone de reloginho pulsante e badges vermelhos de pendências) abrindo os 3 submenus `Urgência`, `Internado` e `Substituição LEC` com guards de rota
- [x] 2.2 Criar `frontend/src/views/OutrasSolicitacoesInclusao.vue` (reutilizada pelos submenus `Urgência` e `Internado`) com a seção `Nova Solicitação de Inclusão (de Urgência / de Internado)` (campos base extensíveis + busca de paciente no AGHU) e a seção `Acompanhamento das Solicitações de Inclusão` (`Solicitações Pendentes` com Editar, Aprovar e Rejeitar; e `Solicitações Concluídas` com Solicitar Exclusão apenas para aprovadas)
- [x] 2.3 Criar `frontend/src/views/SubstituicaoLec.vue` com a seção `Nova Solicitação de Substituição LEC` (busca automática do paciente substituído + lista/seleção de procedimentos agendados no AGHU `>= hoje` permitindo prosseguir mesmo sem procedimento agendado + busca automática do paciente substituto + destaque reforçando Aviso Cirúrgico no Sistema LEC) e a seção `Acompanhamento das Solicitações de Substituição LEC`, atualizando `frontend/src/views/Historico.vue` com `Origem / Menu = Outras Solicitações` e validando o build (`npm run build`)

## 3. Deploy e Verificação em Produção (VM)

- [x] 3.1 Implantar backend e frontend na VM (`10.34.0.202`), garantir criação da tabela `outras_solicitacoes` no SQLite, reiniciar `sistemalec.service` e verificar via API `/api/outras-solicitacoes/alertas/count` e `/api/outras-solicitacoes/aghu/paciente/...` que os endpoints e a leitura do AGHU funcionam sem erros
