# Proposal

## Why

Na **Jornada Pré-operatória**, observações vigentes permanecem ativas enquanto o paciente continua na mesma tabela — mas, ao realizar uma classificação ou ação sobre um paciente com observação vigente, o usuário muitas vezes precisa decidir no próprio ato se aquela observação deve continuar vigente ou ser encerrada. Além disso, pacientes mantidos em **Listas Principais** com uma observação vigente acabavam desaparecendo da visualização padrão quando sua consulta EPO/APA ultrapassava a **Janela AGHU** selecionada (ex.: 12 meses), correndo o risco de perderem acompanhamento ativo.

## What Changes

- **Pergunta sobre a observação vigente ao confirmar classificações e ações**:
  - Sempre que um paciente possuir **observação vigente** e o usuário confirmar uma classificação/ação na mesma tabela (classificar da Lista Principal, reagendar EPO futuro/imediato, promover futuro → imediato, dar/desfazer check, cancelar/desfazer classificação ou transicionar substatus), o modal de confirmação exibe o texto da observação vigente e pergunta explicitamente se ela deve ser **Mantida como vigente** ou **Encerrada** (escolha explícita antes de confirmar).
  - Se o usuário escolher **Encerrar**, o backend encerra a observação vigente no mesmo ato da ação e registra o encerramento no Histórico (`NAV_OBSERVACAO`) e na Linha do Tempo do paciente.
  - Em ações que mudam o paciente de tabela (`Realizada (sem registro no AGHU)` ou ao desfazê-la), mantém-se o encerramento automático por mudança de tabela, informando isso discretamente no modal.
- **Permanência nas Listas Principais fora da Janela AGHU para pacientes com observação vigente**:
  - Estender a lógica de resgate complementar no AGHU (já aplicada a ações pendentes em vermelho e reagendamento futuro em amarelo) para incluir também os pacientes das **Listas Principais** (de qualquer uma das 6 tabelas) que possuam **observação vigente** naquela tabela, mesmo quando a consulta EPO/APA for anterior à `janela_meses` selecionada.
  - Caso o paciente resgatado tenha tido um novo evento no AGHU que o realocou para outra tabela (mesmo anterior à janela), sua observação vigente é encerrada automaticamente e ele não é exibido fora da janela na nova tabela.
  - Garantir o enriquecimento clínico (exames pré-op, consultas pré-op e cirurgias pós-APA) para pacientes resgatados por observação vigente em `T2` e `T4`.
- **Atualização da dica informativa `(i)` da Janela AGHU e etiqueta `Fora da janela`**:
  - Atualizar o balão informativo `(i)` ao lado do seletor **Janela AGHU** e o tooltip da etiqueta `Fora da janela` na coluna Data da Consulta e Busca Global para informar expressamente que **pacientes nas Listas Principais com observação vigente** também permanecem visíveis independentemente da janela selecionada.

## Capabilities

### New Capabilities
- `jornada-observacao-vigente-fluxo-e-janela`: Controle explícito de manutenção ou encerramento da observação vigente durante classificações/ações na Jornada Pré-operatória e permanência nas Listas Principais fora da Janela AGHU para pacientes com observação vigente.

### Modified Capabilities
<!-- Nenhuma spec existente em openspec/specs/ tem requisito alterado -->

## Impact

- **Backend**: [navegacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/navegacao.py) — suporte ao campo opcional `encerrar_observacao_vigente: bool = False` nos endpoints de classificação/transição/check/desfazer (com registro no Histórico), e extensão do resgate complementar em `GET /api/navegacao/paineis` para incluir `pac_codigo` com observação `VIGENTE` em Listas Principais (com encerramento automático caso tenha havido realocação de tabela no AGHU).
- **Frontend**: [NavegacaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/NavegacaoLec.vue) — bloco de decisão **Manter vs. Encerrar observação vigente** nos 3 modais de confirmação (`modalConfirmacao`, `modalReagendamento`, `modalTransicaoDestino`) e atualização dos textos informativos do botão `(i)` da `Janela AGHU` e da etiqueta `Fora da janela`.
- **Banco SQLite / AGHU**: Sem alteração de schema SQLite; AGHU estritamente somente leitura.
