# Spec Delta

## Purpose

Exibir a distribuição de pacientes nos retângulos das 6 tabelas do menu Jornada Pré-operatória por meio de badges em 3 faixas de cor (verde claro, amarelo claro e vermelho, omitindo cores com contagem zero) acompanhados do total geral discreto no canto superior direito, e padronizar as nomenclaturas das subdivisões da Tabela 2 e da Tabela 4 em toda a aplicação e no Histórico.

## ADDED Requirements

### Requirement: Contadores coloridos em 3 faixas e total discreto nos retângulos das 6 tabelas da Jornada Pré-operatória
Cada um dos 6 retângulos de seleção de tabela no menu **Jornada Pré-operatória** SHALL exibir a distribuição dos pacientes daquela tabela em até 3 badges com fundos coloridos — **verde claro**, **amarelo claro** e **vermelho** — somados ao **número total geral de pacientes da tabela** em tamanho menor no canto superior direito, sem badge colorido, obedecendo às seguintes regras:
- Qualquer cor cuja contagem na tabela seja `0` SHALL NOT ser exibida no retângulo daquela tabela.
- Em todas as 6 tabelas, a soma `verde claro + amarelo claro + vermelho` SHALL ser exatamente igual ao total geral de pacientes da tabela.
- Cada badge colorido SHALL possuir tooltip explicativo (atributo `title`) detalhando quais grupos/subdivisões daquela tabela compõem aquele número.
- O número total geral de pacientes da tabela SHALL aparecer no canto superior direito em tamanho menor e sem fundo/badge colorido, mantendo leitura nítida tanto no estado selecionado quanto no estado não selecionado do retângulo.
- O mesmo padrão de 3 cores (**verde claro**, **amarelo claro** e **vermelho**, omitindo cores com contagem `0`) SHALL aplicar-se também aos cards da **Lista Principal**, das **Subtabelas** e das **Subdivisões das Subtabelas** (incluindo `1. Reagendamento futuro` em amarelo claro, `2. Reagendamento imediato` / `1. Agendamento imediato` / `1. Reclassificação imediata` em vermelho e `3. Reagendamento solicitado` / `2. Agendamento solicitado` / `2. Reclassificação executada` em verde claro), exibindo o número total geral discreto no canto superior direito apenas nas subtabelas que admitem mais de uma cor (`Reagendar consulta EPO`, `Agendar consulta APA`, `Reagendar consulta APA` e `Paciente pronto no Sistema LEC`) e omitindo esse total duplicado nas subtabelas de cor única (`Lista Principal`, `Sem seguimento cirúrgico` e `Procedimento já realizado`).
- A composição exata das cores por tabela SHALL ser:
  - **Tabela 1.1 (Consulta EPO agendada)**:
    - **Verde claro**: todos os pacientes da Tabela 1.1 (não há ação a ser feita).
  - **Tabela 1.2 (Consulta EPO não realizada)**:
    - **Verde claro**: `3. Reagendamento solicitado` (em `Reagendar consulta EPO`) + `Sem seguimento cirúrgico`.
    - **Amarelo claro**: `Lista Principal` + `1. Reagendamento futuro` (em `Reagendar consulta EPO`).
    - **Vermelho**: `2. Reagendamento imediato` (em `Reagendar consulta EPO`).
  - **Tabela 2 (Consulta EPO realizada)**:
    - **Verde claro**: `2. Agendamento solicitado` (em `Agendar consulta APA`) + `Sem seguimento cirúrgico`.
    - **Amarelo claro**: `Lista Principal`.
    - **Vermelho**: `1. Agendamento imediato` (em `Agendar consulta APA`).
  - **Tabela 3.1 (APA agendada)**:
    - **Verde claro**: todos os pacientes da Tabela 3.1 (não há ação a ser feita).
  - **Tabela 3.2 (APA não realizada)**:
    - **Verde claro**: `3. Reagendamento solicitado` (em `Reagendar consulta APA`) + `Sem seguimento cirúrgico`.
    - **Amarelo claro**: `Lista Principal` + `1. Reagendamento futuro` (em `Reagendar consulta APA`).
    - **Vermelho**: `2. Reagendamento imediato` (em `Reagendar consulta APA`).
  - **Tabela 4 (APA realizada)**:
    - **Verde claro**: `2. Reclassificação executada` (em `Paciente pronto no Sistema LEC`) + `Procedimento já realizado` + `Sem seguimento cirúrgico`.
    - **Amarelo claro**: `Lista Principal`.
    - **Vermelho**: `1. Reclassificação imediata` (em `Paciente pronto no Sistema LEC`).

#### Scenario: Tabela 1.1 e Tabela 3.1 exibem apenas verde claro e total discreto
- **WHEN** existem pacientes nas Tabelas 1.1 e 3.1
- **THEN** seus retângulos exibem apenas o badge **verde claro** com o total de pacientes da tabela (omitindo amarelo claro e vermelho) e o número total geral em tamanho menor sem badge colorido no canto superior direito

#### Scenario: Tabela 1.2 ou Tabela 3.2 com pacientes distribuídos entre as 3 cores
- **WHEN** a Tabela 1.2 possui 10 pacientes na Lista Principal, 4 em `1. Reagendamento futuro`, 2 em `2. Reagendamento imediato`, 3 em `3. Reagendamento solicitado` e 1 em `Sem seguimento cirúrgico`
- **THEN** o retângulo da Tabela 1.2 exibe **verde claro = 4**, **amarelo claro = 14**, **vermelho = 2**, e o total geral **20** em tamanho menor sem badge colorido no canto superior direito

#### Scenario: Omissão automática de cor com contagem zero
- **WHEN** a Tabela 2 possui 50 pacientes na Lista Principal, 0 em `1. Agendamento imediato`, 5 em `2. Agendamento solicitado` e 2 em `Sem seguimento cirúrgico`
- **THEN** o retângulo da Tabela 2 exibe **verde claro = 7**, **amarelo claro = 50**, NÃO exibe o badge vermelho, e exibe o total geral **57** em tamanho menor sem badge colorido no canto superior direito

#### Scenario: Tabela 4 contabiliza as 2 subdivisões de Paciente pronto no Sistema LEC em vermelho e verde claro
- **WHEN** a Tabela 4 possui 100 pacientes na Lista Principal, 3 em `1. Reclassificação imediata`, 6 em `2. Reclassificação executada`, 4 em `Procedimento já realizado` e 2 em `Sem seguimento cirúrgico`
- **THEN** o retângulo da Tabela 4 exibe **verde claro = 12**, **amarelo claro = 100**, **vermelho = 3**, e o total geral **115** em tamanho menor sem badge colorido no canto superior direito

---

### Requirement: Renomeação padronizada das subdivisões da Tabela 2 e da Tabela 4
O sistema SHALL renomear as subdivisões das subtabelas de ação da Tabela 2 e da Tabela 4, mantendo integralmente seus comportamentos de alerta (pendente gera alerta vermelho; check dado baixa o alerta) e propagando as novas nomenclaturas de forma consistente em toda a interface, busca global, exportação Excel e registro de transições no menu Histórico:
- Em **Tabela 2 → Subtabela `Agendar consulta APA`**:
  - A subdivisão pendente (alerta vermelho) SHALL chamar-se **`1. Agendamento imediato`** (substituindo `Ações Pendentes`).
  - A subdivisão com check dado (sem alerta) SHALL chamar-se **`2. Agendamento solicitado`** (substituindo `Ações Solicitadas`).
- Em **Tabela 4 → Subtabela `Paciente pronto no Sistema LEC`**:
  - A subdivisão pendente (alerta vermelho) SHALL chamar-se **`1. Reclassificação imediata`** (substituindo `Ações Pendentes`).
  - A subdivisão com check dado (sem alerta) SHALL chamar-se **`2. Reclassificação executada`** (substituindo `Ações Solicitadas` / `Ações Concluídas`).

#### Scenario: Subdivisões da Tabela 2 exibem Agendamento imediato e Agendamento solicitado
- **WHEN** o usuário abre a subtabela `Agendar consulta APA` na Tabela 2
- **THEN** os botões de subdivisão exibem **`1. Agendamento imediato`** e **`2. Agendamento solicitado`**, e os diálogos de confirmação, resultados da busca global, abas do Excel e novas transições gravadas no Histórico utilizam exatamente esses nomes

#### Scenario: Subdivisões da Tabela 4 exibem Reclassificação imediata e Reclassificação executada
- **WHEN** o usuário abre a subtabela `Paciente pronto no Sistema LEC` na Tabela 4
- **THEN** os botões de subdivisão exibem **`1. Reclassificação imediata`** e **`2. Reclassificação executada`**, e os diálogos de confirmação, resultados da busca global, abas do Excel e novas transições gravadas no Histórico utilizam exatamente esses nomes

#### Scenario: Retrocompatibilidade com registros antigos no Histórico
- **WHEN** o usuário abre **Ver Detalhes** no menu **Histórico** para uma ação antiga de `Agendar consulta APA` ou `Paciente pronto no Sistema LEC` (gravada antes desta alteração)
- **THEN** o bloco **Transição na Jornada Pré-operatória** continua exibindo a transição de forma coerente sem erros, e novas ações gravam explicitamente `1. Agendamento imediato` / `2. Agendamento solicitado` (T2) e `1. Reclassificação imediata` / `2. Reclassificação executada` (T4)
