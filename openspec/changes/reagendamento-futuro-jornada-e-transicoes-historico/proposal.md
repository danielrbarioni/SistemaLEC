# Proposal

## Why

Na rotina do menu **Jornada Pré-operatória**, há pacientes nas tabelas **1.2 (Consulta EPO não realizada)** e **3.2 (APA não realizada)** que precisam ter sua consulta EPO/APA reagendada, mas **não no momento atual** — pois devem aguardar sua vez conforme a ordem da LEC. Hoje, classificar um paciente em **Reagendar consulta EPO** ou **Reagendar consulta APA** gera imediatamente um alerta de ação pendente, poluindo a fila de reagendamentos imediatos, além de não permitir indicar opcionalmente a especialidade cirúrgica para orientar a escolha da grade EPO/APA. Adicionalmente, no menu **Histórico** (**Ver Detalhes**), as ações da Jornada Pré-operatória ainda não exibem de forma padronizada e explícita a transição completa realizada (*de qual tabela/subtabela/subdivisão o paciente saiu para qual tabela/subtabela/subdivisão ele foi*).

## What Changes

- **Pergunta estruturada ao classificar Reagendar EPO / Reagendar APA na Lista Principal (Tabelas 1.2 e 3.2)**:
  - Ao clicar em **Reagendar consulta EPO** (Tabela 1.2) ou **Reagendar consulta APA** (Tabela 3.2) a partir da Lista Principal, em vez da confirmação simples tradicional, o sistema pergunta para qual destino enviar (apenas entre as subdivisões 1 e 2 — nunca diretamente para `3. Reagendamento solicitado`, que só é alcançada ao dar check na subdivisão 2):
    1. **Em cima — `1. Reagendamento futuro`**: sem indicação de especialidade (pois a especialidade só será perguntada quando o paciente sair de `1. Reagendamento futuro` para `2. Reagendamento imediato`); não gera alerta.
    2. **Abaixo — `2. Reagendamento imediato`**: com lista dropdown opcional de especialidade cirúrgica começando por **`Não indicar especialidade`** seguida pelas especialidades cirúrgicas cadastradas no menu **Usuários**; gera alerta vermelho.
- **Nova estrutura em 3 subdivisões nas subtabelas `Reagendar consulta EPO` (T1.2) e `Reagendar consulta APA` (T3.2)**:
  1. **`1. Reagendamento futuro`**:
     - **Não gera alerta**;
     - Ordenada pela **data da consulta EPO/APA** (da mais antiga para a mais recente);
     - Ações disponíveis:
       - **Cancelar** → pergunta o destino entre: (1) voltar para a **Lista Principal** ou (2) ir para **Sem seguimento cirúrgico**;
       - **Reagendar EPO / Reagendar APA** → abre confirmação com dropdown opcional de especialidade cirúrgica (`Não indicar especialidade` + especialidades cadastradas no menu **Usuários**) e envia para **`2. Reagendamento imediato`** (passando a gerar alerta).
  2. **`2. Reagendamento imediato`**:
     - **Gera alerta** (contabilizado nos badges vermelhos do menu lateral, aba da tabela e subtabela);
     - Ordenada pela **data em que foi solicitado o reagendamento imediato** (da mais antiga para a mais recente);
     - Exibe de forma destacada na ação pendente a **especialidade cirúrgica indicada** (quando informada), auxiliando o usuário na escolha da grade EPO/APA;
     - Ações disponíveis:
       - **Cancelar** → pergunta o destino entre: (1) voltar para a **Lista Principal**, (2) voltar para **`1. Reagendamento futuro`** ou (3) ir para **Sem seguimento cirúrgico**;
       - **Dar check na ação pendente** (marcar como solicitada) → envia o paciente para **`3. Reagendamento solicitado`** (baixando o alerta).
  3. **`3. Reagendamento solicitado`**:
     - **Não gera alerta**;
     - Ordenada pela **data em que foi dado check no reagendamento imediato** (da mais antiga para a mais recente);
     - Ação disponível:
       - **Desfazer** → pergunta o destino entre: (1) voltar para a **Lista Principal**, (2) voltar para **`1. Reagendamento futuro`**, (3) voltar para **`2. Reagendamento imediato`** (voltando a gerar alerta) ou (4) ir para **Sem seguimento cirúrgico**.
- **Exportação Excel e busca global na Jornada Pré-operatória**:
  - A exportação Excel multi-abas das Tabelas 1.2 e 3.2 e a busca global de pacientes passam a refletir as 3 subdivisões (`1. Reagendamento futuro`, `2. Reagendamento imediato` e `3. Reagendamento solicitado`) respeitando suas ordenações específicas e incluindo a especialidade indicada.
- **Transição explícita no Histórico (`Ver Detalhes`) para todas as ações da Jornada Pré-operatória**:
  - Todas as ações executadas no menu **Jornada Pré-operatória** (Tabelas 1.2, 2, 3.2 e 4 — classificações, transições entre subdivisões, checks, cancelamentos, desfazimentos e promoções para T2/T4) passam a registrar explicitamente a transição completa (*origem `➔` destino* com tabela, subtabela e subdivisão).
  - No modal **Ver Detalhes** do menu **Histórico**, as ações da Jornada Pré-operatória exibem um bloco destacado mostrando exatamente de onde o paciente saiu e para onde ele foi.

## Capabilities

### New Capabilities
- `jornada-reagendamento-futuro-e-transicoes-historico`: Subdivisão em 3 estágios (`1. Reagendamento futuro`, `2. Reagendamento imediato`, `3. Reagendamento solicitado`) nas subtabelas **Reagendar consulta EPO** (T1.2) e **Reagendar consulta APA** (T3.2) com indicação opcional de especialidade cirúrgica ao enviar para `2. Reagendamento imediato`, ordenações, alertas e transições direcionadas próprias, mais exibição explícita da transição completa (origem `➔` destino) no **Histórico > Ver Detalhes** para todas as ações da **Jornada Pré-operatória**.

### Modified Capabilities
<!-- Nenhuma capability em openspec/specs/ é alterada por esta mudança. -->

## Impact

- **Modelo e Migração SQLite**: [navegacao_config.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/models/navegacao_config.py) e [database_migration_helper.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/helpers/database_migration_helper.py) — adição segura e idempotente das colunas `substatus_reagendamento`, `data_reagendamento_pendente` e `especialidade_indicada` em `navegacao_classificacoes`, com retrocompatibilidade total para registros existentes.
- **Backend**: [navegacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/navegacao.py) — suporte ao modo futuro/imediato e especialidade indicada em `/classificar` e no novo endpoint `/classificacao/transicao`, manutenção da contagem de alertas apenas para `requer_acao=1 AND acao_realizada=0`, e padronização do registro de transição explícita (`Transição: <origem> ➔ <destino>`) no Histórico em todos os endpoints da Jornada Pré-operatória.
- **Frontend — Jornada Pré-operatória**: [NavegacaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/NavegacaoLec.vue) — modal estruturado (em cima `1. Reagendamento futuro` sem especialidade; abaixo `2. Reagendamento imediato` com dropdown opcional de especialidades cirúrgicas do menu Usuários), layout de 3 subdivisões com ordenações específicas, exibição da especialidade indicada na ação pendente, modais de escolha de destino ao Cancelar/Desfazer, atualização da busca global e da exportação Excel.
- **Frontend — Histórico**: [Historico.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/Historico.vue) — bloco dedicado no modal **Ver Detalhes** exibindo visualmente a transição exata (*Saiu de* `➔` *Foi para*) para ações da Jornada Pré-operatória.
