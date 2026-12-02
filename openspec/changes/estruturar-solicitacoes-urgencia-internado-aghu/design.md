# Design

## Context

Veja [proposal.md](./proposal.md) para a motivação e [spec.md](./specs/solicitacoes-urgencia-internado-aghu/spec.md) para os requisitos comportamentais.

O menu **Outras Solicitações** já possui:
- Tabela SQLite `outras_solicitacoes` ([src/models/outra_solicitacao.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/models/outra_solicitacao.py)) com coluna extensível `dados_json` + colunas resumidas (`prontuario`, `nome_paciente`, `especialidade`, `procedimento`) utilizadas em listagens, alertas e no menu **Histórico**.
- Router dedicado ([src/routers/outras_solicitacoes.py](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/src/routers/outras_solicitacoes.py)) restrito a `ADMIN`, com acesso somente leitura ao PostgreSQL do AGHU (`get_aghu_db_session`) e fluxo completo de criação, edição enquanto pendente, aprovação, rejeição, solicitação de exclusão pós-aprovação e registro no `Historico`.
- View dedicada para Urgência e Internado ([frontend/src/views/OutrasSolicitacoesInclusao.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/OutrasSolicitacoesInclusao.vue)), compartilhando o mesmo padrão visual e operacional já refinado em [frontend/src/views/SubstituicaoLec.vue](file:///c:/Users/daniel.barioni/Comunica%C3%A7%C3%A3o%20Cir%C3%BArgica/frontend/src/views/SubstituicaoLec.vue).

A inspeção direta do HTML da tela do HC-UFPE (`AGHUx 10.65.150` — `/blococirurgico/agendaProcedimentos.xhtml`) combinada à inspeção do esquema PostgreSQL do AGHU confirmou:
1. A tela é composta por **4 accordions** (`Cirurgia`, `Procedimentos Cirúrgicos`, `Profissionais`, `Anestesias`) + `panelIntegracoes` que libera ações complementares **após clicar em Gravar** (com destaque prático no HC-UFPE para **Solicitações Especiais** em `agh.mbc_solicitacao_esp_exec_cirgs` / `agh.mbc_necessidade_cirurgicas`, usada em >740 cirurgias/mês).
2. Todas as opções selecionáveis residem em tabelas ativas do PostgreSQL do AGHU e podem ser consultadas em tempo real em modo somente leitura.
3. Os textos das interrogações (`?`) residem nos arquivos JSF/resource bundles do servidor web Java do AGHUx (não no PostgreSQL) e foram extraídos literalmente da versão `10.65.150` em produção no HC-UFPE.

## Goals / Non-Goals

**Goals:**
- Servir 100% das opções de seleção e autocomplete dinamicamente a partir do PostgreSQL do AGHU (sem listas hardcoded de unidades, salas, especialidades, procedimentos, profissionais, anestesias, convênios/planos, leitos, CIDs ou necessidades especiais).
- Preservar fielmente os campos obrigatórios (`*` vermelho), opcionais, comportamentos dependentes (Unidade → Sala/Profissionais; Especialidade → Procedimentos; Caráter Eletiva → Mutirão; Convênio/Plano ↔ Códigos; Paciente → Leito ativo) e os 16 textos literais de ajuda `?` do AGHUx.
- Evitar migrações destrutivas no SQLite, armazenando o documento completo estruturado em `outras_solicitacoes.dados_json` e preenchendo as colunas-resumo (`prontuario`, `nome_paciente`, `especialidade`, `procedimento`) automaticamente a partir do procedimento principal.
- Manter tempo de carregamento rápido na tela: 1 único endpoint agrega os catálogos leves na abertura da página, enquanto buscas grandes (procedimentos por especialidade, profissionais por unidade, leitos, CIDs e pesquisa fonética de paciente) ocorrem sob demanda com filtros parametrizados e `LIMIT`.

**Non-Goals:**
- Escrever ou inserir registros diretamente no banco do AGHU (`POSTGRES_DSN` permanece estritamente somente leitura).
- Implementar o modal "Disponibilidade de Horário" de salas do AGHU ou reservar sala em tempo real.
- Alterar o escopo de permissões (permanece restrito a `ADMIN` até definição posterior da equipe).
- Alterar a tela ou regras de **Substituição LEC** ou do menu **Solicitações LEC**.

## Decisions

### 1. Catálogos dinâmicos AGHU (Endpoints em `src/routers/outras_solicitacoes.py`)
Todos os endpoints abaixo exigem autenticação + `_verificar_permissao_outras_solicitacoes(user_info)` e usam consultas `SELECT` parametrizadas no `aghu_db`:

- **`GET /api/outras-solicitacoes/aghu/opcoes-agendamento`**:
  Carregado a cada abertura da página e ao iniciar nova solicitação (garantindo opções sempre atualizadas). Retorna em 1 requisição:
  - `unidades_cirurgicas`: `agh.mbc_sala_cirurgicas s JOIN agh.agh_unidades_funcionais u ON s.unf_seq = u.seq WHERE s.situacao = 'A'` agrupado por `(u.seq, u.sigla, u.descricao)`.
  - `especialidades`: `SELECT DISTINCT e.seq, e.sigla, e.nome_especialidade FROM agh.mbc_especialidade_proc_cirgs epc JOIN agh.agh_especialidades e ON e.seq = epc.esp_seq WHERE epc.situacao = 'A' AND e.ind_situacao = 'A' ORDER BY e.sigla`.
  - `convenios_planos`: `agh.fat_conv_saude_planos p JOIN agh.fat_convenios_saude c ON c.codigo = p.cnv_codigo WHERE p.ind_situacao = 'A' AND c.ind_situacao = 'A' ORDER BY p.cnv_codigo, p.seq`.
  - `tipos_anestesia`: `agh.mbc_tipo_anestesias WHERE situacao = 'A' ORDER BY descricao` (com `seq`, `descricao`, `ind_ness_anest`).
  - `necessidades_cirurgicas`: `agh.mbc_necessidade_cirurgicas WHERE situacao = 'A' ORDER BY descricao` (com `seq`, `descricao`, `ind_exige_desc_solic`).
  - `projetos_pesquisa`: `agh.ael_projeto_pesquisas WHERE situacao IN ('01', '1', 'A', 'APROVADO') ORDER BY nome` (retorna vazio caso não haja projetos ativos, sem erro).
  - `tooltips_aghu`: dicionário centralizado (`TOOLTIPS_AGHU_AGENDA`) com os 16 textos literais extraídos do AGHUx `10.65.150`.
  - *Alternativa considerada*: fazer 6 chamadas separadas ao abrir a página. Rejeitada para reduzir latência percebida e manter os tooltips centralizados no backend.

- **`GET /api/outras-solicitacoes/aghu/salas?unf_seq={int}`**:
  Retorna salas ativas (`seqp`, `nome`) de `agh.mbc_sala_cirurgicas WHERE unf_seq = :unf_seq AND situacao = 'A' ORDER BY seqp`.

- **`GET /api/outras-solicitacoes/aghu/procedimentos?esp_seq={int}&q={str}`**:
  Retorna procedimentos cirúrgicos/PDT ativos vinculados à especialidade (`mbc_especialidade_proc_cirgs epc JOIN mbc_procedimento_cirurgicos pci ON pci.seq = epc.pci_seq WHERE epc.esp_seq = :esp_seq AND epc.situacao = 'A' AND pci.ind_situacao = 'A'`), filtrando por código ou descrição (`ILIKE`, `LIMIT 60`).
  Formata no backend os metadados espelhados na tabela do AGHU:
  - `contaminacao`: mapa `L -> Limpa`, `P -> Potencialmente Contaminada`, `C -> Contaminada`, `I -> Infectada`;
  - `regime_sus`: mapa `A -> Ambulatório`, `I -> Internação`, `H -> Hospital-Dia`, `9 -> Internação até 72h`;
  - `tempo_minimo_hhmm` e `tempo_minimo_minutos`: conversão do inteiro `HHMM` (`pci.tempo_minimo`, ex.: `203` → `"02:03"` / `123` min);
  - `ind_lado_cirurgia`: `'S'` ou `'N'`.

- **`GET /api/outras-solicitacoes/aghu/profissionais?unf_seq={int}&q={str}`**:
  Consulta `agh.mbc_prof_atua_unid_cirgs p` (`p.unf_seq = :unf_seq AND p.situacao = 'A'`) com `rap_servidores`, `rap_pessoas_fisicas`, `LATERAL` em `rap_qualificacoes` + `rap_tipos_qualificacao` + `rap_conselhos_profissionais` para trazer `ser_matricula`, `ser_vin_codigo`, `nome`, `funcao_sigla`, `funcao_descricao` (mapa oficial AGHU: `MPF`, `MCO`, `MRE`, `ANP`, `ANC`, `ANR`, `ENF`, `TEF`, `CIR`, `INS`, `MAX`, `OPF`, `ORE`), `conselho` e `nro_reg_conselho`. `LIMIT 60`.

- **`GET /api/outras-solicitacoes/aghu/cids?q={str}`**:
  Consulta `agh.agh_cids WHERE ind_situacao = 'A'` por `codigo` ou `descricao` (`LIMIT 40`).

- **`GET /api/outras-solicitacoes/aghu/leitos?q={str}`**:
  Consulta `agh.ain_leitos l JOIN agh.agh_unidades_funcionais u ON u.seq = l.unf_seq WHERE l.ind_situacao = 'A'` por `l.lto_id` ou `u.descricao` (`LIMIT 40`).

- **`GET /api/outras-solicitacoes/aghu/pacientes/pesquisar?q={str}`** + aprimoramento de **`GET /api/outras-solicitacoes/aghu/paciente/{prontuario}`** (suportando `?por_codigo=true` opcional):
  - Pesquisa por nome (`Pesquisa Fonética`) com `ILIKE` normalizado em `aip_pacientes.nome` / `nome_social` (`LIMIT 25`).
  - Ao buscar paciente específico (por prontuário ou código), além de `pac_codigo`, `prontuario`, `nome`, `possui_nome_social`, `dt_nascimento` e `nome_mae`, consulta a internação ativa mais recente em `agh.ain_internacoes` (`WHERE pac_codigo = :pac_codigo AND ind_paciente_internado = 'S' ORDER BY dthr_internacao DESC LIMIT 1`) para retornar `internado_ativo`, `leito_atual` (`lto_lto_id`) e `unidade_internacao`.

### 2. Estrutura de persistência em `outras_solicitacoes.dados_json`
Sem alterar o schema SQLite (`outras_solicitacoes`), o JSON salvo para `URGENCIA` e `INTERNADO` terá versão explícita (`schema_versao: 2`):
```json
{
  "schema_versao": 2,
  "paciente": {
    "prontuario": "12345678",
    "pac_codigo": 987654,
    "nome": "...",
    "possui_nome_social": false,
    "dt_nascimento": "1980-05-10",
    "nome_mae": "...",
    "leito": "0504A",
    "internado_ativo": true,
    "unidade_internacao": "ENFERMARIA..."
  },
  "cirurgia": {
    "unidade_cirurgica_seq": 28,
    "unidade_cirurgica_sigla": "BC",
    "unidade_cirurgica_nome": "BLOCO CIRURGICO",
    "especialidade_seq": 2262,
    "especialidade_sigla": "CCA",
    "especialidade_nome": "CIRURGIA CARDIACA",
    "data_cirurgia": "2026-12-03",
    "hora_inicio": "14:00",
    "tempo_previsto": "02:00",
    "sala_seqp": 3,
    "sala_nome": "SALA 3",
    "projeto_pesquisa_seq": null,
    "projeto_pesquisa_nome": "",
    "convenio_codigo": 1,
    "plano_seq": 1,
    "convenio_plano_descricao": "1/1 — SUS / INTERNAÇÃO",
    "origem_paciente": "I",
    "origem_paciente_label": "Internação",
    "carater_atendimento": "URG",
    "carater_atendimento_label": "Urgência",
    "mutirao": null
  },
  "procedimentos": [
    {
      "principal": true,
      "especialidade_seq": 2262,
      "especialidade_sigla": "CCA",
      "especialidade_nome": "CIRURGIA CARDIACA",
      "pci_seq": 327,
      "descricao": "LAPAROTOMIA EXPLORADORA",
      "lado": "N",
      "lado_label": "Não se aplica",
      "contaminacao": "Potencialmente Contaminada",
      "regime_sus": "Internação",
      "tempo_minimo_hhmm": "01:30",
      "tempo_minimo_min": 90,
      "quantidade": 1,
      "cid_seq": 7431,
      "cid_codigo": "K35.8",
      "cid_descricao": "APENDICITE AGUDA"
    }
  ],
  "profissionais": [
    {
      "responsavel": true,
      "ser_matricula": 1371142,
      "ser_vin_codigo": 4,
      "nome": "ADRIANO CARNEIRO DA COSTA",
      "funcao_sigla": "MPF",
      "funcao_descricao": "Médico Professor",
      "conselho": "CRM",
      "nro_reg_conselho": "15.275"
    }
  ],
  "anestesias": [
    {
      "tan_seq": 2,
      "descricao": "GERAL",
      "necessita_anestesista": false
    }
  ],
  "solicitacoes_especiais": [
    {
      "nci_seq": 6,
      "necessidade_descricao": "UTI",
      "exige_descricao": false,
      "descricao_complementar": ""
    }
  ],
  "observacoes": ""
}
```
Os campos de topo do registro SQLite são derivados automaticamente no backend:
- `especialidade`: `cirurgia.especialidade_sigla — cirurgia.especialidade_nome`;
- `procedimento`: `#<pci_seq> — <descricao>` do procedimento marcado como `principal` (acrescentando `+N secundário(s)` quando houver múltiplos).

### 3. Validações de integridade no Backend (`POST` / `PUT`)
Para `categoria in ("URGENCIA", "INTERNADO")` com payload `schema_versao == 2`:
- Validar `carater_atendimento`:
  - `URGENCIA` → somente `URG` (`Urgência`) ou `EMG` (`Emergência`), e forçar `mutirao = None`;
  - `INTERNADO` → somente `ELT` (`Eletiva`), permitindo `mutirao in (None, True, False)`.
- Validar obrigatoriedade de todos os campos marcados com `*` vermelho no AGHU:
  - `unidade_cirurgica_seq`, `especialidade_seq`, `data_cirurgia`, `hora_inicio`, `tempo_previsto`, `convenio_codigo` + `plano_seq`, `origem_paciente in ("A", "I")`, `carater_atendimento`, `paciente.prontuario` + `paciente.nome`.
- Validar que `procedimentos` tenha ao menos 1 item com `principal == True` e `quantidade >= 1`.
- Validar que `profissionais` tenha ao menos 1 item com `responsavel == True`.
- Para cada item em `solicitacoes_especiais`, se `exige_descricao == True`, exigir `descricao_complementar` preenchida.

### 4. UX dos Formulários, Tooltips `?` e Acompanhamento (`OutrasSolicitacoesInclusao.vue`)
- **Componente/helper de Tooltip `?`**: pequeno badge circular `?` ao lado de cada label que tem interrogação no AGHUx; ao passar o mouse ou clicar (acessível em desktop/touch), exibe um popover legível com o texto literal oficial do AGHUx.
- **Autocompletes dinâmicos com busca**: campos com muitos itens (`Unidade Cirúrgica`, `Especialidade`, `Procedimento Cirúrgico`, `CID`, `Profissional`, `Leito`) usarão busca reativa com debounce e dropdown filtrável (evitando selects pesados com milhares de `<option>`).
- **Modal de Pesquisa Fonética**: botão **Pesquisa Fonética** ao lado de `Prontuário` / `Código` (igual ao AGHU), abrindo modal limpo para pesquisar por nome no AGHU e selecionar o paciente em 1 clique.
- **Modal de Alerta de Tempo Mínimo**: se `Tempo Previsto < maior Tempo Mínimo` dos procedimentos adicionados, exibe modal de confirmação ("O tempo previsto informado é inferior ao tempo mínimo do procedimento no AGHU. Deseja prosseguir mesmo assim?"), espelhando `modalValidacaoTempoMinimo` do AGHUx.
- **Seção de Acompanhamento (idêntica a `SubstituicaoLec.vue`)**:
  - Mantém exatamente as subseções **Solicitações Pendentes** e **Solicitações Concluídas**, busca, badges de status/caráter, edição enquanto pendente (hidratando todos os 5 blocos no formulário, inclusive recarregando salas/procedimentos/profissionais dependentes), **Aprovar**, **Rejeitar** (justificativa obrigatória) e **Solicitar Exclusão** (somente para aprovadas).
  - Acrescenta botão **Ver Detalhes** (modal completo e imprimível/copiável) exibindo todos os 5 blocos estruturados para a equipe lançar rapidamente no AGHU, com fallback limpo caso existam solicitações antigas (`schema_versao` ausente).

### 5. Ação `Formulário Cirurgias / PDT` e Sincronização via Código-Fonte HTML (Exclusivo `ADMIN`)
- **Persistência**: Armazenada na tabela existente `navegacao_config` (`id = "aghu_agenda_form_schema"`) em formato JSON, contendo: `campos` (mapa `box_id -> { label, obrigatorio, tooltip }`), `opcoes_fixas` (`origem_paciente`, `carater_atendimento`, `lado`), `campos_conhecidos` (lista de `box_id`), `atualizado_em`, `usuario_atualizacao` e `origem`. Se o registro não existir, o backend usa o padrão embutido `DEFAULT_AGHU_AGENDA_SCHEMA` (extraído da versão `10.65.150`).
- **Retorno integrado**: `GET /api/outras-solicitacoes/aghu/opcoes-agendamento` devolve `formulario_schema` (com `tooltips_aghu`, `obrigatorios_aghu`, `opcoes_fixas`, `atualizado_em`, `usuario_atualizacao`, `usando_padrao`), de modo que o formulário e as validações do backend sempre respeitem dinamicamente a última sincronização aplicada pelo `ADMIN`!
- **Endpoints exclusivos `ADMIN`** (checagem explícita `_verificar_somente_admin(user_info)` — independente de futuras liberações do menu *Outras Solicitações* para outras equipes!):
  - `POST /api/outras-solicitacoes/aghu/formulario/analisar-html` (recebe `UploadFile` ou texto HTML até 5 MB; faz unwrap de `view-source:` quando presente, extrai `aghu-boxinput`, `aghu-asterisco`, `ui-tooltip` e `<select>` de `origemPaciente`/`caraterAtendimentoItens`/`inputIdLateralidade`, e devolve o diff estruturado + o `schema_extraido`).
  - `POST /api/outras-solicitacoes/aghu/formulario/aplicar-html` (salva `schema_extraido` em `navegacao_config` sob `id = "aghu_agenda_form_schema"` e registra evento de auditoria).
  - `POST /api/outras-solicitacoes/aghu/formulario/restaurar-padrao` (remove o override em `navegacao_config`, voltando ao padrão `10.65.150`).
- **UI no canto superior direito**: botão **`Formulário Cirurgias / PDT`** ao lado de `Atualizar Lista`. Fluxo do modal em 2 passos: (1) pergunta *"O formulário não está representando corretamente o menu Cirurgias / PDT > Agendar Cirurgias / PDT Eletivas e Não Previstas?"* (`Não` / `Sim`); (2) ao clicar `Sim`, se `!isAdmin` mostra a mensagem *"Solicite ao ADMIN o upload do código-fonte da página"* + explicação de como o ADMIN faz; se `isAdmin` mostra a mesma explicação + dropzone/upload do arquivo `.html` + visualização do diff + botão **Aplicar Atualizações ao Formulário** + **Restaurar Padrão**.

## Risks / Trade-offs

- **[Textos das interrogações `?` não estão no banco PostgreSQL do AGHU]** → Centralizados em constante dedicada `TOOLTIPS_AGHU_AGENDA` no backend (extraídos literalmente do AGHUx `10.65.150` do HC-UFPE) e servidos via API `/aghu/opcoes-agendamento`, facilitando manutenção futura em um único local caso o AGHU seja atualizado.
- **[Consultas frequentes de autocomplete ao PostgreSQL do AGHU]** → Todas as buscas textuais (`procedimentos`, `profissionais`, `cids`, `leitos`, `pacientes`) usam `debounce` (300ms) no frontend, índices/filtros restritivos (`situacao = 'A'`, `unf_seq`, `esp_seq`) e `LIMIT` (25–60 registros), garantindo baixíssimo impacto no banco do AGHU.
- **[Solicitações antigas salvas no formato provisório anterior]** → O frontend e o backend tratarão com fallback gracioso registros cujo `dados_json` não tenha `schema_versao == 2`, mantendo visualização e ações funcionando sem quebra.
- **[Diferença entre "Gravar" em 2 etapas no AGHU vs envio único no Comunicação Cirúrgica]** → No AGHUx, `Solicitações Especiais` e `Anotações` aparecem no `panelIntegracoes` apenas após clicar em `Gravar`; no Comunicação Cirúrgica, como a equipe receberá o pedido pronto para transcrever, incluir a 5ª seção opcional diretamente na solicitação evita idas e vindas entre o solicitante e a equipe do bloco cirúrgico.
