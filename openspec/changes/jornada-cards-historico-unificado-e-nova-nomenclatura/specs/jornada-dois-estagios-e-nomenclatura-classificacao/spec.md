# Spec Delta

## Purpose

Reorganizar os painéis da Jornada Pré-operatória em 2 estágios (Estágio 1 — EPO e Estágio 2 — APA), substituir os rótulos numéricos com o termo "Tabela" pelos próprios títulos descritivos e padronizar o vocabulário trocando "Subtabela" por "Classificação" e "Subdivisão" por "Subclassificação" em toda a interface, exportações e Histórico.

## ADDED Requirements

### Requirement: Estrutura visual em 2 Estágios com 3 painéis cada e remoção do termo "Tabela"
O módulo **Jornada Pré-operatória** SHALL organizar seus 6 painéis em exatamente **2 estágios** (2 blocos/fileiras com 3 cards lado a lado em cada bloco), utilizando os próprios títulos dos painéis sem o termo `"Tabela"` nem códigos numéricos (`Tabela 1.1`, `1.2`, `2`, `3.1`, `3.2`, `4`):
- **Estágio 1 — Consulta de Enfermagem Pré-operatória (EPO)** (exibindo o total somado dos 3 painéis de EPO):
  1. **`Consulta EPO agendada`** (anteriormente `Tabela 1.1`)
  2. **`Consulta EPO não realizada`** (anteriormente `Tabela 1.2`)
  3. **`Consulta EPO realizada`** (anteriormente `Tabela 2`)
- **Estágio 2 — Consulta de Avaliação Pré-Anestésica (APA)** (exibindo o total somado dos 3 painéis de APA):
  1. **`APA agendada`** (anteriormente `Tabela 3.1`)
  2. **`APA não realizada`** (anteriormente `Tabela 3.2`)
  3. **`APA realizada`** (anteriormente `Tabela 4`)
- Os contadores em 3 cores (verde claro, amarelo claro, vermelho — omitindo zeros) e o número total geral discreto no canto superior direito SHALL ser integralmente preservados nos 6 cards.
- Os títulos limpos (sem `"Tabela X"`) SHALL ser aplicados consistentemente nos cabeçalhos de filtro, busca global de pacientes, modais de confirmação/transição, exportação Excel e novas transições gravadas no Histórico.

#### Scenario: Usuário abre a Jornada Pré-operatória e vê os 2 estágios
- **WHEN** um usuário `ADMIN` ou `GESTAO_LEC` acessa o módulo **Jornada Pré-operatória**
- **THEN** visualiza o bloco **Estágio 1 — Consulta de Enfermagem Pré-operatória (EPO)** contendo os 3 cards (`Consulta EPO agendada`, `Consulta EPO não realizada`, `Consulta EPO realizada`) e o bloco **Estágio 2 — Consulta de Avaliação Pré-Anestésica (APA)** contendo os 3 cards (`APA agendada`, `APA não realizada`, `APA realizada`), sem nenhuma menção a `"Tabela 1.1"`, `"Tabela 1.2"`, `"Tabela 2"`, `"Tabela 3.1"`, `"Tabela 3.2"` ou `"Tabela 4"`

---

### Requirement: Substituição global de "Subtabela" por "Classificação" e de "Subdivisão" por "Subclassificação"
Em todo o módulo **Jornada Pré-operatória** (barra de visões, barra de subclassificações, botões, tooltips, textos explicativos, modais de confirmação/reagendamento/transição, resultados da busca global, exportação Excel) e nos novos registros gravados pelo backend no menu **Histórico**:
- Todas as ocorrências visíveis ao usuário do termo **`Subtabela`** / **`Subtabelas`** SHALL ser substituídas por **`Classificação`** / **`Classificações`**.
- Todas as ocorrências visíveis ao usuário do termo **`Subdivisão`** / **`Subdivisões`** SHALL ser substituídas por **`Subclassificação`** / **`Subclassificações`**.
- Os identificadores internos persistidos no banco de dados SQLite (`T1_1`, `T1_2`, `T2`, `T3_1`, `T3_2`, `T4` e códigos de classificação) SHALL ser preservados para manter 100% de compatibilidade com registros existentes.
- No menu **Histórico > Ver Detalhes**, tanto as novas transições (`Consulta EPO não realizada › Classificação: Reagendar consulta EPO › 2. Reagendamento imediato`) quanto os registros antigos já gravados no banco SHALL continuar exibindo corretamente o bloco **Transição na Jornada Pré-operatória** (`Saiu de` ➔ `Foi para`).

#### Scenario: Visualização de classificações e subclassificações dentro de Consulta EPO não realizada
- **WHEN** o usuário seleciona `Consulta EPO não realizada` e clica em `Classificação: Reagendar consulta EPO`
- **THEN** a barra superior exibe `Classificação: Reagendar consulta EPO` e `Classificação: Sem seguimento cirúrgico` (sem o termo `Subtabela`), e a barra interna exibe `Subclassificação de "Reagendar consulta EPO"` com as 3 opções (`1. Reagendamento futuro`, `2. Reagendamento imediato`, `3. Reagendamento solicitado`) sem o termo `Subdivisão`

#### Scenario: Nova transição registrada no Histórico utiliza os novos nomes
- **WHEN** o usuário classifica um paciente de `Consulta EPO não realizada` para `Reagendar consulta EPO` (`2. Reagendamento imediato`) e abre **Ver Detalhes** no **Histórico**
- **THEN** o bloco de transição exibe `Saiu de: Consulta EPO não realizada › Lista Principal` ➔ `Foi para: Consulta EPO não realizada › Classificação: Reagendar consulta EPO › 2. Reagendamento imediato`
