<template>
  <div class="space-y-6">
    <!-- Cabeçalho da Página -->
    <div class="bg-white p-4 rounded-xl border border-gray-200 shadow-xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
      <div>
        <div class="flex items-center space-x-2 flex-wrap gap-y-1">
          <h1 class="text-xl font-bold text-gray-800">
            Solicitações de Inclusão — {{ tituloCategoria }}
          </h1>
          <span
            class="px-2.5 py-0.5 text-xs font-bold rounded-full border"
            :class="categoria === 'URGENCIA'
              ? 'bg-rose-100 text-rose-800 border-rose-200'
              : 'bg-sky-100 text-sky-800 border-sky-200'"
          >
            {{ categoria === 'URGENCIA' ? 'Urgência / Emergência' : 'Internado (Eletiva)' }}
          </span>
        </div>
        <p class="text-xs text-gray-500 mt-1">
          Formulário estruturado conforme o AGHU (<strong>Cirurgias / PDT &gt; Agendar Cirurgias / PDT Eletivas e Não Previstas</strong>), com opções consultadas em tempo real no AGHU.
        </p>
      </div>

      <!-- Ações do Canto Superior Direito -->
      <div class="flex flex-wrap items-center gap-2 self-start lg:self-auto">
        <button
          type="button"
          @click="abrirModalFormularioAghu"
          class="inline-flex items-center space-x-1.5 px-3 py-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-800 font-semibold text-xs rounded-lg border border-indigo-200 transition cursor-pointer"
          title="Verificar ou atualizar a estrutura deste formulário em relação à tela do AGHU"
        >
          <span>📋</span>
          <span>Formulário Cirurgias / PDT</span>
        </button>

        <button
          type="button"
          @click="recarregarTudo"
          :disabled="loading || carregandoOpcoes"
          class="inline-flex items-center space-x-1.5 px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs rounded-lg border border-slate-200 transition cursor-pointer"
          title="Recarrega as solicitações pendentes/concluídas e atualiza as opções do AGHU (sem apagar o que você digitou no formulário)"
        >
          <span>{{ loading || carregandoOpcoes ? '⏳' : '🔄' }}</span>
          <span>Atualizar Lista</span>
        </button>
      </div>
    </div>

    <!-- SEÇÃO 1: Nova Solicitação de Inclusão (Urgência ou Internado) -->
    <Card>
      <div class="space-y-5">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
          <div>
            <h2 class="text-base font-bold text-gray-800">
              {{ editandoId
                ? `✏️ Editando Solicitação Pendente #${editandoId} (${tituloCategoria})`
                : `Nova Solicitação de Inclusão de ${tituloCategoria}` }}
            </h2>
            <p class="text-xs text-gray-500 mt-0.5">
              Campos marcados com <span class="text-red-600 font-bold">*</span> são obrigatórios no AGHU. Passe o mouse ou clique em <span class="inline-flex items-center justify-center w-4 h-4 rounded-full bg-sky-100 text-sky-800 border border-sky-300 text-[10px] font-extrabold">?</span> para ver a descrição oficial do AGHU.
            </p>
          </div>
          <div class="flex items-center gap-2 flex-wrap">
            <span v-if="consultadoEm" class="text-[11px] font-mono text-slate-500 bg-slate-50 border border-slate-200 px-2 py-1 rounded-md">
              AGHU atualizado: {{ consultadoEm }}
            </span>
            <button
              v-if="!editandoId"
              type="button"
              @click="limparFormulario"
              class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-300 text-xs font-semibold cursor-pointer transition"
              title="Limpa todos os campos preenchidos nos blocos deste formulário"
            >
              🧹 Limpar formulário
            </button>
            <button
              v-if="editandoId"
              type="button"
              @click="cancelarEdicao"
              class="px-3 py-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-300 text-xs font-bold cursor-pointer"
            >
              ✕ Cancelar Edição
            </button>
          </div>
        </div>

        <!-- Banner de Continuidade de Substituição LEC -->
        <div
          v-if="!editandoId && vinculoSubstituicao.id"
          class="p-3.5 rounded-xl bg-purple-50 border-2 border-purple-300 text-xs text-purple-950 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 shadow-2xs"
        >
          <div class="flex items-start space-x-2.5">
            <span class="text-base leading-none">🔗</span>
            <div class="space-y-0.5">
              <div class="font-extrabold text-sm text-purple-900">
                Continuidade da Substituição LEC #{{ vinculoSubstituicao.id }}
              </div>
              <p class="leading-relaxed">
                Complete e envie esta <strong>Solicitação de {{ tituloCategoria }}</strong> para o paciente substituto
                <strong v-if="vinculoSubstituicao.prontuario" class="font-mono">#{{ vinculoSubstituicao.prontuario }}</strong>.
                Ao concluir, o sistema manterá alerta pendente ativo nos dois submenus (<strong>Substituição LEC</strong> e <strong>{{ tituloCategoria }}</strong>).
              </p>
            </div>
          </div>
          <button
            type="button"
            @click="desvincularSubstituicao"
            class="px-2.5 py-1 rounded-lg bg-white hover:bg-purple-100 text-purple-900 border border-purple-300 text-[11px] font-bold cursor-pointer self-start sm:self-center shrink-0"
            title="Remove o vínculo com esta Substituição LEC caso queira fazer uma solicitação avulsa"
          >
            ✕ Desvincular
          </button>
        </div>

        <div v-if="carregandoOpcoes && unidadesCirurgicas.length === 0" class="flex justify-center py-8">
          <LoadingIndicator />
        </div>

        <form v-else @submit.prevent="tentarEnviarSolicitacao" class="space-y-5">
          <!-- ==================== BLOCO 1: CIRURGIA ==================== -->
          <div class="p-4 rounded-xl bg-slate-50/80 border border-slate-200 space-y-4">
            <div class="flex items-center justify-between flex-wrap gap-2 border-b border-slate-200 pb-2">
              <div class="flex items-center space-x-2">
                <span class="px-2 py-0.5 rounded bg-indigo-700 text-white text-[10px] font-extrabold uppercase">1</span>
                <h3 class="text-sm font-bold text-slate-900">Cirurgia</h3>
              </div>
              <span class="text-[11px] text-slate-500">Dados principais do agendamento no AGHU</span>
            </div>

            <!-- Linha 1: Unidade Cirúrgica + Especialidade -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div class="form-group">
                <label class="form-label font-semibold text-xs">
                  Unidade Cirúrgica
                  <span v-if="isObrig('unidadeCirurgica')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('unidadeCirurgica')" />
                </label>
                <select
                  v-model="cirurgia.unidade_cirurgica_seq"
                  @change="onChangeUnidadeCirurgica"
                  :required="isObrig('unidadeCirurgica')"
                  class="form-control text-xs bg-white"
                >
                  <option :value="null">Selecione a unidade cirúrgica...</option>
                  <option v-for="u in unidadesCirurgicas" :key="u.unf_seq" :value="u.unf_seq">
                    {{ u.sigla ? `${u.sigla} — ` : '' }}{{ u.descricao }} ({{ u.salas_ativas }} sala{{ u.salas_ativas === 1 ? '' : 's' }})
                  </option>
                </select>
              </div>

              <div class="form-group relative">
                <label class="form-label font-semibold text-xs">
                  Especialidade
                  <span v-if="isObrig('especialidade')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('especialidade')" />
                </label>
                <div class="relative">
                  <input
                    v-model="espCirurgiaTexto"
                    type="text"
                    placeholder="Digite a sigla ou nome da especialidade..."
                    :required="isObrig('especialidade')"
                    @focus="abrirDropdownEspCirurgia($event)"
                    @input="onInputEspCirurgia"
                    @keydown.enter.prevent="selecionarPrimeiraEspCirurgia"
                    @blur="fecharDropdownComDelay('espCirurgia')"
                    autocomplete="off"
                    class="form-control text-xs bg-white pr-12"
                    :class="cirurgia.especialidade_seq ? 'border-emerald-400' : (espCirurgiaTexto && !dropdownEspCirurgiaAberto ? 'border-amber-400' : '')"
                  />
                  <button
                    v-if="espCirurgiaTexto"
                    type="button"
                    @mousedown.prevent="limparEspecialidadeCirurgia"
                    class="absolute inset-y-0 right-6 flex items-center px-1 text-gray-400 hover:text-gray-700 cursor-pointer"
                    title="Limpar especialidade"
                  >
                    ✕
                  </button>
                  <span class="pointer-events-none absolute inset-y-0 right-2 flex items-center text-[10px] text-gray-400">
                    {{ cirurgia.especialidade_seq ? '✓' : '▾' }}
                  </span>
                </div>
                <p v-if="espCirurgiaTexto && !cirurgia.especialidade_seq && !dropdownEspCirurgiaAberto" class="text-[10.5px] text-amber-700 mt-0.5">
                  Selecione uma especialidade da lista oficial do AGHU.
                </p>
                <div
                  v-if="dropdownEspCirurgiaAberto"
                  class="absolute left-0 right-0 mt-1 max-h-60 overflow-y-auto bg-white border border-gray-300 rounded-lg shadow-xl z-30 divide-y divide-gray-100 text-xs"
                >
                  <div class="sticky top-0 bg-slate-50 px-2.5 py-1 text-[10px] font-semibold text-slate-500 border-b border-slate-200 flex items-center justify-between">
                    <span>
                      {{ especialidadesCirurgiaFiltradas.length }} de {{ especialidades.length }} especialidades ativas (AGHU)
                    </span>
                    <span>Digite sigla ou nome</span>
                  </div>
                  <div v-if="especialidadesCirurgiaFiltradas.length === 0" class="p-2.5 text-center text-gray-400 italic">
                    Nenhuma especialidade encontrada para "{{ espCirurgiaTexto }}".
                  </div>
                  <button
                    v-else
                    v-for="e in especialidadesCirurgiaFiltradas"
                    :key="e.esp_seq"
                    type="button"
                    @mousedown.prevent="selecionarEspecialidadeCirurgia(e)"
                    class="w-full text-left px-2.5 py-1.5 hover:bg-indigo-50 cursor-pointer flex items-center justify-between gap-2"
                    :class="cirurgia.especialidade_seq === e.esp_seq ? 'bg-indigo-50/80 font-bold' : ''"
                  >
                    <span class="truncate">
                      <span class="font-mono font-bold text-indigo-900 mr-1.5">{{ e.sigla }}</span>
                      <span class="text-gray-800">{{ e.nome }}</span>
                    </span>
                  </button>
                </div>
              </div>
            </div>

            <!-- Linha 2: Data Cirurgia + Hora Início + Tempo Previsto + Sala Cirúrgica -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-3">
              <div class="lg:col-span-3 form-group">
                <label class="form-label font-semibold text-xs">
                  Data Cirurgia
                  <span v-if="isObrig('dataAgendamento')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('dataAgendamento')" />
                </label>
                <input
                  v-model="cirurgia.data_cirurgia"
                  type="date"
                  :required="isObrig('dataAgendamento')"
                  class="form-control text-xs bg-white"
                />
              </div>

              <div class="lg:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">
                  Hora Início
                  <span v-if="isObrig('horaControle')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('horaControle')" />
                </label>
                <input
                  v-model="cirurgia.hora_inicio"
                  type="time"
                  :required="isObrig('horaControle')"
                  class="form-control text-xs bg-white"
                />
              </div>

              <div class="lg:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">
                  Tempo Previsto
                  <span v-if="isObrig('tempoPrevisto')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('tempoPrevisto')" />
                </label>
                <input
                  v-model="cirurgia.tempo_previsto"
                  type="text"
                  maxlength="5"
                  placeholder="HH:mm (ex.: 01:30)"
                  :required="isObrig('tempoPrevisto')"
                  @input="formatarInputDuracao"
                  class="form-control text-xs bg-white font-mono"
                />
              </div>

              <div class="lg:col-span-5 form-group">
                <label class="form-label font-semibold text-xs">
                  Sala Cirúrgica
                  <span v-if="isObrig('salaCirurgica')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('salaCirurgica')" />
                </label>
                <select
                  v-model="cirurgia.sala_seqp"
                  :disabled="!cirurgia.unidade_cirurgica_seq || carregandoSalas"
                  :required="isObrig('salaCirurgica')"
                  class="form-control text-xs"
                  :class="!cirurgia.unidade_cirurgica_seq ? 'bg-slate-100 text-gray-400 cursor-not-allowed' : 'bg-white'"
                >
                  <option :value="null">
                    {{ !cirurgia.unidade_cirurgica_seq
                      ? 'Selecione primeiro a Unidade Cirúrgica...'
                      : (carregandoSalas ? 'Carregando salas...' : 'Opcional — selecione a sala cirúrgica...') }}
                  </option>
                  <option v-for="s in salasUnidade" :key="s.seqp" :value="s.seqp">
                    {{ s.seqp }} — {{ s.nome }}
                  </option>
                </select>
              </div>
            </div>

            <!-- Linha 3: Projeto de Pesquisa (Opcional) -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div class="form-group">
                <label class="form-label font-semibold text-xs">
                  Projeto de Pesquisa
                  <span v-if="isObrig('projeto')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('projeto')" />
                </label>
                <select
                  v-model="cirurgia.projeto_pesquisa_seq"
                  :disabled="projetosPesquisa.length === 0"
                  class="form-control text-xs"
                  :class="projetosPesquisa.length === 0 ? 'bg-slate-100 text-gray-500 cursor-not-allowed' : 'bg-white'"
                >
                  <option :value="null">
                    {{ projetosPesquisa.length === 0 ? 'Nenhum projeto de pesquisa ativo no AGHU (opcional)' : 'Opcional — selecione um projeto de pesquisa...' }}
                  </option>
                  <option v-for="pr in projetosPesquisa" :key="pr.seq" :value="pr.seq">
                    {{ pr.numero ? `${pr.numero} — ` : '' }}{{ pr.nome }}
                  </option>
                </select>
              </div>
            </div>

            <!-- Linha 4: Código do Convênio + Código do Plano + Convênio/Plano* -->
            <div class="grid grid-cols-1 sm:grid-cols-12 gap-3">
              <div class="sm:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">
                  Código do Convênio
                  <span v-if="isObrig('codigoConvenio')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('codigoConvenio')" />
                </label>
                <input
                  v-model="codigoConvenioInput"
                  type="text"
                  maxlength="3"
                  placeholder="Ex.: 1"
                  @blur="sincronizarPorCodigosConvenio"
                  class="form-control text-xs bg-white font-mono"
                />
              </div>

              <div class="sm:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">
                  Código do Plano
                  <span v-if="isObrig('inputCodigoPlano')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('inputCodigoPlano')" />
                </label>
                <input
                  v-model="codigoPlanoInput"
                  type="text"
                  maxlength="2"
                  placeholder="Ex.: 1"
                  @blur="sincronizarPorCodigosConvenio"
                  class="form-control text-xs bg-white font-mono"
                />
              </div>

              <div class="sm:col-span-8 form-group">
                <label class="form-label font-semibold text-xs">
                  Convênio/Plano
                  <span v-if="isObrig('planoConvenio')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('planoConvenio')" />
                </label>
                <select
                  v-model="convenioPlanoChave"
                  @change="onChangeConvenioPlanoSelect"
                  :required="isObrig('planoConvenio')"
                  class="form-control text-xs bg-white"
                >
                  <option value="">Selecione o convênio/plano...</option>
                  <option
                    v-for="cp in conveniosPlanos"
                    :key="`${cp.cnv_codigo}:${cp.plano_seq}`"
                    :value="`${cp.cnv_codigo}:${cp.plano_seq}`"
                  >
                    {{ cp.label }}
                  </option>
                </select>
              </div>
            </div>

            <!-- Linha 5: Origem Paciente* + Caráter de Atendimento* + Mutirão + Agenda -->
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-3 items-end">
              <div class="lg:col-span-3 form-group">
                <label class="form-label font-semibold text-xs">
                  Origem Paciente
                  <span v-if="isObrig('origemPaciente')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('origemPaciente')" />
                </label>
                <select
                  v-model="cirurgia.origem_paciente"
                  :required="isObrig('origemPaciente')"
                  class="form-control text-xs bg-white"
                >
                  <option value="">Selecione...</option>
                  <option v-for="op in opcoesOrigem" :key="op.codigo" :value="op.codigo">
                    {{ op.label }}
                  </option>
                </select>
              </div>

              <div class="lg:col-span-4 form-group">
                <label class="form-label font-semibold text-xs">
                  Caráter de Atendimento
                  <span v-if="isObrig('caraterAtendimentoItens')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('caraterAtendimentoItens')" />
                </label>
                <select
                  v-model="cirurgia.carater_atendimento"
                  @change="onChangeCaraterAtendimento"
                  :required="isObrig('caraterAtendimentoItens')"
                  class="form-control text-xs bg-white font-semibold"
                >
                  <option v-if="opcoesCaraterPermitidas.length > 1" value="">Selecione...</option>
                  <option v-for="op in opcoesCaraterPermitidas" :key="op.codigo" :value="op.codigo">
                    {{ op.label }}
                  </option>
                </select>
              </div>

              <div class="lg:col-span-3 form-group">
                <label class="form-label font-semibold text-xs">
                  Mutirão
                  <span v-if="isObrig('opcaoMutirao')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('opcaoMutirao')" />
                </label>
                <div
                  class="flex items-center space-x-3 px-3 py-1.5 rounded-lg border text-xs h-[34px]"
                  :class="mutiraoHabilitado ? 'bg-white border-gray-300 text-gray-800' : 'bg-slate-100 border-slate-200 text-gray-400'"
                >
                  <label class="inline-flex items-center space-x-1.5" :class="mutiraoHabilitado ? 'cursor-pointer' : 'cursor-not-allowed'">
                    <input
                      type="radio"
                      name="opcaoMutirao"
                      :value="true"
                      v-model="cirurgia.mutirao"
                      :disabled="!mutiraoHabilitado"
                    />
                    <span>Sim</span>
                  </label>
                  <label class="inline-flex items-center space-x-1.5" :class="mutiraoHabilitado ? 'cursor-pointer' : 'cursor-not-allowed'">
                    <input
                      type="radio"
                      name="opcaoMutirao"
                      :value="false"
                      v-model="cirurgia.mutirao"
                      :disabled="!mutiraoHabilitado"
                    />
                    <span>Não</span>
                  </label>
                  <button
                    v-if="mutiraoHabilitado && cirurgia.mutirao !== null"
                    type="button"
                    @click="cirurgia.mutirao = null"
                    class="ml-auto text-[10px] text-gray-400 hover:text-gray-700 cursor-pointer"
                    title="Limpar seleção"
                  >
                    ✕
                  </button>
                </div>
              </div>

              <div class="lg:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">
                  Agenda
                  <AghuHelpTooltip :text="getTip('numeroAgenda')" />
                </label>
                <input
                  type="text"
                  disabled
                  readonly
                  value=""
                  placeholder="Gerado no AGHU"
                  class="form-control text-xs bg-slate-100 text-gray-500 cursor-not-allowed"
                />
              </div>
            </div>

            <!-- Linha 6: Leito + Pesquisa de Paciente (Prontuário* / Código / Pesquisa Fonética) -->
            <div class="pt-3 border-t border-slate-200 space-y-3">
              <div class="grid grid-cols-1 lg:grid-cols-12 gap-3 items-end">
                <!-- Leito (autocomplete AGHU com todos os leitos ativos) -->
                <div class="lg:col-span-3 form-group relative">
                  <label class="form-label font-semibold text-xs">
                    Leito
                    <span v-if="isObrig('leitoPac')" class="text-red-600">*</span>
                    <AghuHelpTooltip :text="getTip('leitoPac')" />
                  </label>
                  <div class="relative">
                    <input
                      v-model="paciente.leito"
                      type="text"
                      maxlength="14"
                      placeholder="Digite o leito ou unidade..."
                      @input="onInputLeito"
                      @focus="abrirDropdownLeitos($event)"
                      @keydown.enter.prevent="selecionarPrimeiroLeito"
                      @blur="fecharDropdownComDelay('leito')"
                      autocomplete="off"
                      class="form-control text-xs bg-white font-mono pr-10"
                    />
                    <button
                      v-if="paciente.leito"
                      type="button"
                      @mousedown.prevent="limparLeito"
                      class="absolute inset-y-0 right-5 flex items-center px-1 text-gray-400 hover:text-gray-700 cursor-pointer"
                      title="Limpar leito"
                    >
                      ✕
                    </button>
                    <span class="pointer-events-none absolute inset-y-0 right-2 flex items-center text-[10px] text-gray-400">▾</span>
                  </div>
                  <div
                    v-if="dropdownLeitoAberto"
                    class="absolute left-0 right-0 mt-1 max-h-60 overflow-y-auto bg-white border border-gray-300 rounded-lg shadow-xl z-30 divide-y divide-gray-100 text-xs"
                  >
                    <div class="sticky top-0 bg-slate-50 px-2.5 py-1 text-[10px] font-semibold text-slate-500 border-b border-slate-200">
                      {{ leitosFiltrados.length }} de {{ todosLeitos.length }} leitos ativos (AGHU)
                    </div>
                    <div v-if="carregandoLeitos" class="p-2.5 text-center text-gray-500">
                      Carregando leitos do AGHU...
                    </div>
                    <div v-else-if="leitosFiltrados.length === 0" class="p-2.5 text-center text-gray-400 italic">
                      Nenhum leito encontrado para "{{ paciente.leito }}".
                    </div>
                    <button
                      v-else
                      v-for="lt in leitosFiltrados"
                      :key="lt.lto_id"
                      type="button"
                      @mousedown.prevent="selecionarLeito(lt)"
                      class="w-full text-left px-2.5 py-1.5 hover:bg-indigo-50 cursor-pointer flex items-center justify-between gap-2"
                      :class="paciente.leito === lt.lto_id ? 'bg-indigo-50/80' : ''"
                    >
                      <span class="font-mono font-bold text-indigo-900 shrink-0">{{ lt.lto_id }}</span>
                      <span class="text-[10.5px] text-gray-500 truncate">{{ lt.unidade_sigla }} — {{ lt.unidade_descricao }}</span>
                    </button>
                  </div>
                </div>

                <!-- Prontuário* + Código + Botões Buscar AGHU e Pesquisa Fonética -->
                <div class="lg:col-span-9 form-group">
                  <label class="form-label font-semibold text-xs">
                    Prontuário / Código do Paciente
                    <span v-if="isObrig('pesqPaciente')" class="text-red-600">*</span>
                    <AghuHelpTooltip :text="getTip('pesqPaciente')" />
                  </label>
                  <div class="grid grid-cols-1 sm:grid-cols-12 gap-2">
                    <div class="sm:col-span-4">
                      <input
                        v-model="paciente.prontuario"
                        type="text"
                        maxlength="9"
                        placeholder="Prontuário..."
                        @input="onInputProntuario"
                        @keydown.enter.prevent="buscarPacienteAghu(false)"
                        @blur="onBlurProntuario"
                        class="form-control text-xs bg-white font-mono"
                      />
                    </div>
                    <div class="sm:col-span-3">
                      <input
                        v-model="pacienteCodigoInput"
                        type="text"
                        maxlength="9"
                        placeholder="Código (pac_codigo)..."
                        @input="onInputCodigoPaciente"
                        @keydown.enter.prevent="buscarPacienteAghu(true)"
                        @blur="onBlurCodigoPaciente"
                        class="form-control text-xs bg-white font-mono"
                      />
                    </div>
                    <div class="sm:col-span-5 flex items-center gap-2">
                      <Button
                        type="button"
                        variant="info"
                        @click="buscarPacienteAghu(!paciente.prontuario.trim() && !!pacienteCodigoInput.trim())"
                        :disabled="buscandoPaciente || (!paciente.prontuario.trim() && !pacienteCodigoInput.trim())"
                      >
                        {{ buscandoPaciente ? 'Buscando...' : 'Buscar AGHU' }}
                      </Button>
                      <button
                        type="button"
                        @click="abrirModalPesquisaFonetica"
                        class="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 text-xs font-semibold cursor-pointer transition whitespace-nowrap"
                      >
                        🔎 Pesquisa Fonética
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Dados Cadastrais do Paciente (somente leitura do AGHU) -->
              <div class="grid grid-cols-1 md:grid-cols-12 gap-3">
                <div class="md:col-span-5 form-group">
                  <label class="form-label font-semibold text-xs">
                    Nome do Paciente <span class="text-red-600">*</span>
                    <span v-if="paciente.possui_nome_social" class="ml-1 px-1.5 py-0.2 rounded text-[9.5px] font-bold bg-purple-100 text-purple-800 border border-purple-200">
                      Nome Social
                    </span>
                  </label>
                  <input
                    :value="paciente.nome"
                    type="text"
                    readonly
                    tabindex="-1"
                    placeholder="Preenchido automaticamente pelo AGHU..."
                    class="form-control text-xs bg-slate-100 text-gray-800 font-semibold cursor-not-allowed"
                  />
                </div>
                <div class="md:col-span-2 form-group">
                  <label class="form-label font-semibold text-xs">Data de Nascimento</label>
                  <input
                    :value="formatarData(paciente.dt_nascimento)"
                    type="text"
                    readonly
                    tabindex="-1"
                    placeholder="—"
                    class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                  />
                </div>
                <div class="md:col-span-5 form-group">
                  <label class="form-label font-semibold text-xs">Nome da Mãe</label>
                  <input
                    :value="paciente.nome_mae"
                    type="text"
                    readonly
                    tabindex="-1"
                    placeholder="—"
                    class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                  />
                </div>
              </div>

              <div v-if="paciente.internado_ativo" class="p-2.5 rounded-lg bg-sky-50 border border-sky-200 text-xs text-sky-900 flex items-center gap-2 flex-wrap">
                <span class="font-bold">🏥 Paciente com internação ativa no AGHU:</span>
                <span v-if="paciente.unidade_internacao">{{ paciente.unidade_internacao }}</span>
                <span v-if="paciente.leito" class="font-mono font-bold px-2 py-0.5 rounded bg-sky-100 border border-sky-300">
                  Leito {{ paciente.leito }}
                </span>
              </div>

              <div v-if="erroBuscaPaciente" class="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-900">
                ⚠️ {{ erroBuscaPaciente }}
              </div>
            </div>
          </div>

          <!-- ==================== BLOCO 2: PROCEDIMENTOS CIRÚRGICOS ==================== -->
          <div class="p-4 rounded-xl bg-white border border-slate-200 space-y-4">
            <div class="flex items-center justify-between flex-wrap gap-2 border-b border-slate-200 pb-2">
              <div class="flex items-center space-x-2">
                <span class="px-2 py-0.5 rounded bg-teal-700 text-white text-[10px] font-extrabold uppercase">2</span>
                <h3 class="text-sm font-bold text-slate-900">Procedimentos Cirúrgicos</h3>
              </div>
              <span class="text-[11px] text-slate-500">
                Adicione 1 ou mais procedimentos (ao menos 1 marcado como Principal)
              </span>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-12 gap-3 items-end">
              <!-- Especialidade do Procedimento (pesquisável com todas as especialidades ativas do AGHU) -->
              <div class="lg:col-span-3 form-group relative">
                <label class="form-label font-semibold text-xs">
                  Especialidade
                  <span v-if="isObrig('sbEspecialidadeProcedimento')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('sbEspecialidadeProcedimento')" />
                </label>
                <div class="relative">
                  <input
                    v-model="espProcTexto"
                    type="text"
                    placeholder="Digite a sigla ou nome..."
                    @focus="abrirDropdownEspProc($event)"
                    @input="onInputEspProc"
                    @keydown.enter.prevent="selecionarPrimeiraEspProc"
                    @blur="fecharDropdownComDelay('espProc')"
                    autocomplete="off"
                    class="form-control text-xs bg-white pr-12"
                    :class="procDraft.especialidade_seq ? 'border-teal-400' : ''"
                  />
                  <button
                    v-if="espProcTexto"
                    type="button"
                    @mousedown.prevent="limparEspecialidadeProc"
                    class="absolute inset-y-0 right-6 flex items-center px-1 text-gray-400 hover:text-gray-700 cursor-pointer"
                    title="Limpar especialidade do procedimento"
                  >
                    ✕
                  </button>
                  <span class="pointer-events-none absolute inset-y-0 right-2 flex items-center text-[10px] text-gray-400">
                    {{ procDraft.especialidade_seq ? '✓' : '▾' }}
                  </span>
                </div>
                <div
                  v-if="dropdownEspProcAberto"
                  class="absolute left-0 right-0 mt-1 max-h-60 overflow-y-auto bg-white border border-gray-300 rounded-lg shadow-xl z-30 divide-y divide-gray-100 text-xs"
                >
                  <div class="sticky top-0 bg-slate-50 px-2.5 py-1 text-[10px] font-semibold text-slate-500 border-b border-slate-200">
                    {{ especialidadesProcFiltradas.length }} de {{ especialidades.length }} especialidades ativas (AGHU)
                  </div>
                  <div v-if="especialidadesProcFiltradas.length === 0" class="p-2.5 text-center text-gray-400 italic">
                    Nenhuma especialidade encontrada para "{{ espProcTexto }}".
                  </div>
                  <button
                    v-else
                    v-for="e in especialidadesProcFiltradas"
                    :key="e.esp_seq"
                    type="button"
                    @mousedown.prevent="selecionarEspecialidadeProc(e)"
                    class="w-full text-left px-2.5 py-1.5 hover:bg-teal-50 cursor-pointer flex items-center justify-between gap-2"
                    :class="procDraft.especialidade_seq === e.esp_seq ? 'bg-teal-50/80 font-bold' : ''"
                  >
                    <span class="truncate">
                      <span class="font-mono font-bold text-teal-900 mr-1.5">{{ e.sigla }}</span>
                      <span class="text-gray-800">{{ e.nome }}</span>
                    </span>
                    <span
                      v-if="e.possui_procedimentos"
                      class="shrink-0 text-[9.5px] font-semibold px-1.5 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200"
                      title="Possui procedimentos cirúrgicos ativos vinculados no AGHU"
                    >
                      c/ proc.
                    </span>
                  </button>
                </div>
              </div>

              <!-- Procedimento Cirúrgico (autocomplete AGHU) -->
              <div class="lg:col-span-4 form-group relative">
                <label class="form-label font-semibold text-xs">
                  Procedimento Cirúrgico
                  <span v-if="isObrig('sbProcedimento')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('sbProcedimento')" />
                </label>
                <input
                  v-model="procBuscaTexto"
                  type="text"
                  :disabled="!procDraft.especialidade_seq"
                  :placeholder="!procDraft.especialidade_seq ? 'Selecione primeiro a especialidade...' : 'Digite código ou nome do procedimento...'"
                  @input="onInputBuscaProcedimento"
                  @focus="abrirDropdownProcedimentos"
                  @blur="fecharDropdownComDelay('proc')"
                  class="form-control text-xs"
                  :class="!procDraft.especialidade_seq ? 'bg-slate-100 text-gray-400 cursor-not-allowed' : 'bg-white'"
                />
                <div
                  v-if="dropdownProcAberto && procDraft.especialidade_seq"
                  class="absolute left-0 right-0 mt-1 max-h-60 overflow-y-auto bg-white border border-gray-300 rounded-lg shadow-xl z-30 divide-y divide-gray-100 text-xs"
                >
                  <div v-if="buscandoProcs" class="p-2.5 text-center text-gray-500">Consultando procedimentos no AGHU...</div>
                  <div v-else-if="procedimentosSugestoes.length === 0" class="p-2.5 text-center text-gray-500 space-y-1.5">
                    <div class="italic text-gray-400">Nenhum procedimento encontrado para esta especialidade no AGHU.</div>
                    <button
                      v-if="especialidadePaiProcSugerida"
                      type="button"
                      @mousedown.prevent="selecionarEspecialidadeProc(especialidadePaiProcSugerida)"
                      class="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-teal-50 hover:bg-teal-100 text-teal-800 border border-teal-200 font-semibold text-[11px] cursor-pointer"
                    >
                      ↳ Usar especialidade principal: {{ especialidadePaiProcSugerida.sigla }} — {{ especialidadePaiProcSugerida.nome }}
                    </button>
                  </div>
                  <button
                    v-else
                    v-for="p in procedimentosSugestoes"
                    :key="p.pci_seq"
                    type="button"
                    @mousedown.prevent="selecionarProcedimentoDraft(p)"
                    class="w-full text-left px-2.5 py-2 hover:bg-teal-50 cursor-pointer space-y-0.5"
                  >
                    <div class="font-bold text-gray-900 leading-tight">
                      <span class="font-mono text-teal-800 mr-1">#{{ p.pci_seq }}</span>
                      {{ p.descricao }}
                    </div>
                    <div class="text-[10px] text-gray-500 flex flex-wrap gap-2">
                      <span>Contam.: {{ p.contaminacao }}</span>
                      <span>Regime: {{ p.regime_sus }}</span>
                      <span v-if="p.tempo_minimo_hhmm">Tempo mín.: {{ p.tempo_minimo_hhmm }}</span>
                    </div>
                  </button>
                </div>
              </div>

              <!-- Principal -->
              <div class="lg:col-span-1 form-group">
                <label class="form-label font-semibold text-xs block text-center">
                  Principal
                </label>
                <div class="flex items-center justify-center h-[34px]">
                  <input
                    v-model="procDraft.principal"
                    type="checkbox"
                    class="h-4 w-4 text-teal-700 rounded cursor-pointer"
                  />
                </div>
              </div>

              <!-- Lado -->
              <div class="lg:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">
                  Lado
                  <span v-if="isObrig('inputIdLateralidade')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('inputIdLateralidade')" />
                </label>
                <select v-model="procDraft.lado" class="form-control text-xs bg-white">
                  <option value="">Selecione</option>
                  <option v-for="ld in opcoesLado" :key="ld.codigo" :value="ld.codigo">
                    {{ ld.label }}
                  </option>
                </select>
              </div>

              <!-- CID (autocomplete AGHU) -->
              <div class="lg:col-span-2 form-group relative">
                <label class="form-label font-semibold text-xs">
                  CID
                  <span v-if="isObrig('cidProcedCirurgico')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('cidProcedCirurgico')" />
                </label>
                <input
                  v-model="cidBuscaTexto"
                  type="text"
                  placeholder="Código ou nome..."
                  @input="onInputBuscaCid"
                  @focus="dropdownCidAberto = true"
                  @blur="fecharDropdownComDelay('cid')"
                  class="form-control text-xs bg-white"
                />
                <div
                  v-if="dropdownCidAberto && (buscandoCids || cidsSugestoes.length > 0)"
                  class="absolute right-0 w-72 mt-1 max-h-52 overflow-y-auto bg-white border border-gray-300 rounded-lg shadow-xl z-30 divide-y divide-gray-100 text-xs"
                >
                  <div v-if="buscandoCids" class="p-2 text-center text-gray-500">Buscando CIDs...</div>
                  <button
                    v-else
                    v-for="cid in cidsSugestoes"
                    :key="cid.seq"
                    type="button"
                    @mousedown.prevent="selecionarCidDraft(cid)"
                    class="w-full text-left px-2.5 py-1.5 hover:bg-indigo-50 cursor-pointer"
                  >
                    <span class="font-mono font-bold text-indigo-900 mr-1">{{ cid.codigo }}</span>
                    <span class="text-gray-700">{{ cid.descricao }}</span>
                  </button>
                </div>
              </div>
            </div>

            <div class="flex items-center justify-between flex-wrap gap-2">
              <div v-if="procDraft.selecionado" class="text-[11px] text-teal-800 bg-teal-50 border border-teal-200 px-2.5 py-1 rounded-md">
                Selecionado: <strong>#{{ procDraft.selecionado.pci_seq }} — {{ procDraft.selecionado.descricao }}</strong>
                <span v-if="procDraft.cid"> · CID: <strong>{{ procDraft.cid.codigo }}</strong></span>
              </div>
              <div v-else class="text-[11px] text-gray-400 italic">
                Selecione um procedimento na lista suspensa acima e clique em Adicionar.
              </div>
              <button
                type="button"
                @click="adicionarProcedimento"
                :disabled="!procDraft.selecionado"
                class="px-3.5 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 disabled:opacity-40 text-white text-xs font-bold cursor-pointer transition"
              >
                + Adicionar Procedimento
              </button>
            </div>

            <!-- Alerta de Tempo Previsto < Tempo Mínimo -->
            <div
              v-if="avisoTempoMinimo"
              class="p-2.5 rounded-lg bg-amber-50 border border-amber-300 text-xs text-amber-950 flex items-start space-x-2"
            >
              <span>⚠️</span>
              <span>{{ avisoTempoMinimo }}</span>
            </div>

            <!-- Tabela de Procedimentos Adicionados (colunas do AGHU) -->
            <div class="overflow-x-auto border border-slate-200 rounded-lg">
              <table class="w-full text-xs divide-y divide-slate-200">
                <thead class="bg-slate-100 text-slate-700">
                  <tr>
                    <th class="px-2 py-2 text-center font-bold">Principal</th>
                    <th class="px-2 py-2 text-center font-bold">Código</th>
                    <th class="px-2 py-2 text-center font-bold">Esp.</th>
                    <th class="px-2 py-2 text-left font-bold">Descrição</th>
                    <th class="px-2 py-2 text-left font-bold">Lado</th>
                    <th class="px-2 py-2 text-left font-bold">Contaminação</th>
                    <th class="px-2 py-2 text-left font-bold">Regime SUS</th>
                    <th class="px-2 py-2 text-center font-bold">Tempo Mín.</th>
                    <th class="px-2 py-2 text-center font-bold whitespace-nowrap">
                      Qtd. <span v-if="isObrig('qtdeOcurrProc')" class="text-red-600">*</span>
                      <AghuHelpTooltip :text="getTip('qtdeOcurrProc')" />
                    </th>
                    <th class="px-2 py-2 text-left font-bold">CID</th>
                    <th class="px-2 py-2 text-center font-bold">Ação</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 bg-white">
                  <tr v-if="procedimentosLista.length === 0">
                    <td colspan="11" class="px-3 py-4 text-center text-gray-400 italic">
                      Nenhum procedimento cirúrgico adicionado ainda.
                    </td>
                  </tr>
                  <tr v-for="(item, idx) in procedimentosLista" :key="`${item.pci_seq}-${item.especialidade_seq}-${idx}`" class="hover:bg-slate-50">
                    <td class="px-2 py-2 text-center">
                      <input
                        type="radio"
                        name="procPrincipalRadio"
                        :checked="item.principal"
                        @change="definirProcedimentoPrincipal(idx)"
                        class="h-4 w-4 text-teal-700 cursor-pointer"
                        title="Definir como procedimento principal"
                      />
                    </td>
                    <td class="px-2 py-2 text-center font-mono font-bold text-teal-900">#{{ item.pci_seq }}</td>
                    <td class="px-2 py-2 text-center font-mono font-bold text-slate-700">{{ item.especialidade_sigla }}</td>
                    <td class="px-2 py-2 font-semibold text-gray-900">{{ item.descricao }}</td>
                    <td class="px-2 py-2">
                      <select
                        v-model="item.lado"
                        @change="atualizarLabelLado(item)"
                        class="text-[11px] border border-gray-300 rounded px-1.5 py-0.5 bg-white"
                      >
                        <option value="">—</option>
                        <option v-for="ld in opcoesLado" :key="ld.codigo" :value="ld.codigo">{{ ld.label }}</option>
                      </select>
                    </td>
                    <td class="px-2 py-2 text-[11px] text-gray-700">{{ item.contaminacao || '—' }}</td>
                    <td class="px-2 py-2 text-[11px] text-gray-700">{{ item.regime_sus || '—' }}</td>
                    <td class="px-2 py-2 text-center font-mono text-[11px]">{{ item.tempo_minimo_hhmm || '—' }}</td>
                    <td class="px-2 py-2 text-center">
                      <input
                        v-model.number="item.quantidade"
                        type="number"
                        min="1"
                        max="99"
                        class="w-14 text-center border border-gray-300 rounded px-1 py-0.5 text-xs font-mono"
                      />
                    </td>
                    <td class="px-2 py-2 text-[11px]">
                      <span v-if="item.cid_codigo" class="font-mono font-bold text-indigo-800">{{ item.cid_codigo }}</span>
                      <span v-else class="text-gray-400">—</span>
                    </td>
                    <td class="px-2 py-2 text-center">
                      <button
                        type="button"
                        @click="removerProcedimento(idx)"
                        class="px-2 py-0.5 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-bold cursor-pointer"
                      >
                        Remover
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- ==================== BLOCO 3: PROFISSIONAIS ==================== -->
          <div class="p-4 rounded-xl bg-white border border-slate-200 space-y-4">
            <div class="flex items-center justify-between flex-wrap gap-2 border-b border-slate-200 pb-2">
              <div class="flex items-center space-x-2">
                <span class="px-2 py-0.5 rounded bg-blue-700 text-white text-[10px] font-extrabold uppercase">3</span>
                <h3 class="text-sm font-bold text-slate-900">Profissionais</h3>
              </div>
              <span class="text-[11px] text-slate-500">
                Profissionais ativos na Unidade Cirúrgica selecionada (exige 1 Responsável)
              </span>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-12 gap-3 items-end">
              <div class="lg:col-span-9 form-group relative">
                <label class="form-label font-semibold text-xs">
                  Profissional
                  <span v-if="isObrig('sbProfissional')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('sbProfissional')" />
                </label>
                <input
                  v-model="profBuscaTexto"
                  type="text"
                  :disabled="!cirurgia.unidade_cirurgica_seq"
                  :placeholder="!cirurgia.unidade_cirurgica_seq ? 'Selecione primeiro a Unidade Cirúrgica no Bloco 1...' : 'Digite o nome, função (ex.: MPF, ANP) ou número do conselho...'"
                  @input="onInputBuscaProfissional"
                  @focus="abrirDropdownProfissionais"
                  @blur="fecharDropdownComDelay('prof')"
                  class="form-control text-xs"
                  :class="!cirurgia.unidade_cirurgica_seq ? 'bg-slate-100 text-gray-400 cursor-not-allowed' : 'bg-white'"
                />
                <div
                  v-if="dropdownProfAberto && cirurgia.unidade_cirurgica_seq"
                  class="absolute left-0 right-0 mt-1 max-h-60 overflow-y-auto bg-white border border-gray-300 rounded-lg shadow-xl z-30 divide-y divide-gray-100 text-xs"
                >
                  <div v-if="buscandoProfs" class="p-2.5 text-center text-gray-500">Consultando profissionais da unidade no AGHU...</div>
                  <div v-else-if="profissionaisSugestoes.length === 0" class="p-2.5 text-center text-gray-400 italic">Nenhum profissional encontrado nesta unidade cirúrgica.</div>
                  <button
                    v-else
                    v-for="pf in profissionaisSugestoes"
                    :key="`${pf.ser_matricula}-${pf.ser_vin_codigo}-${pf.funcao_sigla}`"
                    type="button"
                    @mousedown.prevent="selecionarProfissional(pf)"
                    class="w-full text-left px-3 py-2 hover:bg-blue-50 cursor-pointer flex items-center justify-between gap-2"
                  >
                    <div>
                      <div class="font-bold text-gray-900">{{ pf.nome }}</div>
                      <div class="text-[10.5px] text-gray-500">
                        <span class="font-mono font-bold text-blue-800">{{ pf.funcao_sigla }}</span> — {{ pf.funcao_descricao }}
                      </div>
                    </div>
                    <span v-if="pf.conselho || pf.nro_reg_conselho" class="font-mono text-[10.5px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 shrink-0">
                      {{ pf.conselho }} {{ pf.nro_reg_conselho }}
                    </span>
                  </button>
                </div>
              </div>
              <div class="lg:col-span-3 text-[11px] text-gray-500 pb-1.5">
                Clique sobre um profissional na lista para adicioná-lo à equipe.
              </div>
            </div>

            <!-- Tabela de Profissionais Adicionados (colunas do AGHU) -->
            <div class="overflow-x-auto border border-slate-200 rounded-lg">
              <table class="w-full text-xs divide-y divide-slate-200">
                <thead class="bg-slate-100 text-slate-700">
                  <tr>
                    <th class="px-2 py-2 text-center font-bold">Responsável</th>
                    <th class="px-2 py-2 text-center font-bold">Sigla</th>
                    <th class="px-2 py-2 text-left font-bold">Função</th>
                    <th class="px-2 py-2 text-left font-bold">Profissional</th>
                    <th class="px-2 py-2 text-center font-bold">Conselho</th>
                    <th class="px-2 py-2 text-center font-bold">Nro. Reg</th>
                    <th class="px-2 py-2 text-center font-bold">Ação</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 bg-white">
                  <tr v-if="profissionaisLista.length === 0">
                    <td colspan="7" class="px-3 py-4 text-center text-gray-400 italic">
                      Nenhum profissional adicionado ainda.
                    </td>
                  </tr>
                  <tr v-for="(pf, idx) in profissionaisLista" :key="`${pf.ser_matricula}-${pf.ser_vin_codigo}-${pf.funcao_sigla}`" class="hover:bg-slate-50">
                    <td class="px-2 py-2 text-center">
                      <input
                        type="radio"
                        name="profResponsavelRadio"
                        :checked="pf.responsavel"
                        @change="definirProfissionalResponsavel(idx)"
                        class="h-4 w-4 text-blue-700 cursor-pointer"
                        title="Marcar como profissional responsável"
                      />
                    </td>
                    <td class="px-2 py-2 text-center font-mono font-bold text-blue-800">{{ pf.funcao_sigla }}</td>
                    <td class="px-2 py-2 text-gray-700">{{ pf.funcao_descricao }}</td>
                    <td class="px-2 py-2 font-semibold text-gray-900">{{ pf.nome }}</td>
                    <td class="px-2 py-2 text-center font-mono">{{ pf.conselho || '—' }}</td>
                    <td class="px-2 py-2 text-center font-mono">{{ pf.nro_reg_conselho || '—' }}</td>
                    <td class="px-2 py-2 text-center">
                      <button
                        type="button"
                        @click="removerProfissional(idx)"
                        class="px-2 py-0.5 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-bold cursor-pointer"
                      >
                        Remover
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- ==================== BLOCO 4: ANESTESIAS (OPCIONAL) ==================== -->
          <div class="p-4 rounded-xl bg-white border border-slate-200 space-y-4">
            <div class="flex items-center justify-between flex-wrap gap-2 border-b border-slate-200 pb-2">
              <div class="flex items-center space-x-2">
                <span class="px-2 py-0.5 rounded bg-purple-700 text-white text-[10px] font-extrabold uppercase">4</span>
                <h3 class="text-sm font-bold text-slate-900">Anestesias</h3>
                <span class="text-[10.5px] px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-semibold">Opcional</span>
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-12 gap-3 items-end">
              <div class="sm:col-span-9 form-group">
                <label class="form-label font-semibold text-xs">
                  Anestesia
                  <span v-if="isObrig('sbAnestesia')" class="text-red-600">*</span>
                  <AghuHelpTooltip :text="getTip('sbAnestesia')" />
                </label>
                <select v-model="anestesiaSelecionadaSeq" class="form-control text-xs bg-white">
                  <option :value="null">Selecione o tipo de anestesia...</option>
                  <option v-for="an in tiposAnestesia" :key="an.tan_seq" :value="an.tan_seq">
                    #{{ an.tan_seq }} — {{ an.descricao }}
                  </option>
                </select>
              </div>
              <div class="sm:col-span-3">
                <button
                  type="button"
                  @click="adicionarAnestesia"
                  :disabled="!anestesiaSelecionadaSeq"
                  class="w-full px-3 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-700 disabled:opacity-40 text-white text-xs font-bold cursor-pointer transition"
                >
                  + Adicionar Anestesia
                </button>
              </div>
            </div>

            <div class="overflow-x-auto border border-slate-200 rounded-lg">
              <table class="w-full text-xs divide-y divide-slate-200">
                <thead class="bg-slate-100 text-slate-700">
                  <tr>
                    <th class="px-2 py-2 text-center font-bold w-24">Código</th>
                    <th class="px-2 py-2 text-left font-bold">Anestesia</th>
                    <th class="px-2 py-2 text-center font-bold w-40">Necessita Anestesista</th>
                    <th class="px-2 py-2 text-center font-bold w-24">Ação</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 bg-white">
                  <tr v-if="anestesiasLista.length === 0">
                    <td colspan="4" class="px-3 py-3 text-center text-gray-400 italic">
                      Nenhuma anestesia adicionada (opcional).
                    </td>
                  </tr>
                  <tr v-for="(an, idx) in anestesiasLista" :key="an.tan_seq" class="hover:bg-slate-50">
                    <td class="px-2 py-2 text-center font-mono font-bold text-purple-900">#{{ an.tan_seq }}</td>
                    <td class="px-2 py-2 font-semibold text-gray-900">{{ an.descricao }}</td>
                    <td class="px-2 py-2 text-center">
                      <span
                        class="px-2 py-0.5 rounded-full text-[10.5px] font-bold"
                        :class="an.necessita_anestesista ? 'bg-amber-100 text-amber-900' : 'bg-slate-100 text-slate-600'"
                      >
                        {{ an.necessita_anestesista ? 'Sim' : 'Não' }}
                      </span>
                    </td>
                    <td class="px-2 py-2 text-center">
                      <button
                        type="button"
                        @click="anestesiasLista.splice(idx, 1)"
                        class="px-2 py-0.5 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-bold cursor-pointer"
                      >
                        Remover
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- ==================== BLOCO 5: SOLICITAÇÕES ESPECIAIS E OBSERVAÇÕES (OPCIONAL · PÓS-GRAVAR AGHU) ==================== -->
          <div class="p-4 rounded-xl bg-amber-50/40 border border-amber-200 space-y-4">
            <div class="flex items-center justify-between flex-wrap gap-2 border-b border-amber-200 pb-2">
              <div class="flex items-center space-x-2">
                <span class="px-2 py-0.5 rounded bg-amber-600 text-white text-[10px] font-extrabold uppercase">5</span>
                <h3 class="text-sm font-bold text-amber-950">Solicitações Especiais e Observações</h3>
                <span class="text-[10.5px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 border border-amber-300 font-semibold">Opcional · Pós-Gravar no AGHU</span>
              </div>
            </div>
            <p class="text-[11px] text-amber-900/90">
              No AGHU, itens como <strong>OPME, Instrumentais CME, Descartáveis Farmácia, UTI, Arco Cirúrgico, Torre de Vídeo e Hemocomponentes</strong> são lançados em <em>Solicitações Especiais</em> após gravar a cirurgia. Se desejar, informe-os aqui para que a equipe já inclua tudo no AGHU.
            </p>

            <div class="grid grid-cols-1 lg:grid-cols-12 gap-3 items-end">
              <div class="lg:col-span-5 form-group">
                <label class="form-label font-semibold text-xs">Necessidade / Solicitação Especial</label>
                <select v-model="solEspDraftSeq" class="form-control text-xs bg-white">
                  <option :value="null">Selecione uma necessidade cirúrgica...</option>
                  <option v-for="nc in necessidadesCirurgicas" :key="nc.nci_seq" :value="nc.nci_seq">
                    {{ nc.descricao }}{{ nc.exige_descricao ? ' (exige descrição)' : '' }}
                  </option>
                </select>
              </div>
              <div class="lg:col-span-5 form-group">
                <label class="form-label font-semibold text-xs">
                  Descrição Complementar
                  <span v-if="necessidadeDraftSelecionada?.exige_descricao" class="text-red-600">*</span>
                </label>
                <input
                  v-model="solEspDraftDesc"
                  type="text"
                  :placeholder="necessidadeDraftSelecionada?.exige_descricao ? 'Obrigatório detalhar material, quantidade ou especificação...' : 'Detalhe opcional...'"
                  class="form-control text-xs bg-white"
                />
              </div>
              <div class="lg:col-span-2">
                <button
                  type="button"
                  @click="adicionarSolicitacaoEspecial"
                  :disabled="!solEspDraftSeq"
                  class="w-full px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-700 disabled:opacity-40 text-white text-xs font-bold cursor-pointer transition"
                >
                  + Adicionar
                </button>
              </div>
            </div>

            <div v-if="solicitacoesEspeciaisLista.length > 0" class="space-y-1.5">
              <div
                v-for="(se, idx) in solicitacoesEspeciaisLista"
                :key="`${se.nci_seq}-${idx}`"
                class="px-3 py-2 rounded-lg bg-white border border-amber-200 flex items-center justify-between gap-2 text-xs"
              >
                <div>
                  <span class="font-bold text-amber-950">{{ se.necessidade_descricao }}</span>
                  <span v-if="se.descricao_complementar" class="text-gray-700 ml-2">— {{ se.descricao_complementar }}</span>
                </div>
                <button
                  type="button"
                  @click="solicitacoesEspeciaisLista.splice(idx, 1)"
                  class="px-2 py-0.5 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-bold cursor-pointer shrink-0"
                >
                  Remover
                </button>
              </div>
            </div>

            <div class="form-group">
              <label class="form-label font-semibold text-xs">Observações / Anotações Adicionais (Opcional)</label>
              <textarea
                v-model="observacoes"
                rows="2"
                placeholder="Informações complementares úteis para o agendamento pela equipe no AGHU..."
                class="form-control text-xs bg-white"
              />
            </div>
          </div>

          <!-- Botões finais do formulário -->
          <div class="flex items-center justify-end space-x-2 pt-3 border-t border-gray-100">
            <Button v-if="!editandoId" type="button" variant="secondary" @click="limparFormulario" :disabled="enviando">
              🧹 Limpar formulário
            </Button>
            <Button v-if="editandoId" type="button" variant="secondary" @click="cancelarEdicao">
              Cancelar Edição
            </Button>
            <Button type="submit" variant="primary" :disabled="enviando">
              {{ enviando
                ? 'Salvando...'
                : (editandoId ? 'Salvar Alterações da Solicitação' : `Enviar Solicitação de Inclusão (${tituloCategoria})`) }}
            </Button>
          </div>
        </form>
      </div>
    </Card>

    <!-- SEÇÃO 2: Acompanhamento das Solicitações de Inclusão (Padrão Substituição LEC) -->
    <Card>
      <div class="space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
          <div>
            <h2 class="text-base font-bold text-gray-800">
              Acompanhamento das Solicitações de Inclusão de {{ tituloCategoria }}
            </h2>
            <p class="text-xs text-gray-500 mt-0.5">
              Solicitações pendentes podem ser visualizadas, editadas, aprovadas ou rejeitadas. Solicitações aprovadas podem ter exclusão solicitada (gerando alerta).
            </p>
          </div>
          <div class="w-full sm:w-80">
            <input
              v-model="filtroBusca"
              type="text"
              placeholder="Filtrar por prontuário, paciente, procedimento ou unidade..."
              class="form-control text-xs py-1.5"
            />
          </div>
        </div>

        <!-- Subseções: Solicitações Pendentes vs Solicitações Concluídas -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <button
            type="button"
            @click="subAbaAtiva = 'PENDENTES'"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between"
            :class="subAbaAtiva === 'PENDENTES'
              ? 'bg-amber-600 border-amber-600 text-white shadow-xs'
              : 'bg-amber-50/60 border-amber-200 hover:bg-amber-100/60 text-amber-950'"
          >
            <div>
              <div class="text-xs font-extrabold">🔔 Solicitações Pendentes</div>
              <div class="text-[10.5px] mt-0.5" :class="subAbaAtiva === 'PENDENTES' ? 'text-amber-100' : 'text-amber-800/80'">
                Aguardando aprovação/rejeição · Inclusões pendentes podem ser editadas
              </div>
            </div>
            <span
              class="px-2.5 py-0.5 rounded-full text-sm font-extrabold font-mono"
              :class="subAbaAtiva === 'PENDENTES' ? 'bg-white text-amber-700' : 'bg-red-600 text-white'"
            >
              {{ pendentesFiltradas.length }}
            </span>
          </button>

          <button
            type="button"
            @click="subAbaAtiva = 'CONCLUIDAS'"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between"
            :class="subAbaAtiva === 'CONCLUIDAS'
              ? 'bg-slate-800 border-slate-800 text-white shadow-xs'
              : 'bg-slate-50 border-slate-200 hover:bg-slate-100 text-slate-800'"
          >
            <div>
              <div class="text-xs font-extrabold">✅ Solicitações Concluídas</div>
              <div class="text-[10.5px] mt-0.5" :class="subAbaAtiva === 'CONCLUIDAS' ? 'text-slate-300' : 'text-slate-500'">
                Aprovadas e Rejeitadas · Exclusão disponível apenas para aprovadas
              </div>
            </div>
            <span
              class="px-2.5 py-0.5 rounded-lg text-sm font-extrabold font-mono"
              :class="subAbaAtiva === 'CONCLUIDAS' ? 'bg-white/20 text-white' : 'bg-white border border-slate-300 text-slate-800'"
            >
              {{ concluidasFiltradas.length }}
            </span>
          </button>
        </div>

        <div v-if="loading" class="flex justify-center py-10">
          <LoadingIndicator />
        </div>

        <div v-else-if="listaExibida.length === 0" class="text-center py-10 text-gray-500 text-xs">
          Nenhuma solicitação {{ subAbaAtiva === 'PENDENTES' ? 'pendente' : 'concluída' }} encontrada para {{ tituloCategoria }}.
        </div>

        <div v-else class="space-y-3">
          <div
            v-for="item in listaExibida"
            :key="item.id"
            class="p-4 rounded-xl border transition space-y-2.5"
            :class="item.acao === 'EXCLUSAO'
              ? 'bg-rose-50/50 border-rose-200'
              : (item.status === 'PENDENTE'
                  ? 'bg-white border-amber-200 shadow-2xs'
                  : (item.status === 'APROVADA' ? 'bg-emerald-50/30 border-emerald-200' : 'bg-slate-50 border-slate-200'))"
          >
            <div class="flex flex-col lg:flex-row lg:items-start justify-between gap-3">
              <div class="space-y-2 flex-1 min-w-0">
                <!-- Badges do Card -->
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="font-mono text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                    #{{ item.id }}
                  </span>
                  <span
                    class="px-2 py-0.5 rounded-full text-[10.5px] font-extrabold uppercase border"
                    :class="item.acao === 'EXCLUSAO'
                      ? 'bg-rose-100 text-rose-800 border-rose-300'
                      : 'bg-indigo-100 text-indigo-800 border-indigo-200'"
                  >
                    {{ item.acao === 'EXCLUSAO' ? 'Solicitação de Exclusão' : `Inclusão (${tituloCategoria})` }}
                  </span>
                  <span
                    v-if="item.dados?.cirurgia?.carater_atendimento_label"
                    class="px-2 py-0.5 rounded-full text-[10.5px] font-extrabold uppercase border"
                    :class="item.dados.cirurgia.carater_atendimento === 'EMG'
                      ? 'bg-red-100 text-red-900 border-red-300'
                      : (item.dados.cirurgia.carater_atendimento === 'URG'
                          ? 'bg-orange-100 text-orange-900 border-orange-300'
                          : 'bg-sky-100 text-sky-900 border-sky-300')"
                  >
                    {{ item.dados.cirurgia.carater_atendimento_label }}
                  </span>
                  <span
                    class="px-2 py-0.5 rounded-full text-[10.5px] font-extrabold uppercase border"
                    :class="getStatusBadgeClass(item.status)"
                  >
                    {{ item.status }}
                  </span>
                  <span v-if="item.dados?.substituicao_origem_id" class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-purple-100 text-purple-900 border border-purple-300">
                    🔗 Ref. Substituição LEC #{{ item.dados.substituicao_origem_id }}
                  </span>
                  <span v-if="item.solicitacao_origem_id" class="text-[11px] font-mono text-rose-700 font-semibold">
                    Ref. Aprovada #{{ item.solicitacao_origem_id }}
                  </span>
                  <span v-if="item.tem_exclusao_pendente" class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-900 border border-amber-300">
                    ⏳ Exclusão pendente de análise
                  </span>
                  <span v-if="item.tem_exclusao_aprovada" class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-900 border border-rose-300">
                    🗑️ Excluída após aprovação
                  </span>
                </div>

                <!-- Paciente -->
                <div class="flex items-center gap-2 flex-wrap text-sm">
                  <span class="font-mono font-bold text-indigo-900 bg-indigo-50 px-2 py-0.5 rounded text-xs">
                    #{{ item.prontuario }}
                  </span>
                  <span class="font-bold text-gray-900">{{ item.nome_paciente }}</span>
                  <span v-if="obterCampoPacienteItem(item, 'dt_nascimento')" class="text-xs text-gray-500">
                    (Nasc.: {{ formatarData(obterCampoPacienteItem(item, 'dt_nascimento')) }})
                  </span>
                  <span v-if="obterCampoPacienteItem(item, 'nome_mae')" class="text-xs text-gray-500">
                    · Mãe: {{ obterCampoPacienteItem(item, 'nome_mae') }}
                  </span>
                  <span v-if="item.dados?.paciente?.leito" class="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-sky-50 text-sky-900 border border-sky-200">
                    Leito {{ item.dados.paciente.leito }}
                  </span>
                </div>

                <!-- Resumo Estruturado (Schema v2 AGHUx) -->
                <div v-if="item.dados?.schema_versao === 2" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-xs text-gray-700 bg-slate-50/80 p-3 rounded-lg border border-slate-200">
                  <div>
                    <strong>Unidade / Sala:</strong>
                    {{ item.dados.cirurgia?.unidade_cirurgica_nome || '—' }}
                    <span v-if="item.dados.cirurgia?.sala_nome"> ({{ item.dados.cirurgia.sala_nome }})</span>
                  </div>
                  <div>
                    <strong>Data / Hora / Tempo:</strong>
                    {{ formatarData(item.dados.cirurgia?.data_cirurgia) }} às {{ item.dados.cirurgia?.hora_inicio || '—' }}
                    <span v-if="item.dados.cirurgia?.tempo_previsto" class="font-mono"> (Prev.: {{ item.dados.cirurgia.tempo_previsto }})</span>
                  </div>
                  <div>
                    <strong>Origem / Convênio:</strong>
                    {{ item.dados.cirurgia?.origem_paciente_label || '—' }} · {{ item.dados.cirurgia?.convenio_plano_descricao || '—' }}
                  </div>
                  <div>
                    <strong>Especialidade:</strong> {{ item.especialidade || '—' }}
                  </div>
                  <div class="sm:col-span-2">
                    <strong>Procedimento Principal:</strong> {{ item.procedimento || '—' }}
                  </div>
                  <div>
                    <strong>Prof. Responsável:</strong> {{ obterProfissionalResponsavelResumo(item) }}
                  </div>
                  <div>
                    <strong>Anestesias:</strong>
                    {{ (item.dados.anestesias || []).length > 0
                      ? item.dados.anestesias.map((a: any) => a.descricao).join(', ')
                      : 'Não informada' }}
                  </div>
                  <div>
                    <strong>Solic. Especiais:</strong>
                    {{ (item.dados.solicitacoes_especiais || []).length > 0
                      ? `${item.dados.solicitacoes_especiais.length} item(ns)`
                      : 'Nenhuma' }}
                  </div>
                  <div v-if="item.dados?.observacoes" class="sm:col-span-2 lg:col-span-3 pt-1 border-t border-slate-200">
                    <strong>Observações:</strong> {{ item.dados.observacoes }}
                  </div>
                </div>

                <!-- Fallback para registros legados (v1) -->
                <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2 text-xs text-gray-700 pt-1">
                  <div><strong>Especialidade:</strong> {{ item.especialidade || '—' }}</div>
                  <div class="sm:col-span-2"><strong>Procedimento:</strong> {{ item.procedimento || '—' }}</div>
                  <div v-if="item.dados?.medico_responsavel"><strong>Profissional:</strong> {{ item.dados.medico_responsavel }}</div>
                  <div v-if="item.dados?.lateralidade"><strong>Lateralidade:</strong> {{ item.dados.lateralidade }}</div>
                  <div v-if="item.dados?.observacoes" class="sm:col-span-3">
                    <strong>Observações:</strong> {{ item.dados.observacoes }}
                  </div>
                </div>

                <div v-if="item.dados?.motivo_exclusao" class="text-xs text-rose-800 bg-rose-100/70 px-2.5 py-1.5 rounded-lg border border-rose-200">
                  <strong>Motivo da Solicitação de Exclusão:</strong> {{ item.dados.motivo_exclusao }}
                </div>

                <div class="text-[11px] text-gray-500 pt-0.5 flex flex-wrap gap-x-4 gap-y-1">
                  <span>Solicitado em <strong>{{ formatarDataHora(item.data_criacao) }}</strong> por <strong>{{ item.usuario_solicitante }}</strong> ({{ item.perfil_solicitante }})</span>
                  <span v-if="item.data_atualizacao">· Editado em {{ formatarDataHora(item.data_atualizacao) }}</span>
                  <span v-if="item.data_resposta">
                    · {{ item.status === 'APROVADA' ? 'Aprovada' : 'Rejeitada' }} em <strong>{{ formatarDataHora(item.data_resposta) }}</strong> por <strong>{{ item.usuario_resposta }}</strong>
                  </span>
                </div>
                <div v-if="item.justificativa_resposta" class="text-xs bg-slate-100 px-2.5 py-1.5 rounded-lg border border-slate-200 text-slate-800">
                  <strong>Justificativa da Equipe:</strong> {{ item.justificativa_resposta }}
                </div>
              </div>

              <!-- Ações do Card -->
              <div class="flex flex-wrap lg:flex-col gap-1.5 shrink-0">
                <button
                  type="button"
                  @click="abrirModalDetalhes(item)"
                  class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 border border-slate-300 text-xs font-bold cursor-pointer transition"
                >
                  👁️ Ver Detalhes
                </button>

                <template v-if="item.status === 'PENDENTE'">
                  <button
                    v-if="item.acao !== 'EXCLUSAO'"
                    type="button"
                    @click="iniciarEdicao(item)"
                    class="px-3 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-800 border border-indigo-200 text-xs font-bold cursor-pointer transition"
                  >
                    ✏️ Editar
                  </button>
                  <button
                    type="button"
                    @click="abrirModalResposta(item, 'APROVAR')"
                    class="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold cursor-pointer transition"
                  >
                    ✅ {{ item.acao === 'EXCLUSAO' ? 'Aprovar Exclusão' : 'Aprovar' }}
                  </button>
                  <button
                    type="button"
                    @click="abrirModalResposta(item, 'REJEITAR')"
                    class="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold cursor-pointer transition"
                  >
                    ✕ {{ item.acao === 'EXCLUSAO' ? 'Rejeitar Exclusão' : 'Rejeitar' }}
                  </button>
                </template>

                <template v-else-if="item.pode_solicitar_exclusao">
                  <button
                    type="button"
                    @click="abrirModalExclusao(item)"
                    class="px-3 py-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-800 border border-rose-300 text-xs font-bold cursor-pointer transition"
                    title="Gera alerta pendente de exclusão para esta solicitação aprovada"
                  >
                    🗑️ Solicitar Exclusão
                  </button>
                </template>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>

    <!-- ==================== MODAL: FORMULÁRIO CIRURGIAS / PDT (SINCRONIZAÇÃO HTML AGHU) ==================== -->
    <div v-if="modalFormularioAghu.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-2xl w-full p-6 space-y-4 border border-gray-200 max-h-[90vh] overflow-y-auto">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <div>
            <h3 class="text-base font-bold text-gray-900">📋 Formulário Cirurgias / PDT</h3>
            <p class="text-[11px] text-gray-500 mt-0.5">
              Referência ativa: <strong>{{ formularioSchema.versao_referencia }}</strong>
              <span v-if="formularioSchema.atualizado_em"> · Sincronizado em {{ formatarDataHora(formularioSchema.atualizado_em) }} ({{ formularioSchema.usuario_atualizacao }})</span>
            </p>
          </div>
          <button type="button" @click="fecharModalFormularioAghu" class="text-gray-400 hover:text-gray-600 font-bold cursor-pointer">✕</button>
        </div>

        <!-- ETAPA 1: Pergunta inicial -->
        <div v-if="modalFormularioAghu.etapa === 'PERGUNTA'" class="space-y-4">
          <div class="p-4 rounded-xl bg-indigo-50 border border-indigo-200 text-sm text-indigo-950 font-semibold leading-relaxed">
            O formulário não está representando corretamente o menu <strong>Cirurgias / PDT &gt; Agendar Cirurgias / PDT Eletivas e Não Previstas</strong>?
          </div>
          <div class="flex justify-end space-x-2 pt-2">
            <Button type="button" variant="secondary" @click="fecharModalFormularioAghu">
              Não, está representando corretamente
            </Button>
            <Button type="button" variant="primary" @click="modalFormularioAghu.etapa = 'ORIENTACAO'">
              Sim, há divergência
            </Button>
          </div>
        </div>

        <!-- ETAPA 2: Se respondeu SIM -->
        <div v-else class="space-y-4 text-xs text-gray-700">
          <!-- Visão NÃO-ADMIN -->
          <template v-if="!isPerfilAdminAtivo">
            <div class="p-4 rounded-xl bg-amber-50 border border-amber-300 text-amber-950 space-y-2">
              <div class="text-sm font-extrabold">⚠️ Solicite ao ADMIN o upload do código-fonte da página</div>
              <p class="leading-relaxed">
                Apenas usuários com perfil <strong>ADMIN</strong> podem realizar o upload do código-fonte da tela do AGHU para atualizar a estrutura de obrigatoriedades (<code>*</code>), descrições (<code>?</code>) e opções fixas deste formulário.
              </p>
            </div>

            <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
              <div class="font-bold text-slate-900">Como o usuário ADMIN deve realizar esse upload:</div>
              <ol class="list-decimal list-inside space-y-1.5 text-slate-700 leading-relaxed">
                <li>No AGHU, acessar o menu <strong>Cirurgias / PDT &gt; Agendar Cirurgias / PDT Eletivas e Não Previstas</strong>.</li>
                <li>Clicar com o <strong>botão direito</strong> em qualquer espaço vazio <strong>dentro do formulário</strong> (ex.: ao lado de <em>Caráter de Atendimento</em>) e escolher <strong>"Exibir código-fonte do frame"</strong>.</li>
                <li>Na nova aba aberta, pressionar <strong>Ctrl + S</strong> e salvar o arquivo <code>.html</code>.</li>
                <li>Acessar esta página no Comunicação Cirúrgica com o perfil <strong>ADMIN</strong>, clicar em <strong>Formulário Cirurgias / PDT</strong> → <strong>Sim</strong> e enviar o arquivo salvo.</li>
              </ol>
            </div>

            <div class="flex justify-end pt-2 border-t border-gray-100">
              <Button type="button" variant="secondary" @click="fecharModalFormularioAghu">Fechar</Button>
            </div>
          </template>

          <!-- Visão ADMIN -->
          <template v-else>
            <div class="p-3.5 rounded-xl bg-indigo-50/70 border border-indigo-200 space-y-2">
              <div class="font-bold text-indigo-950">Passo a passo para obter e enviar o código-fonte do AGHU (Perfil ADMIN):</div>
              <ol class="list-decimal list-inside space-y-1 text-indigo-900 leading-relaxed">
                <li>No AGHU, abra <strong>Cirurgias / PDT &gt; Agendar Cirurgias / PDT Eletivas e Não Previstas</strong>.</li>
                <li>Clique com o <strong>botão direito</strong> em um espaço vazio <strong>dentro do formulário</strong> (ex.: ao lado de <em>Caráter de Atendimento</em>) e escolha <strong>"Exibir código-fonte do frame"</strong>.</li>
                <li>Na nova aba que abrir, pressione <strong>Ctrl + S</strong> para salvar o arquivo <code>.html</code>.</li>
                <li>Selecione o arquivo salvo abaixo para o sistema analisar e comparar com o formulário atual.</li>
              </ol>
            </div>

            <div class="p-3.5 rounded-xl bg-slate-50 border border-dashed border-slate-300 space-y-2">
              <label class="block font-bold text-slate-800">Upload do código-fonte HTML do frame do AGHU:</label>
              <input
                type="file"
                accept=".html,.htm,.xhtml"
                @change="onSelecionarArquivoHtmlAghu"
                :disabled="modalFormularioAghu.analisando"
                class="block w-full text-xs text-slate-700 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-indigo-600 file:text-white hover:file:bg-indigo-700 cursor-pointer"
              />
              <div v-if="modalFormularioAghu.analisando" class="text-indigo-700 font-semibold">
                ⏳ Analisando código-fonte do AGHU...
              </div>
              <div v-if="modalFormularioAghu.erro" class="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-900">
                ⚠️ {{ modalFormularioAghu.erro }}
              </div>
            </div>

            <!-- Relatório de Diferenças -->
            <div v-if="modalFormularioAghu.resultado" class="space-y-3">
              <div
                v-if="modalFormularioAghu.resultado.diff.sem_diferencas"
                class="p-3.5 rounded-xl bg-emerald-50 border border-emerald-300 text-emerald-950 font-semibold"
              >
                ✅ Nenhuma divergência encontrada! Os {{ modalFormularioAghu.resultado.total_campos_detectados }} campos, asteriscos vermelhos (*), interrogações (?) e opções fixas do arquivo enviado já estão 100% sincronizados com o formulário atual.
              </div>

              <div v-else class="space-y-2.5 p-3.5 rounded-xl bg-white border border-slate-200">
                <div class="font-bold text-slate-900">
                  Resultado da comparação ({{ modalFormularioAghu.resultado.total_campos_detectados }} campos analisados):
                </div>

                <div v-if="modalFormularioAghu.resultado.diff.obrigatoriedades_alteradas.length > 0" class="space-y-1">
                  <div class="font-bold text-rose-800">Asteriscos de obrigatoriedade (*) alterados:</div>
                  <ul class="list-disc list-inside space-y-0.5 text-gray-700">
                    <li v-for="o in modalFormularioAghu.resultado.diff.obrigatoriedades_alteradas" :key="o.campo_id">
                      <strong>{{ o.label }}</strong> ({{ o.campo_id }}): {{ o.antes ? 'Obrigatório' : 'Opcional' }} ➔ <strong>{{ o.depois ? 'Obrigatório' : 'Opcional' }}</strong>
                    </li>
                  </ul>
                </div>

                <div v-if="modalFormularioAghu.resultado.diff.tooltips_alterados.length > 0" class="space-y-1">
                  <div class="font-bold text-sky-800">Descrições das interrogações (?) alteradas:</div>
                  <ul class="list-disc list-inside space-y-0.5 text-gray-700">
                    <li v-for="t in modalFormularioAghu.resultado.diff.tooltips_alterados" :key="t.campo_id">
                      <strong>{{ t.label }}</strong>: "{{ t.antes || '(vazio)' }}" ➔ "<strong>{{ t.depois || '(vazio)' }}</strong>"
                    </li>
                  </ul>
                </div>

                <div v-if="modalFormularioAghu.resultado.diff.opcoes_fixas_alteradas.length > 0" class="space-y-1">
                  <div class="font-bold text-indigo-800">Opções fixas alteradas:</div>
                  <ul class="list-disc list-inside space-y-0.5 text-gray-700">
                    <li v-for="op in modalFormularioAghu.resultado.diff.opcoes_fixas_alteradas" :key="op.grupo">
                      <strong>{{ op.grupo }}</strong>: [{{ op.antes.join(', ') }}] ➔ [<strong>{{ op.depois.join(', ') }}</strong>]
                    </li>
                  </ul>
                </div>

                <div v-if="modalFormularioAghu.resultado.diff.campos_novos.length > 0" class="p-2.5 rounded-lg bg-amber-50 border border-amber-300 space-y-1">
                  <div class="font-bold text-amber-950">⚠️ Novos campos detectados na tela do AGHU (requerem avaliação para vínculo ao banco):</div>
                  <ul class="list-disc list-inside text-amber-900">
                    <li v-for="cn in modalFormularioAghu.resultado.diff.campos_novos" :key="cn.campo_id">
                      <strong>{{ cn.label }}</strong> (<code>{{ cn.campo_id }}</code>){{ cn.obrigatorio ? ' *' : '' }}
                    </li>
                  </ul>
                </div>

                <div v-if="modalFormularioAghu.resultado.diff.campos_removidos.length > 0" class="p-2.5 rounded-lg bg-amber-50 border border-amber-300 space-y-1">
                  <div class="font-bold text-amber-950">⚠️ Campos que deixaram de aparecer na tela do AGHU:</div>
                  <ul class="list-disc list-inside text-amber-900">
                    <li v-for="cr in modalFormularioAghu.resultado.diff.campos_removidos" :key="cr.campo_id">
                      <strong>{{ cr.label }}</strong> (<code>{{ cr.campo_id }}</code>)
                    </li>
                  </ul>
                </div>
              </div>
            </div>

            <div class="flex items-center justify-between flex-wrap gap-2 pt-3 border-t border-gray-100">
              <button
                v-if="!formularioSchema.usando_padrao"
                type="button"
                @click="restaurarPadraoFormularioAghu"
                :disabled="modalFormularioAghu.aplicando"
                class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-300 text-xs font-semibold cursor-pointer"
              >
                ↩ Restaurar padrão AGHUx 10.65.150
              </button>
              <span v-else></span>

              <div class="flex items-center space-x-2">
                <Button type="button" variant="secondary" @click="fecharModalFormularioAghu">Fechar</Button>
                <Button
                  v-if="modalFormularioAghu.resultado && !modalFormularioAghu.resultado.diff.sem_diferencas"
                  type="button"
                  variant="primary"
                  :disabled="modalFormularioAghu.aplicando"
                  @click="aplicarAtualizacoesHtmlAghu"
                >
                  {{ modalFormularioAghu.aplicando ? 'Aplicando...' : 'Aplicar Atualizações ao Formulário' }}
                </Button>
              </div>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- ==================== MODAL: PESQUISA FONÉTICA DE PACIENTE NO AGHU ==================== -->
    <div v-if="modalFonetica.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-2xl w-full p-6 space-y-4 border border-gray-200 max-h-[85vh] flex flex-col">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <h3 class="text-base font-bold text-gray-900">🔎 Pesquisa Fonética de Paciente (AGHU)</h3>
          <button type="button" @click="modalFonetica.aberto = false" class="text-gray-400 hover:text-gray-600 font-bold cursor-pointer">✕</button>
        </div>

        <div class="flex space-x-2">
          <input
            v-model="modalFonetica.termo"
            type="text"
            placeholder="Digite ao menos 3 caracteres do nome, nome social, prontuário ou código..."
            @keydown.enter.prevent="executarPesquisaFonetica"
            class="form-control text-xs"
          />
          <Button type="button" variant="info" @click="executarPesquisaFonetica" :disabled="modalFonetica.buscando || modalFonetica.termo.trim().length < 3">
            {{ modalFonetica.buscando ? 'Buscando...' : 'Pesquisar' }}
          </Button>
        </div>

        <div class="overflow-y-auto flex-1 border border-gray-200 rounded-xl divide-y divide-gray-100 text-xs">
          <div v-if="modalFonetica.buscando" class="p-6 text-center text-gray-500">Consultando pacientes no AGHU...</div>
          <div v-else-if="modalFonetica.resultados.length === 0" class="p-6 text-center text-gray-400 italic">
            {{ modalFonetica.pesquisado ? 'Nenhum paciente localizado com esse critério.' : 'Informe parte do nome e clique em Pesquisar.' }}
          </div>
          <button
            v-else
            v-for="p in modalFonetica.resultados"
            :key="p.pac_codigo"
            type="button"
            @click="selecionarPacienteDaFonetica(p)"
            class="w-full text-left px-3.5 py-2.5 hover:bg-indigo-50 cursor-pointer flex items-center justify-between gap-3"
          >
            <div>
              <div class="font-bold text-gray-900">
                <span class="font-mono text-indigo-800 mr-1.5">#{{ p.prontuario }}</span>
                {{ p.nome }}
                <span v-if="p.possui_nome_social" class="ml-1 px-1.5 py-0.2 rounded text-[9.5px] font-bold bg-purple-100 text-purple-800">Nome Social</span>
              </div>
              <div class="text-[11px] text-gray-500">
                Código: {{ p.pac_codigo }} · Nasc.: {{ formatarData(p.dt_nascimento) || '—' }} · Mãe: {{ p.nome_mae || '—' }}
              </div>
            </div>
            <span class="px-2.5 py-1 rounded bg-indigo-600 text-white text-[11px] font-bold shrink-0">Selecionar</span>
          </button>
        </div>
      </div>
    </div>

    <!-- ==================== MODAL: CONFIRMAÇÃO DE TEMPO PREVISTO < TEMPO MÍNIMO ==================== -->
    <div v-if="modalTempoMinimoAberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4 border border-gray-200">
        <h3 class="text-base font-bold text-amber-900">⚠️ Tempo Previsto inferior ao Tempo Mínimo</h3>
        <p class="text-xs text-gray-700 leading-relaxed">
          {{ avisoTempoMinimo }}
          <br /><br />
          Deseja enviar a solicitação mesmo assim?
        </p>
        <div class="flex justify-end space-x-2 pt-2 border-t border-gray-100">
          <Button type="button" variant="secondary" @click="modalTempoMinimoAberto = false">Não, vou ajustar</Button>
          <Button type="button" variant="primary" @click="confirmarEnvioAposAlertaTempo">Sim, enviar mesmo assim</Button>
        </div>
      </div>
    </div>

    <!-- ==================== MODAL: DETALHES COMPLETOS DA SOLICITAÇÃO ==================== -->
    <div v-if="modalDetalhes.aberto && modalDetalhes.item" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-4xl w-full p-6 space-y-4 border border-gray-200 max-h-[90vh] overflow-y-auto">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <div>
            <h3 class="text-base font-bold text-gray-900">
              👁️ Detalhes da Solicitação #{{ modalDetalhes.item.id }} — {{ tituloCategoria }}
            </h3>
            <p class="text-xs text-gray-500 mt-0.5">
              Dados completos organizados nos blocos do AGHU (Cirurgias / PDT &gt; Agendar Cirurgias / PDT Eletivas e Não Previstas)
            </p>
          </div>
          <button type="button" @click="modalDetalhes.aberto = false" class="text-gray-400 hover:text-gray-600 font-bold cursor-pointer">✕</button>
        </div>

        <div v-if="modalDetalhes.item.dados?.schema_versao === 2" class="space-y-4 text-xs">
          <div
            v-if="modalDetalhes.item.dados?.substituicao_origem_id"
            class="p-3 rounded-xl bg-purple-50 border border-purple-200 text-purple-950 text-xs flex items-center gap-2 flex-wrap"
          >
            <span class="font-extrabold">🔗 Vinculada à Substituição LEC #{{ modalDetalhes.item.dados.substituicao_origem_id }}</span>
            <span v-if="modalDetalhes.item.dados?.substituicao_predecessor_prontuario">
              — Substituindo paciente LEC <strong class="font-mono">#{{ modalDetalhes.item.dados.substituicao_predecessor_prontuario }}</strong>
              <span v-if="modalDetalhes.item.dados?.substituicao_predecessor_nome"> ({{ modalDetalhes.item.dados.substituicao_predecessor_nome }})</span>
            </span>
          </div>

          <!-- Bloco 1 -->
          <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
            <div class="font-extrabold text-indigo-900 uppercase text-[11px]">1. Cirurgia e Paciente</div>
            <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
              <div><strong>Unidade Cirúrgica:</strong> {{ modalDetalhes.item.dados.cirurgia?.unidade_cirurgica_sigla }} — {{ modalDetalhes.item.dados.cirurgia?.unidade_cirurgica_nome }}</div>
              <div><strong>Especialidade:</strong> {{ modalDetalhes.item.dados.cirurgia?.especialidade_sigla }} — {{ modalDetalhes.item.dados.cirurgia?.especialidade_nome }}</div>
              <div><strong>Sala Cirúrgica:</strong> {{ modalDetalhes.item.dados.cirurgia?.sala_nome || 'Não informada' }}</div>
              <div><strong>Data Cirurgia:</strong> {{ formatarData(modalDetalhes.item.dados.cirurgia?.data_cirurgia) }}</div>
              <div><strong>Hora Início:</strong> {{ modalDetalhes.item.dados.cirurgia?.hora_inicio }}</div>
              <div><strong>Tempo Previsto:</strong> {{ modalDetalhes.item.dados.cirurgia?.tempo_previsto }}</div>
              <div><strong>Convênio/Plano:</strong> {{ modalDetalhes.item.dados.cirurgia?.convenio_plano_descricao }}</div>
              <div><strong>Origem Paciente:</strong> {{ modalDetalhes.item.dados.cirurgia?.origem_paciente_label }}</div>
              <div><strong>Caráter de Atendimento:</strong> {{ modalDetalhes.item.dados.cirurgia?.carater_atendimento_label }}</div>
              <div v-if="modalDetalhes.item.dados.cirurgia?.mutirao !== null && modalDetalhes.item.dados.cirurgia?.mutirao !== undefined">
                <strong>Mutirão:</strong> {{ modalDetalhes.item.dados.cirurgia.mutirao ? 'Sim' : 'Não' }}
              </div>
              <div v-if="modalDetalhes.item.dados.cirurgia?.projeto_pesquisa_nome">
                <strong>Projeto de Pesquisa:</strong> {{ modalDetalhes.item.dados.cirurgia.projeto_pesquisa_nome }}
              </div>
              <div><strong>Leito:</strong> {{ modalDetalhes.item.dados.paciente?.leito || 'Não informado' }}</div>
              <div><strong>Prontuário / Código:</strong> #{{ modalDetalhes.item.prontuario }} (Cód. {{ modalDetalhes.item.dados.paciente?.pac_codigo || '—' }})</div>
              <div class="sm:col-span-2"><strong>Paciente:</strong> {{ modalDetalhes.item.nome_paciente }} (Nasc.: {{ formatarData(modalDetalhes.item.dados.paciente?.dt_nascimento) || '—' }} · Mãe: {{ modalDetalhes.item.dados.paciente?.nome_mae || '—' }})</div>
            </div>
          </div>

          <!-- Bloco 2 -->
          <div class="p-3.5 rounded-xl bg-white border border-slate-200 space-y-2">
            <div class="font-extrabold text-teal-900 uppercase text-[11px]">2. Procedimentos Cirúrgicos ({{ (modalDetalhes.item.dados.procedimentos || []).length }})</div>
            <div class="overflow-x-auto">
              <table class="w-full text-[11px] divide-y divide-slate-200 border border-slate-200">
                <thead class="bg-slate-100">
                  <tr>
                    <th class="px-2 py-1.5 text-center">Princ.</th>
                    <th class="px-2 py-1.5 text-center">Código</th>
                    <th class="px-2 py-1.5 text-center">Esp.</th>
                    <th class="px-2 py-1.5 text-left">Descrição</th>
                    <th class="px-2 py-1.5 text-left">Lado</th>
                    <th class="px-2 py-1.5 text-center">Qtd.</th>
                    <th class="px-2 py-1.5 text-left">CID</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr v-for="(p, i) in modalDetalhes.item.dados.procedimentos || []" :key="i">
                    <td class="px-2 py-1.5 text-center font-bold">{{ p.principal ? 'Sim' : 'Não' }}</td>
                    <td class="px-2 py-1.5 text-center font-mono">#{{ p.pci_seq }}</td>
                    <td class="px-2 py-1.5 text-center font-mono">{{ p.especialidade_sigla }}</td>
                    <td class="px-2 py-1.5 font-semibold">{{ p.descricao }}</td>
                    <td class="px-2 py-1.5">{{ p.lado_label || '—' }}</td>
                    <td class="px-2 py-1.5 text-center font-mono">{{ p.quantidade }}</td>
                    <td class="px-2 py-1.5">{{ p.cid_codigo ? `${p.cid_codigo} — ${p.cid_descricao}` : '—' }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Bloco 3 -->
          <div class="p-3.5 rounded-xl bg-white border border-slate-200 space-y-2">
            <div class="font-extrabold text-blue-900 uppercase text-[11px]">3. Profissionais ({{ (modalDetalhes.item.dados.profissionais || []).length }})</div>
            <div class="overflow-x-auto">
              <table class="w-full text-[11px] divide-y divide-slate-200 border border-slate-200">
                <thead class="bg-slate-100">
                  <tr>
                    <th class="px-2 py-1.5 text-center">Resp.</th>
                    <th class="px-2 py-1.5 text-center">Sigla</th>
                    <th class="px-2 py-1.5 text-left">Função</th>
                    <th class="px-2 py-1.5 text-left">Profissional</th>
                    <th class="px-2 py-1.5 text-center">Conselho / Reg.</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr v-for="(pf, i) in modalDetalhes.item.dados.profissionais || []" :key="i">
                    <td class="px-2 py-1.5 text-center font-bold">{{ pf.responsavel ? 'Sim' : 'Não' }}</td>
                    <td class="px-2 py-1.5 text-center font-mono">{{ pf.funcao_sigla }}</td>
                    <td class="px-2 py-1.5">{{ pf.funcao_descricao }}</td>
                    <td class="px-2 py-1.5 font-semibold">{{ pf.nome }}</td>
                    <td class="px-2 py-1.5 text-center font-mono">{{ pf.conselho }} {{ pf.nro_reg_conselho }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Bloco 4 & 5 -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div class="p-3.5 rounded-xl bg-white border border-slate-200 space-y-1.5">
              <div class="font-extrabold text-purple-900 uppercase text-[11px]">4. Anestesias</div>
              <div v-if="(modalDetalhes.item.dados.anestesias || []).length === 0" class="text-gray-400 italic">Nenhuma informada.</div>
              <ul v-else class="list-disc list-inside space-y-0.5">
                <li v-for="an in modalDetalhes.item.dados.anestesias" :key="an.tan_seq">
                  <strong>#{{ an.tan_seq }} — {{ an.descricao }}</strong> ({{ an.necessita_anestesista ? 'Necessita anestesista' : 'Sem obrig. anestesista' }})
                </li>
              </ul>
            </div>

            <div class="p-3.5 rounded-xl bg-amber-50/40 border border-amber-200 space-y-1.5">
              <div class="font-extrabold text-amber-900 uppercase text-[11px]">5. Solicitações Especiais e Observações</div>
              <div v-if="(modalDetalhes.item.dados.solicitacoes_especiais || []).length === 0" class="text-gray-400 italic">Nenhuma solicitação especial.</div>
              <ul v-else class="list-disc list-inside space-y-0.5">
                <li v-for="(se, i) in modalDetalhes.item.dados.solicitacoes_especiais" :key="i">
                  <strong>{{ se.necessidade_descricao }}</strong><span v-if="se.descricao_complementar">: {{ se.descricao_complementar }}</span>
                </li>
              </ul>
              <div v-if="modalDetalhes.item.dados.observacoes" class="pt-1.5 border-t border-amber-200">
                <strong>Observações:</strong> {{ modalDetalhes.item.dados.observacoes }}
              </div>
            </div>
          </div>
        </div>

        <div v-else class="text-xs text-gray-700 space-y-1.5">
          <div><strong>Prontuário:</strong> #{{ modalDetalhes.item.prontuario }} — {{ modalDetalhes.item.nome_paciente }}</div>
          <div><strong>Especialidade:</strong> {{ modalDetalhes.item.especialidade || '—' }}</div>
          <div><strong>Procedimento:</strong> {{ modalDetalhes.item.procedimento || '—' }}</div>
          <div v-if="modalDetalhes.item.dados?.observacoes"><strong>Observações:</strong> {{ modalDetalhes.item.dados.observacoes }}</div>
        </div>

        <div class="flex justify-end pt-3 border-t border-gray-150">
          <Button type="button" variant="secondary" @click="modalDetalhes.aberto = false">Fechar</Button>
        </div>
      </div>
    </div>

    <!-- Modal de Confirmação: Aprovar / Rejeitar -->
    <div v-if="modalResposta.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4 border border-gray-200">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <h3 class="text-base font-bold text-gray-900">
            {{ modalResposta.decisao === 'APROVAR' ? '✅ Confirmar Aprovação' : '✕ Confirmar Rejeição' }}
          </h3>
          <button type="button" @click="modalResposta.aberto = false" class="text-gray-400 hover:text-gray-600 font-bold cursor-pointer">✕</button>
        </div>

        <div class="space-y-3 text-xs text-gray-700">
          <p v-if="modalResposta.item">
            Solicitação <strong>#{{ modalResposta.item.id }}</strong> — Prontuário <strong>#{{ modalResposta.item.prontuario }}</strong> ({{ modalResposta.item.nome_paciente }}).
          </p>
          <div class="form-group">
            <label class="form-label font-semibold text-xs">
              {{ modalResposta.decisao === 'REJEITAR' ? 'Motivo da Rejeição *' : 'Observação / Justificativa (opcional)' }}
            </label>
            <textarea
              v-model="modalResposta.justificativa"
              rows="3"
              class="form-control text-xs"
              :placeholder="modalResposta.decisao === 'REJEITAR' ? 'Informe o motivo da rejeição...' : 'Observação opcional sobre a inclusão/exclusão no AGHU...'"
            />
          </div>
        </div>

        <div class="flex justify-end space-x-2 pt-3 border-t border-gray-150">
          <Button type="button" variant="secondary" @click="modalResposta.aberto = false" :disabled="processandoAcao">
            Cancelar
          </Button>
          <Button
            type="button"
            :variant="modalResposta.decisao === 'APROVAR' ? 'success' : 'danger'"
            @click="confirmarResposta"
            :disabled="processandoAcao"
          >
            {{ processandoAcao ? 'Processando...' : (modalResposta.decisao === 'APROVAR' ? 'Confirmar Aprovação' : 'Confirmar Rejeição') }}
          </Button>
        </div>
      </div>
    </div>

    <!-- Modal de Solicitação de Exclusão (apenas para Aprovadas) -->
    <div v-if="modalExclusao.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4 border border-gray-200">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <h3 class="text-base font-bold text-rose-900">
            🗑️ Solicitar Exclusão de Solicitação Aprovada
          </h3>
          <button type="button" @click="modalExclusao.aberto = false" class="text-gray-400 hover:text-gray-600 font-bold cursor-pointer">✕</button>
        </div>

        <div class="space-y-3 text-xs text-gray-700">
          <p v-if="modalExclusao.item">
            Esta ação enviará uma <strong>Solicitação de Exclusão</strong> com alerta pendente para a solicitação aprovada <strong>#{{ modalExclusao.item.id }}</strong> ({{ modalExclusao.item.nome_paciente }} — #{{ modalExclusao.item.prontuario }}).
          </p>
          <div class="form-group">
            <label class="form-label font-semibold text-xs">Motivo da Exclusão <span class="text-red-500">*</span></label>
            <textarea
              v-model="modalExclusao.justificativa"
              rows="3"
              class="form-control text-xs"
              placeholder="Informe o motivo pelo qual este procedimento aprovado deve ser excluído..."
            />
          </div>
        </div>

        <div class="flex justify-end space-x-2 pt-3 border-t border-gray-150">
          <Button type="button" variant="secondary" @click="modalExclusao.aberto = false" :disabled="processandoAcao">
            Cancelar
          </Button>
          <Button type="button" variant="danger" @click="confirmarSolicitarExclusao" :disabled="processandoAcao">
            {{ processandoAcao ? 'Enviando...' : 'Enviar Solicitação de Exclusão' }}
          </Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useToast } from 'vue-toastification';
import api from '../services/api';
import Card from '../components/Card.vue';
import Button from '../components/Button.vue';
import LoadingIndicator from '../components/LoadingIndicator.vue';
import AghuHelpTooltip from '../components/AghuHelpTooltip.vue';
import { usePerfisStore } from '../stores/perfis';
import { useAuthStore } from '../stores/auth';

const props = defineProps<{
  categoria: 'URGENCIA' | 'INTERNADO';
}>();

const route = useRoute();
const router = useRouter();
const toast = useToast();
const perfisStore = usePerfisStore();
const authStore = useAuthStore();

const tituloCategoria = computed(() => (props.categoria === 'URGENCIA' ? 'Urgência' : 'Internado'));
const isPerfilAdminAtivo = computed(() => {
  if (!authStore.isAdmin) return false;
  const ativo = perfisStore.perfilAtivo;
  if (!ativo || !ativo.id) return true;
  return ativo.tipo === 'ADMIN' || ativo.id === 'ADMIN';
});

// Estados gerais
const loading = ref(false);
const carregandoOpcoes = ref(false);
const enviando = ref(false);
const processandoAcao = ref(false);
const consultadoEm = ref('');
const solicitacoes = ref<any[]>([]);
const subAbaAtiva = ref<'PENDENTES' | 'CONCLUIDAS'>('PENDENTES');
const filtroBusca = ref('');
const editandoId = ref<string | null>(null);
const vinculoSubstituicao = ref<{ id: string; prontuario: string }>({ id: '', prontuario: '' });

// Catálogos dinâmicos do AGHU
const unidadesCirurgicas = ref<any[]>([]);
const especialidades = ref<any[]>([]);
const todosLeitos = ref<any[]>([]);
const carregandoLeitos = ref(false);
const conveniosPlanos = ref<any[]>([]);
const tiposAnestesia = ref<any[]>([]);
const necessidadesCirurgicas = ref<any[]>([]);
const projetosPesquisa = ref<any[]>([]);
const salasUnidade = ref<any[]>([]);
const carregandoSalas = ref(false);

const formularioSchema = ref<any>({
  versao_referencia: 'AGHUx 10.65.150 (/blococirurgico/agendaProcedimentos.xhtml)',
  tooltips_aghu: {},
  obrigatorios_aghu: {
    unidadeCirurgica: true,
    especialidade: true,
    dataAgendamento: true,
    horaControle: true,
    tempoPrevisto: true,
    planoConvenio: true,
    origemPaciente: true,
    caraterAtendimentoItens: true,
    pesqPaciente: true,
    qtdeOcurrProc: true,
  },
  opcoes_fixas: {
    origem_paciente: [
      { codigo: 'A', label: 'Ambulatório' },
      { codigo: 'I', label: 'Internação' },
    ],
    carater_atendimento: [
      { codigo: 'ELT', label: 'Eletiva' },
      { codigo: 'URG', label: 'Urgência' },
      { codigo: 'EMG', label: 'Emergência' },
    ],
    lado: [
      { codigo: 'D', label: 'Direito' },
      { codigo: 'E', label: 'Esquerdo' },
      { codigo: 'B', label: 'Bilateral' },
      { codigo: 'N', label: 'Não se aplica' },
    ],
  },
  atualizado_em: '',
  usuario_atualizacao: '',
  usando_padrao: true,
});

const getTip = (campoId: string) => formularioSchema.value?.tooltips_aghu?.[campoId] || '';
const isObrig = (campoId: string) => Boolean(formularioSchema.value?.obrigatorios_aghu?.[campoId]);

const opcoesOrigem = computed(() => formularioSchema.value?.opcoes_fixas?.origem_paciente || []);
const opcoesLado = computed(() => formularioSchema.value?.opcoes_fixas?.lado || []);
const opcoesCaraterPermitidas = computed(() => {
  const todas: Array<{ codigo: string; label: string }> = formularioSchema.value?.opcoes_fixas?.carater_atendimento || [];
  if (props.categoria === 'URGENCIA') {
    return todas.filter(o => o.codigo === 'URG' || o.codigo === 'EMG');
  }
  return todas.filter(o => o.codigo === 'ELT');
});

// Bloco 1 — Cirurgia
const criarCirurgiaInicial = () => ({
  unidade_cirurgica_seq: null as number | null,
  especialidade_seq: null as number | null,
  data_cirurgia: '',
  hora_inicio: '',
  tempo_previsto: '',
  sala_seqp: null as number | null,
  projeto_pesquisa_seq: null as number | null,
  convenio_codigo: null as number | null,
  plano_seq: null as number | null,
  origem_paciente: '',
  carater_atendimento: props.categoria === 'INTERNADO' ? 'ELT' : '',
  mutirao: null as boolean | null,
});
const cirurgia = ref(criarCirurgiaInicial());
const codigoConvenioInput = ref('');
const codigoPlanoInput = ref('');
const convenioPlanoChave = ref('');

const mutiraoHabilitado = computed(() => cirurgia.value.carater_atendimento === 'ELT');

// Bloco 1 — Paciente & Leito
const criarPacienteInicial = () => ({
  prontuario: '',
  pac_codigo: null as number | null,
  nome: '',
  possui_nome_social: false,
  dt_nascimento: '',
  nome_mae: '',
  leito: '',
  internado_ativo: false,
  unidade_internacao: '',
});
const paciente = ref(criarPacienteInicial());
const pacienteCodigoInput = ref('');
const buscandoPaciente = ref(false);
const erroBuscaPaciente = ref('');
const ultimoProntuarioBuscado = ref('');
const ultimoCodigoBuscado = ref('');

// Especialidade da Cirurgia (combobox pesquisável)
const espCirurgiaTexto = ref('');
const dropdownEspCirurgiaAberto = ref(false);
const espCirurgiaFiltroAtivo = ref(false);

// Leitos autocomplete (todos os leitos ativos com filtro ao digitar)
const dropdownLeitoAberto = ref(false);
const leitoFiltroAtivo = ref(false);

// Bloco 2 — Procedimentos Cirúrgicos
const espProcTexto = ref('');
const dropdownEspProcAberto = ref(false);
const espProcFiltroAtivo = ref(false);
const procDraft = ref<{
  especialidade_seq: number | null;
  selecionado: any;
  principal: boolean;
  lado: string;
  cid: any;
}>({
  especialidade_seq: null,
  selecionado: null,
  principal: true,
  lado: '',
  cid: null,
});
const procBuscaTexto = ref('');
const procedimentosSugestoes = ref<any[]>([]);
const dropdownProcAberto = ref(false);
const buscandoProcs = ref(false);
let timerProc: any = null;

const cidBuscaTexto = ref('');
const cidsSugestoes = ref<any[]>([]);
const dropdownCidAberto = ref(false);
const buscandoCids = ref(false);
let timerCid: any = null;

const procedimentosLista = ref<any[]>([]);

// Bloco 3 — Profissionais
const profBuscaTexto = ref('');
const profissionaisSugestoes = ref<any[]>([]);
const dropdownProfAberto = ref(false);
const buscandoProfs = ref(false);
let timerProf: any = null;
const profissionaisLista = ref<any[]>([]);

// Bloco 4 — Anestesias
const anestesiaSelecionadaSeq = ref<number | null>(null);
const anestesiasLista = ref<any[]>([]);

// Bloco 5 — Solicitações Especiais e Observações
const solEspDraftSeq = ref<number | null>(null);
const solEspDraftDesc = ref('');
const solicitacoesEspeciaisLista = ref<any[]>([]);
const observacoes = ref('');

const necessidadeDraftSelecionada = computed(() =>
  necessidadesCirurgicas.value.find(n => n.nci_seq === solEspDraftSeq.value) || null
);

// Modais
const modalTempoMinimoAberto = ref(false);
const modalDetalhes = ref<{ aberto: boolean; item: any }>({ aberto: false, item: null });
const modalFonetica = ref<{ aberto: boolean; termo: string; buscando: boolean; pesquisado: boolean; resultados: any[] }>({
  aberto: false,
  termo: '',
  buscando: false,
  pesquisado: false,
  resultados: [],
});
const modalFormularioAghu = ref<{
  aberto: boolean;
  etapa: 'PERGUNTA' | 'ORIENTACAO';
  analisando: boolean;
  aplicando: boolean;
  erro: string;
  resultado: any;
}>({
  aberto: false,
  etapa: 'PERGUNTA',
  analisando: false,
  aplicando: false,
  erro: '',
  resultado: null,
});
const modalResposta = ref<{ aberto: boolean; item: any; decisao: 'APROVAR' | 'REJEITAR'; justificativa: string }>({
  aberto: false,
  item: null,
  decisao: 'APROVAR',
  justificativa: '',
});
const modalExclusao = ref<{ aberto: boolean; item: any; justificativa: string }>({
  aberto: false,
  item: null,
  justificativa: '',
});

// Helpers de formatação e tempo
const obterNomePerfilAtivo = () => perfisStore.perfilAtivo?.nome || perfisStore.perfilAtivo?.id || 'Administrador';

const formatarData = (dataStr?: string) => {
  if (!dataStr) return '';
  const s = String(dataStr).trim().split(' ')[0].split('T')[0];
  const parts = s.split('-');
  if (parts.length === 3) return `${parts[2]}/${parts[1]}/${parts[0]}`;
  return dataStr;
};

const formatarDataHora = (dataStr?: string) => {
  if (!dataStr) return '—';
  const parts = String(dataStr).trim().replace('T', ' ').split(' ');
  const d = formatarData(parts[0]) || parts[0];
  const h = parts[1] ? parts[1].substring(0, 5) : '';
  return h ? `${d} ${h}` : d;
};

const formatarInputDuracao = () => {
  const digits = cirurgia.value.tempo_previsto.replace(/\D/g, '').slice(0, 4);
  if (digits.length >= 3) {
    cirurgia.value.tempo_previsto = `${digits.slice(0, 2)}:${digits.slice(2)}`;
  } else {
    cirurgia.value.tempo_previsto = digits;
  }
};

const converterDuracaoParaMinutos = (hhmm: string): number => {
  const m = String(hhmm || '').trim().match(/^(\d{1,2}):(\d{2})$/);
  if (!m) return 0;
  const h = parseInt(m[1], 10);
  const min = parseInt(m[2], 10);
  if (Number.isNaN(h) || Number.isNaN(min) || min > 59) return 0;
  return h * 60 + min;
};

const avisoTempoMinimo = computed(() => {
  const prevMin = converterDuracaoParaMinutos(cirurgia.value.tempo_previsto);
  if (prevMin <= 0 || procedimentosLista.value.length === 0) return '';
  const maiorProc = procedimentosLista.value.reduce((acc: any, cur: any) => {
    if ((cur.tempo_minimo_min || 0) > (acc?.tempo_minimo_min || 0)) return cur;
    return acc;
  }, null);
  if (maiorProc && maiorProc.tempo_minimo_min > prevMin) {
    return `O Tempo Previsto informado (${cirurgia.value.tempo_previsto}) é inferior ao Tempo Mínimo cadastrado no AGHU (${maiorProc.tempo_minimo_hhmm}) para o procedimento #${maiorProc.pci_seq} — ${maiorProc.descricao}.`;
  }
  return '';
});

const getStatusBadgeClass = (status: string) => {
  if (status === 'PENDENTE') return 'bg-amber-100 text-amber-900 border-amber-300';
  if (status === 'APROVADA') return 'bg-emerald-100 text-emerald-900 border-emerald-300';
  if (status === 'REJEITADA') return 'bg-rose-100 text-rose-900 border-rose-300';
  return 'bg-gray-100 text-gray-800 border-gray-300';
};

const obterCampoPacienteItem = (item: any, campo: 'dt_nascimento' | 'nome_mae') => {
  return item?.dados?.paciente?.[campo] || item?.dados?.[campo] || '';
};

const obterProfissionalResponsavelResumo = (item: any) => {
  const profs: any[] = item?.dados?.profissionais || [];
  if (profs.length === 0) return '—';
  const resp = profs.find(p => p.responsavel) || profs[0];
  const extra = profs.length > 1 ? ` (+${profs.length - 1})` : '';
  return `${resp.nome} (${resp.funcao_sigla})${extra}`;
};

const filtrarPorTexto = (lista: any[]) => {
  const q = filtroBusca.value.trim().toLowerCase();
  if (!q) return lista;
  return lista.filter(s =>
    String(s.prontuario || '').toLowerCase().includes(q) ||
    String(s.nome_paciente || '').toLowerCase().includes(q) ||
    String(s.procedimento || '').toLowerCase().includes(q) ||
    String(s.especialidade || '').toLowerCase().includes(q) ||
    String(s.dados?.cirurgia?.unidade_cirurgica_nome || '').toLowerCase().includes(q) ||
    String(s.id || '').toLowerCase().includes(q)
  );
};

const pendentesFiltradas = computed(() => filtrarPorTexto(solicitacoes.value.filter(s => s.status === 'PENDENTE')));
const concluidasFiltradas = computed(() => filtrarPorTexto(solicitacoes.value.filter(s => s.status !== 'PENDENTE')));
const listaExibida = computed(() => (subAbaAtiva.value === 'PENDENTES' ? pendentesFiltradas.value : concluidasFiltradas.value));

const fecharDropdownComDelay = (qual: 'leito' | 'espCirurgia' | 'espProc' | 'proc' | 'cid' | 'prof') => {
  setTimeout(() => {
    if (qual === 'leito') {
      dropdownLeitoAberto.value = false;
      leitoFiltroAtivo.value = false;
    }
    if (qual === 'espCirurgia') {
      dropdownEspCirurgiaAberto.value = false;
      espCirurgiaFiltroAtivo.value = false;
      if (cirurgia.value.especialidade_seq) {
        const esp = especialidades.value.find(e => e.esp_seq === cirurgia.value.especialidade_seq);
        if (esp) espCirurgiaTexto.value = formatarLabelEspecialidade(esp);
      }
    }
    if (qual === 'espProc') {
      dropdownEspProcAberto.value = false;
      espProcFiltroAtivo.value = false;
      if (procDraft.value.especialidade_seq) {
        const esp = especialidades.value.find(e => e.esp_seq === procDraft.value.especialidade_seq);
        if (esp) espProcTexto.value = formatarLabelEspecialidade(esp);
      }
    }
    if (qual === 'proc') dropdownProcAberto.value = false;
    if (qual === 'cid') dropdownCidAberto.value = false;
    if (qual === 'prof') dropdownProfAberto.value = false;
  }, 180);
};

const normalizarBusca = (txt?: string | number | null) =>
  String(txt ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim();

const formatarLabelEspecialidade = (e: any) =>
  e ? `${e.sigla ? `${e.sigla} — ` : ''}${e.nome || ''}`.trim() : '';

const filtrarEspecialidadesPorTermo = (termo: string) => {
  const q = normalizarBusca(termo);
  if (!q) return especialidades.value;
  const matches = especialidades.value.filter(e =>
    normalizarBusca(e.sigla).includes(q) ||
    normalizarBusca(e.nome).includes(q) ||
    String(e.esp_seq) === q
  );
  return matches.sort((a, b) => {
    const aSig = normalizarBusca(a.sigla);
    const bSig = normalizarBusca(b.sigla);
    const aExact = aSig === q ? 0 : (aSig.startsWith(q) ? 1 : (normalizarBusca(a.nome).startsWith(q) ? 2 : 3));
    const bExact = bSig === q ? 0 : (bSig.startsWith(q) ? 1 : (normalizarBusca(b.nome).startsWith(q) ? 2 : 3));
    if (aExact !== bExact) return aExact - bExact;
    return aSig.localeCompare(bSig) || String(a.nome || '').localeCompare(String(b.nome || ''));
  });
};

const especialidadesCirurgiaFiltradas = computed(() =>
  espCirurgiaFiltroAtivo.value ? filtrarEspecialidadesPorTermo(espCirurgiaTexto.value) : especialidades.value
);

const especialidadesProcFiltradas = computed(() =>
  espProcFiltroAtivo.value ? filtrarEspecialidadesPorTermo(espProcTexto.value) : especialidades.value
);

const especialidadePaiProcSugerida = computed(() => {
  const cur = especialidades.value.find(e => e.esp_seq === procDraft.value.especialidade_seq);
  if (!cur || cur.possui_procedimentos || !cur.esp_seq_pai) return null;
  return especialidades.value.find(e => e.esp_seq === cur.esp_seq_pai && e.possui_procedimentos) || null;
});

const leitosFiltrados = computed(() => {
  const q = normalizarBusca(paciente.value.leito);
  if (!leitoFiltroAtivo.value || !q) return todosLeitos.value;
  const matches = todosLeitos.value.filter(lt =>
    normalizarBusca(lt.lto_id).includes(q) ||
    normalizarBusca(lt.unidade_sigla).includes(q) ||
    normalizarBusca(lt.unidade_descricao).includes(q)
  );
  return matches.sort((a, b) => {
    const aStart = normalizarBusca(a.lto_id).startsWith(q) ? 0 : 1;
    const bStart = normalizarBusca(b.lto_id).startsWith(q) ? 0 : 1;
    if (aStart !== bStart) return aStart - bStart;
    return String(a.lto_id || '').localeCompare(String(b.lto_id || ''));
  });
});

// Carregamento inicial dinâmico do AGHU
const carregarOpcoesAghu = async () => {
  carregandoOpcoes.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/aghu/opcoes-agendamento');
    consultadoEm.value = data.consultado_em || '';
    unidadesCirurgicas.value = data.unidades_cirurgicas || [];
    especialidades.value = data.especialidades || [];
    todosLeitos.value = data.leitos || [];
    conveniosPlanos.value = data.convenios_planos || [];
    tiposAnestesia.value = data.tipos_anestesia || [];
    necessidadesCirurgicas.value = data.necessidades_cirurgicas || [];
    projetosPesquisa.value = data.projetos_pesquisa || [];
    if (data.formulario_schema) {
      formularioSchema.value = data.formulario_schema;
    }
    if (cirurgia.value.especialidade_seq && !espCirurgiaFiltroAtivo.value) {
      const espC = especialidades.value.find(e => e.esp_seq === cirurgia.value.especialidade_seq);
      if (espC) espCirurgiaTexto.value = formatarLabelEspecialidade(espC);
    }
    if (procDraft.value.especialidade_seq && !espProcFiltroAtivo.value) {
      const espP = especialidades.value.find(e => e.esp_seq === procDraft.value.especialidade_seq);
      if (espP) espProcTexto.value = formatarLabelEspecialidade(espP);
    }
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao carregar opções atualizadas do AGHU.');
  } finally {
    carregandoOpcoes.value = false;
  }
};

const carregarSolicitacoes = async () => {
  loading.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes', {
      params: { categoria: props.categoria },
    });
    solicitacoes.value = Array.isArray(data) ? data : [];
    window.dispatchEvent(new CustomEvent('outras-solicitacoes-alertas-updated'));
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao carregar solicitações.');
  } finally {
    loading.value = false;
  }
};

const recarregarTudo = async () => {
  await Promise.all([carregarOpcoesAghu(), carregarSolicitacoes()]);
};

// Eventos dependentes do Bloco 1
const carregarSalasDaUnidade = async (unfSeq: number | null) => {
  salasUnidade.value = [];
  if (!unfSeq) return;
  carregandoSalas.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/aghu/salas', { params: { unf_seq: unfSeq } });
    salasUnidade.value = Array.isArray(data) ? data : [];
  } catch {
    salasUnidade.value = [];
  } finally {
    carregandoSalas.value = false;
  }
};

const onChangeUnidadeCirurgica = async () => {
  cirurgia.value.sala_seqp = null;
  profBuscaTexto.value = '';
  profissionaisSugestoes.value = [];
  profissionaisLista.value = [];
  await carregarSalasDaUnidade(cirurgia.value.unidade_cirurgica_seq);
};

const abrirDropdownEspCirurgia = (ev?: FocusEvent) => {
  dropdownEspCirurgiaAberto.value = true;
  espCirurgiaFiltroAtivo.value = false;
  const input = ev?.target as HTMLInputElement | null;
  if (input && espCirurgiaTexto.value) {
    setTimeout(() => input.select(), 0);
  }
};

const onInputEspCirurgia = () => {
  espCirurgiaFiltroAtivo.value = true;
  dropdownEspCirurgiaAberto.value = true;
  cirurgia.value.especialidade_seq = null;
};

const selecionarEspecialidadeCirurgia = (e: any) => {
  cirurgia.value.especialidade_seq = e.esp_seq;
  espCirurgiaTexto.value = formatarLabelEspecialidade(e);
  espCirurgiaFiltroAtivo.value = false;
  dropdownEspCirurgiaAberto.value = false;
  onChangeEspecialidadeCirurgia();
};

const selecionarPrimeiraEspCirurgia = () => {
  if (especialidadesCirurgiaFiltradas.value.length > 0) {
    selecionarEspecialidadeCirurgia(especialidadesCirurgiaFiltradas.value[0]);
  }
};

const limparEspecialidadeCirurgia = () => {
  cirurgia.value.especialidade_seq = null;
  espCirurgiaTexto.value = '';
  espCirurgiaFiltroAtivo.value = false;
  dropdownEspCirurgiaAberto.value = true;
};

const onChangeEspecialidadeCirurgia = () => {
  if (cirurgia.value.especialidade_seq) {
    const espObj = especialidades.value.find(e => e.esp_seq === cirurgia.value.especialidade_seq);
    procDraft.value.especialidade_seq = cirurgia.value.especialidade_seq;
    espProcTexto.value = espObj ? formatarLabelEspecialidade(espObj) : espCirurgiaTexto.value;
    espProcFiltroAtivo.value = false;
    procDraft.value.selecionado = null;
    procBuscaTexto.value = '';
    carregarProcedimentosAghu(cirurgia.value.especialidade_seq, '');
  }
};

const onChangeCaraterAtendimento = () => {
  if (cirurgia.value.carater_atendimento !== 'ELT') {
    cirurgia.value.mutirao = null;
  }
};

const onChangeConvenioPlanoSelect = () => {
  if (!convenioPlanoChave.value) {
    cirurgia.value.convenio_codigo = null;
    cirurgia.value.plano_seq = null;
    codigoConvenioInput.value = '';
    codigoPlanoInput.value = '';
    return;
  }
  const [cStr, pStr] = convenioPlanoChave.value.split(':');
  cirurgia.value.convenio_codigo = parseInt(cStr, 10);
  cirurgia.value.plano_seq = parseInt(pStr, 10);
  codigoConvenioInput.value = cStr;
  codigoPlanoInput.value = pStr;
};

const sincronizarPorCodigosConvenio = () => {
  const cNum = parseInt(codigoConvenioInput.value.replace(/\D/g, ''), 10);
  const pNum = parseInt(codigoPlanoInput.value.replace(/\D/g, ''), 10);
  if (!Number.isNaN(cNum) && !Number.isNaN(pNum)) {
    const match = conveniosPlanos.value.find(cp => cp.cnv_codigo === cNum && cp.plano_seq === pNum);
    if (match) {
      convenioPlanoChave.value = `${match.cnv_codigo}:${match.plano_seq}`;
      cirurgia.value.convenio_codigo = match.cnv_codigo;
      cirurgia.value.plano_seq = match.plano_seq;
    }
  }
};

// Leitos autocomplete (todos os leitos ativos com filtro ao digitar)
const carregarTodosLeitosAghu = async () => {
  carregandoLeitos.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/aghu/leitos');
    todosLeitos.value = Array.isArray(data) ? data : [];
  } catch {
    todosLeitos.value = [];
  } finally {
    carregandoLeitos.value = false;
  }
};
const onInputLeito = () => {
  dropdownLeitoAberto.value = true;
  leitoFiltroAtivo.value = true;
  if (todosLeitos.value.length === 0 && !carregandoLeitos.value) {
    carregarTodosLeitosAghu();
  }
};
const abrirDropdownLeitos = (ev?: FocusEvent) => {
  dropdownLeitoAberto.value = true;
  leitoFiltroAtivo.value = false;
  const input = ev?.target as HTMLInputElement | null;
  if (input && paciente.value.leito) {
    setTimeout(() => input.select(), 0);
  }
  if (todosLeitos.value.length === 0 && !carregandoLeitos.value) {
    carregarTodosLeitosAghu();
  }
};
const selecionarLeito = (lt: any) => {
  paciente.value.leito = lt.lto_id;
  leitoFiltroAtivo.value = false;
  dropdownLeitoAberto.value = false;
};
const selecionarPrimeiroLeito = () => {
  if (leitosFiltrados.value.length > 0) {
    selecionarLeito(leitosFiltrados.value[0]);
  }
};
const limparLeito = () => {
  paciente.value.leito = '';
  leitoFiltroAtivo.value = false;
  dropdownLeitoAberto.value = true;
};

// Pesquisa de Paciente (Prontuário / Código / Pesquisa Fonética)
const limparDadosPacienteCarregado = () => {
  paciente.value.nome = '';
  paciente.value.possui_nome_social = false;
  paciente.value.dt_nascimento = '';
  paciente.value.nome_mae = '';
  paciente.value.internado_ativo = false;
  paciente.value.unidade_internacao = '';
  erroBuscaPaciente.value = '';
};

const onInputProntuario = () => {
  const clean = paciente.value.prontuario.replace(/\D/g, '');
  if (clean !== ultimoProntuarioBuscado.value) {
    limparDadosPacienteCarregado();
    paciente.value.pac_codigo = null;
    pacienteCodigoInput.value = '';
  }
};

const onInputCodigoPaciente = () => {
  const clean = pacienteCodigoInput.value.replace(/\D/g, '');
  if (clean !== ultimoCodigoBuscado.value) {
    limparDadosPacienteCarregado();
    paciente.value.prontuario = '';
  }
};

const onBlurProntuario = () => {
  const clean = paciente.value.prontuario.replace(/\D/g, '');
  if (clean && clean !== ultimoProntuarioBuscado.value) {
    buscarPacienteAghu(false);
  }
};

const onBlurCodigoPaciente = () => {
  const clean = pacienteCodigoInput.value.replace(/\D/g, '');
  if (clean && clean !== ultimoCodigoBuscado.value) {
    buscarPacienteAghu(true);
  }
};

const buscarPacienteAghu = async (porCodigo: boolean) => {
  const ident = porCodigo
    ? pacienteCodigoInput.value.replace(/\D/g, '')
    : paciente.value.prontuario.replace(/\D/g, '');
  if (!ident) return;
  buscandoPaciente.value = true;
  erroBuscaPaciente.value = '';
  try {
    const { data } = await api.get(`/api/outras-solicitacoes/aghu/paciente/${ident}`, {
      params: { incluir_cirurgias: false, por_codigo: porCodigo },
    });
    paciente.value.prontuario = data.prontuario || '';
    paciente.value.pac_codigo = data.pac_codigo ?? null;
    pacienteCodigoInput.value = data.pac_codigo ? String(data.pac_codigo) : '';
    paciente.value.nome = data.nome || '';
    paciente.value.possui_nome_social = Boolean(data.possui_nome_social);
    paciente.value.dt_nascimento = data.dt_nascimento || '';
    paciente.value.nome_mae = data.nome_mae || '';
    paciente.value.internado_ativo = Boolean(data.internado_ativo);
    paciente.value.unidade_internacao = data.unidade_internacao || '';
    if (data.leito_atual) {
      paciente.value.leito = data.leito_atual;
    }
    ultimoProntuarioBuscado.value = String(paciente.value.prontuario || '');
    ultimoCodigoBuscado.value = String(pacienteCodigoInput.value || '');
  } catch (error: any) {
    limparDadosPacienteCarregado();
    erroBuscaPaciente.value = error.response?.data?.detail || 'Paciente não encontrado no AGHU.';
  } finally {
    buscandoPaciente.value = false;
  }
};

const abrirModalPesquisaFonetica = () => {
  modalFonetica.value = { aberto: true, termo: '', buscando: false, pesquisado: false, resultados: [] };
};

const executarPesquisaFonetica = async () => {
  const q = modalFonetica.value.termo.trim();
  if (q.length < 3) return;
  modalFonetica.value.buscando = true;
  modalFonetica.value.pesquisado = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/aghu/pacientes/pesquisar', { params: { q } });
    modalFonetica.value.resultados = Array.isArray(data) ? data : [];
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro na pesquisa fonética.');
  } finally {
    modalFonetica.value.buscando = false;
  }
};

const selecionarPacienteDaFonetica = async (p: any) => {
  modalFonetica.value.aberto = false;
  if (p.prontuario) {
    paciente.value.prontuario = p.prontuario;
    await buscarPacienteAghu(false);
  } else if (p.pac_codigo) {
    pacienteCodigoInput.value = String(p.pac_codigo);
    await buscarPacienteAghu(true);
  }
};

// Bloco 2 — Procedimentos Cirúrgicos
const carregarProcedimentosAghu = async (espSeq: number | null, q: string) => {
  if (!espSeq) {
    procedimentosSugestoes.value = [];
    return;
  }
  buscandoProcs.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/aghu/procedimentos', {
      params: { esp_seq: espSeq, q },
    });
    procedimentosSugestoes.value = Array.isArray(data) ? data : [];
  } catch {
    procedimentosSugestoes.value = [];
  } finally {
    buscandoProcs.value = false;
  }
};

const abrirDropdownEspProc = (ev?: FocusEvent) => {
  dropdownEspProcAberto.value = true;
  espProcFiltroAtivo.value = false;
  const input = ev?.target as HTMLInputElement | null;
  if (input && espProcTexto.value) {
    setTimeout(() => input.select(), 0);
  }
};

const onInputEspProc = () => {
  espProcFiltroAtivo.value = true;
  dropdownEspProcAberto.value = true;
  procDraft.value.especialidade_seq = null;
  procDraft.value.selecionado = null;
  procBuscaTexto.value = '';
  procedimentosSugestoes.value = [];
};

const selecionarEspecialidadeProc = (e: any) => {
  procDraft.value.especialidade_seq = e.esp_seq;
  espProcTexto.value = formatarLabelEspecialidade(e);
  espProcFiltroAtivo.value = false;
  dropdownEspProcAberto.value = false;
  onChangeEspecialidadeProc();
};

const selecionarPrimeiraEspProc = () => {
  if (especialidadesProcFiltradas.value.length > 0) {
    selecionarEspecialidadeProc(especialidadesProcFiltradas.value[0]);
  }
};

const limparEspecialidadeProc = () => {
  procDraft.value.especialidade_seq = null;
  espProcTexto.value = '';
  espProcFiltroAtivo.value = false;
  procDraft.value.selecionado = null;
  procBuscaTexto.value = '';
  procedimentosSugestoes.value = [];
  dropdownEspProcAberto.value = true;
};

const onChangeEspecialidadeProc = () => {
  procDraft.value.selecionado = null;
  procBuscaTexto.value = '';
  carregarProcedimentosAghu(procDraft.value.especialidade_seq, '');
};

const abrirDropdownProcedimentos = () => {
  dropdownProcAberto.value = true;
  if (procedimentosSugestoes.value.length === 0 && procDraft.value.especialidade_seq) {
    carregarProcedimentosAghu(procDraft.value.especialidade_seq, procBuscaTexto.value);
  }
};

const onInputBuscaProcedimento = () => {
  procDraft.value.selecionado = null;
  dropdownProcAberto.value = true;
  clearTimeout(timerProc);
  timerProc = setTimeout(() => {
    carregarProcedimentosAghu(procDraft.value.especialidade_seq, procBuscaTexto.value);
  }, 280);
};

const selecionarProcedimentoDraft = (p: any) => {
  procDraft.value.selecionado = p;
  procBuscaTexto.value = `#${p.pci_seq} — ${p.descricao}`;
  dropdownProcAberto.value = false;
};

// CID autocomplete
const onInputBuscaCid = () => {
  procDraft.value.cid = null;
  dropdownCidAberto.value = true;
  clearTimeout(timerCid);
  const q = cidBuscaTexto.value.trim();
  if (q.length < 2) {
    cidsSugestoes.value = [];
    return;
  }
  timerCid = setTimeout(async () => {
    buscandoCids.value = true;
    try {
      const { data } = await api.get('/api/outras-solicitacoes/aghu/cids', { params: { q } });
      cidsSugestoes.value = Array.isArray(data) ? data : [];
    } catch {
      cidsSugestoes.value = [];
    } finally {
      buscandoCids.value = false;
    }
  }, 280);
};

const selecionarCidDraft = (cid: any) => {
  procDraft.value.cid = cid;
  cidBuscaTexto.value = `${cid.codigo} — ${cid.descricao}`;
  dropdownCidAberto.value = false;
};

const atualizarLabelLado = (item: any) => {
  const found = opcoesLado.value.find((l: any) => l.codigo === item.lado);
  item.lado_label = found ? found.label : '';
};

const adicionarProcedimento = () => {
  const p = procDraft.value.selecionado;
  if (!p) return;
  const espObj = especialidades.value.find(e => e.esp_seq === procDraft.value.especialidade_seq);
  const isPrincipal = procedimentosLista.value.length === 0 ? true : procDraft.value.principal;
  if (isPrincipal) {
    procedimentosLista.value.forEach(item => { item.principal = false; });
  }
  const ladoObj = opcoesLado.value.find((l: any) => l.codigo === procDraft.value.lado);
  procedimentosLista.value.push({
    principal: isPrincipal,
    especialidade_seq: procDraft.value.especialidade_seq,
    especialidade_sigla: espObj?.sigla || '',
    especialidade_nome: espObj?.nome || '',
    pci_seq: p.pci_seq,
    descricao: p.descricao,
    lado: procDraft.value.lado || '',
    lado_label: ladoObj ? ladoObj.label : '',
    contaminacao: p.contaminacao || '',
    regime_sus: p.regime_sus || '',
    tempo_minimo_hhmm: p.tempo_minimo_hhmm || '',
    tempo_minimo_min: p.tempo_minimo_min || 0,
    quantidade: 1,
    cid_seq: procDraft.value.cid?.seq ?? null,
    cid_codigo: procDraft.value.cid?.codigo || '',
    cid_descricao: procDraft.value.cid?.descricao || '',
  });
  procDraft.value.selecionado = null;
  procDraft.value.principal = false;
  procDraft.value.lado = '';
  procDraft.value.cid = null;
  procBuscaTexto.value = '';
  cidBuscaTexto.value = '';
  cidsSugestoes.value = [];
};

const definirProcedimentoPrincipal = (idx: number) => {
  procedimentosLista.value.forEach((p, i) => {
    p.principal = i === idx;
  });
};

const removerProcedimento = (idx: number) => {
  const eraPrincipal = procedimentosLista.value[idx]?.principal;
  procedimentosLista.value.splice(idx, 1);
  if (eraPrincipal && procedimentosLista.value.length > 0) {
    procedimentosLista.value[0].principal = true;
  }
  if (procedimentosLista.value.length === 0) {
    procDraft.value.principal = true;
  }
};

// Bloco 3 — Profissionais
const carregarProfissionaisAghu = async (unfSeq: number | null, q: string) => {
  if (!unfSeq) {
    profissionaisSugestoes.value = [];
    return;
  }
  buscandoProfs.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/aghu/profissionais', {
      params: { unf_seq: unfSeq, q },
    });
    profissionaisSugestoes.value = Array.isArray(data) ? data : [];
  } catch {
    profissionaisSugestoes.value = [];
  } finally {
    buscandoProfs.value = false;
  }
};

const abrirDropdownProfissionais = () => {
  dropdownProfAberto.value = true;
  if (cirurgia.value.unidade_cirurgica_seq) {
    carregarProfissionaisAghu(cirurgia.value.unidade_cirurgica_seq, profBuscaTexto.value);
  }
};

const onInputBuscaProfissional = () => {
  dropdownProfAberto.value = true;
  clearTimeout(timerProf);
  timerProf = setTimeout(() => {
    carregarProfissionaisAghu(cirurgia.value.unidade_cirurgica_seq, profBuscaTexto.value);
  }, 280);
};

const selecionarProfissional = (pf: any) => {
  const jaExiste = profissionaisLista.value.some(
    x => x.ser_matricula === pf.ser_matricula && x.ser_vin_codigo === pf.ser_vin_codigo && x.funcao_sigla === pf.funcao_sigla
  );
  if (jaExiste) {
    toast.info('Este profissional com esta função já foi adicionado.');
  } else {
    profissionaisLista.value.push({
      ...pf,
      responsavel: profissionaisLista.value.length === 0,
    });
  }
  profBuscaTexto.value = '';
  dropdownProfAberto.value = false;
};

const definirProfissionalResponsavel = (idx: number) => {
  profissionaisLista.value.forEach((pf, i) => {
    pf.responsavel = i === idx;
  });
};

const removerProfissional = (idx: number) => {
  const eraResp = profissionaisLista.value[idx]?.responsavel;
  profissionaisLista.value.splice(idx, 1);
  if (eraResp && profissionaisLista.value.length > 0) {
    profissionaisLista.value[0].responsavel = true;
  }
};

// Bloco 4 — Anestesias
const adicionarAnestesia = () => {
  const an = tiposAnestesia.value.find(a => a.tan_seq === anestesiaSelecionadaSeq.value);
  if (!an) return;
  if (anestesiasLista.value.some(x => x.tan_seq === an.tan_seq)) {
    toast.info('Este tipo de anestesia já está na lista.');
    return;
  }
  anestesiasLista.value.push({ ...an });
  anestesiaSelecionadaSeq.value = null;
};

// Bloco 5 — Solicitações Especiais
const adicionarSolicitacaoEspecial = () => {
  const nc = necessidadeDraftSelecionada.value;
  if (!nc) return;
  if (nc.exige_descricao && !solEspDraftDesc.value.trim()) {
    toast.warning(`O item "${nc.descricao}" exige preenchimento da descrição complementar.`);
    return;
  }
  solicitacoesEspeciaisLista.value.push({
    nci_seq: nc.nci_seq,
    necessidade_descricao: nc.descricao,
    exige_descricao: Boolean(nc.exige_descricao),
    descricao_complementar: solEspDraftDesc.value.trim(),
  });
  solEspDraftSeq.value = null;
  solEspDraftDesc.value = '';
};

// Validação e Envio
const validarAntesDeEnviar = (): boolean => {
  if (isObrig('unidadeCirurgica') && !cirurgia.value.unidade_cirurgica_seq) {
    toast.warning('Selecione a Unidade Cirúrgica (campo obrigatório).');
    return false;
  }
  if (isObrig('especialidade') && !cirurgia.value.especialidade_seq) {
    toast.warning('Selecione a Especialidade da cirurgia (campo obrigatório).');
    return false;
  }
  if (isObrig('dataAgendamento') && !cirurgia.value.data_cirurgia) {
    toast.warning('Informe a Data Cirurgia (campo obrigatório).');
    return false;
  }
  if (isObrig('horaControle') && !cirurgia.value.hora_inicio) {
    toast.warning('Informe a Hora Início (campo obrigatório).');
    return false;
  }
  if (isObrig('tempoPrevisto') && converterDuracaoParaMinutos(cirurgia.value.tempo_previsto) <= 0) {
    toast.warning('Informe um Tempo Previsto válido no formato HH:mm (ex.: 01:30).');
    return false;
  }
  if (isObrig('planoConvenio') && (cirurgia.value.convenio_codigo === null || cirurgia.value.plano_seq === null)) {
    toast.warning('Selecione o Convênio/Plano (campo obrigatório).');
    return false;
  }
  if (isObrig('origemPaciente') && !cirurgia.value.origem_paciente) {
    toast.warning('Selecione a Origem Paciente (campo obrigatório).');
    return false;
  }
  if (isObrig('caraterAtendimentoItens') && !cirurgia.value.carater_atendimento) {
    toast.warning('Selecione o Caráter de Atendimento (campo obrigatório).');
    return false;
  }
  if (isObrig('pesqPaciente') && (!paciente.value.prontuario || !paciente.value.nome)) {
    toast.warning('Pesquise e carregue um paciente válido no AGHU pelo Prontuário, Código ou Pesquisa Fonética.');
    return false;
  }
  if (procedimentosLista.value.length === 0) {
    toast.warning('Adicione pelo menos 1 procedimento no Bloco 2 (Procedimentos Cirúrgicos).');
    return false;
  }
  if (!procedimentosLista.value.some(p => p.principal)) {
    toast.warning('Marque 1 procedimento como Principal no Bloco 2.');
    return false;
  }
  if (procedimentosLista.value.some(p => !p.quantidade || Number(p.quantidade) < 1)) {
    toast.warning('A Quantidade de cada procedimento deve ser maior ou igual a 1.');
    return false;
  }
  if (profissionaisLista.value.length === 0) {
    toast.warning('Adicione pelo menos 1 profissional no Bloco 3 (Profissionais).');
    return false;
  }
  if (!profissionaisLista.value.some(p => p.responsavel)) {
    toast.warning('Marque 1 profissional como Responsável no Bloco 3.');
    return false;
  }
  return true;
};

const montarPayloadDados = () => {
  const unf = unidadesCirurgicas.value.find(u => u.unf_seq === cirurgia.value.unidade_cirurgica_seq);
  const esp = especialidades.value.find(e => e.esp_seq === cirurgia.value.especialidade_seq);
  const sala = salasUnidade.value.find(s => s.seqp === cirurgia.value.sala_seqp);
  const proj = projetosPesquisa.value.find(p => p.seq === cirurgia.value.projeto_pesquisa_seq);
  const conv = conveniosPlanos.value.find(c => c.cnv_codigo === cirurgia.value.convenio_codigo && c.plano_seq === cirurgia.value.plano_seq);
  const orig = opcoesOrigem.value.find((o: any) => o.codigo === cirurgia.value.origem_paciente);
  const car = opcoesCaraterPermitidas.value.find((c: any) => c.codigo === cirurgia.value.carater_atendimento);

  const payloadDados: Record<string, any> = {
    schema_versao: 2,
    paciente: { ...paciente.value },
    cirurgia: {
      ...cirurgia.value,
      unidade_cirurgica_sigla: unf?.sigla || '',
      unidade_cirurgica_nome: unf?.descricao || '',
      especialidade_sigla: esp?.sigla || '',
      especialidade_nome: esp?.nome || '',
      sala_nome: sala ? `${sala.seqp} — ${sala.nome}` : '',
      projeto_pesquisa_nome: proj ? `${proj.numero ? `${proj.numero} — ` : ''}${proj.nome}` : '',
      convenio_plano_descricao: conv?.label || '',
      origem_paciente_label: orig?.label || '',
      carater_atendimento_label: car?.label || '',
    },
    procedimentos: procedimentosLista.value.map(p => ({ ...p, quantidade: Number(p.quantidade) || 1 })),
    profissionais: profissionaisLista.value.map(p => ({ ...p })),
    anestesias: anestesiasLista.value.map(a => ({ ...a })),
    solicitacoes_especiais: solicitacoesEspeciaisLista.value.map(s => ({ ...s })),
    observacoes: observacoes.value.trim(),
  };
  if (vinculoSubstituicao.value.id) {
    payloadDados.substituicao_origem_id = vinculoSubstituicao.value.id;
  }
  return payloadDados;
};

const tentarEnviarSolicitacao = async () => {
  if (!validarAntesDeEnviar()) return;
  if (avisoTempoMinimo.value) {
    modalTempoMinimoAberto.value = true;
    return;
  }
  await executarEnvioSolicitacao();
};

const confirmarEnvioAposAlertaTempo = async () => {
  modalTempoMinimoAberto.value = false;
  await executarEnvioSolicitacao();
};

const executarEnvioSolicitacao = async () => {
  enviando.value = true;
  try {
    const dadosEstruturados = montarPayloadDados();
    const body = {
      categoria: props.categoria,
      prontuario: paciente.value.prontuario,
      nome_paciente: paciente.value.nome,
      especialidade: `${dadosEstruturados.cirurgia.especialidade_sigla} — ${dadosEstruturados.cirurgia.especialidade_nome}`.trim(),
      procedimento: '',
      perfil_executor: obterNomePerfilAtivo(),
      dados: dadosEstruturados,
    };

    const idSubVinculada = !editandoId.value ? vinculoSubstituicao.value.id : '';
    if (editandoId.value) {
      await api.put(`/api/outras-solicitacoes/${editandoId.value}`, body);
      toast.success(`Solicitação #${editandoId.value} atualizada com sucesso!`);
    } else {
      await api.post('/api/outras-solicitacoes', body);
      if (idSubVinculada) {
        toast.success(`Solicitação de ${tituloCategoria.value} concluída e vinculada à Substituição LEC #${idSubVinculada}! Alertas pendentes ativos em ambos os submenus.`);
      } else {
        toast.success(`Solicitação de Inclusão (${tituloCategoria.value}) enviada com sucesso!`);
      }
    }
    desvincularSubstituicao();
    resetarFormulario();
    await recarregarTudo();
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao salvar solicitação.');
  } finally {
    enviando.value = false;
  }
};

const resetarFormulario = () => {
  editandoId.value = null;
  cirurgia.value = criarCirurgiaInicial();
  espCirurgiaTexto.value = '';
  espCirurgiaFiltroAtivo.value = false;
  dropdownEspCirurgiaAberto.value = false;
  leitoFiltroAtivo.value = false;
  dropdownLeitoAberto.value = false;
  codigoConvenioInput.value = '';
  codigoPlanoInput.value = '';
  convenioPlanoChave.value = '';
  paciente.value = criarPacienteInicial();
  pacienteCodigoInput.value = '';
  ultimoProntuarioBuscado.value = '';
  ultimoCodigoBuscado.value = '';
  erroBuscaPaciente.value = '';
  salasUnidade.value = [];
  procDraft.value = { especialidade_seq: null, selecionado: null, principal: true, lado: '', cid: null };
  espProcTexto.value = '';
  espProcFiltroAtivo.value = false;
  dropdownEspProcAberto.value = false;
  procBuscaTexto.value = '';
  procedimentosSugestoes.value = [];
  cidBuscaTexto.value = '';
  cidsSugestoes.value = [];
  procedimentosLista.value = [];
  profBuscaTexto.value = '';
  profissionaisSugestoes.value = [];
  profissionaisLista.value = [];
  anestesiaSelecionadaSeq.value = null;
  anestesiasLista.value = [];
  solEspDraftSeq.value = null;
  solEspDraftDesc.value = '';
  solicitacoesEspeciaisLista.value = [];
  observacoes.value = '';
};

const desvincularSubstituicao = () => {
  vinculoSubstituicao.value = { id: '', prontuario: '' };
  if (route.query.origem_substituicao || route.query.prontuario) {
    router.replace({ path: route.path });
  }
};

const aplicarContextoSubstituicaoDaRota = async () => {
  const origemId = String(route.query.origem_substituicao || '').trim();
  const prontQuery = String(route.query.prontuario || '').trim();
  if (!origemId || editandoId.value) return;
  vinculoSubstituicao.value = { id: origemId, prontuario: prontQuery };
  if (prontQuery) {
    const clean = prontQuery.replace(/\D/g, '') || prontQuery;
    if (clean !== ultimoProntuarioBuscado.value || !paciente.value.nome) {
      paciente.value.prontuario = clean;
      await buscarPacienteAghu(false);
    }
  }
};

const cancelarEdicao = () => {
  resetarFormulario();
};

const limparFormulario = () => {
  desvincularSubstituicao();
  resetarFormulario();
  toast.info('Formulário limpo.');
};

const iniciarEdicao = async (item: any) => {
  resetarFormulario();
  editandoId.value = item.id;

  const d = item.dados || {};
  vinculoSubstituicao.value = {
    id: d.substituicao_origem_id || '',
    prontuario: '',
  };
  if (d.schema_versao === 2) {
    const c = d.cirurgia || {};
    cirurgia.value = {
      unidade_cirurgica_seq: c.unidade_cirurgica_seq ?? null,
      especialidade_seq: c.especialidade_seq ?? null,
      data_cirurgia: c.data_cirurgia || '',
      hora_inicio: c.hora_inicio || '',
      tempo_previsto: c.tempo_previsto || '',
      sala_seqp: c.sala_seqp ?? null,
      projeto_pesquisa_seq: c.projeto_pesquisa_seq ?? null,
      convenio_codigo: c.convenio_codigo ?? null,
      plano_seq: c.plano_seq ?? null,
      origem_paciente: c.origem_paciente || '',
      carater_atendimento: c.carater_atendimento || (props.categoria === 'INTERNADO' ? 'ELT' : ''),
      mutirao: c.mutirao ?? null,
    };
    if (c.convenio_codigo !== null && c.convenio_codigo !== undefined && c.plano_seq !== null && c.plano_seq !== undefined) {
      codigoConvenioInput.value = String(c.convenio_codigo);
      codigoPlanoInput.value = String(c.plano_seq);
      convenioPlanoChave.value = `${c.convenio_codigo}:${c.plano_seq}`;
    }
    const p = d.paciente || {};
    paciente.value = {
      prontuario: p.prontuario || item.prontuario || '',
      pac_codigo: p.pac_codigo ?? null,
      nome: p.nome || item.nome_paciente || '',
      possui_nome_social: Boolean(p.possui_nome_social),
      dt_nascimento: p.dt_nascimento || '',
      nome_mae: p.nome_mae || '',
      leito: p.leito || '',
      internado_ativo: Boolean(p.internado_ativo),
      unidade_internacao: p.unidade_internacao || '',
    };
    pacienteCodigoInput.value = p.pac_codigo ? String(p.pac_codigo) : '';
    ultimoProntuarioBuscado.value = String(paciente.value.prontuario || '');
    ultimoCodigoBuscado.value = String(pacienteCodigoInput.value || '');

    procedimentosLista.value = (d.procedimentos || []).map((x: any) => ({ ...x }));
    profissionaisLista.value = (d.profissionais || []).map((x: any) => ({ ...x }));
    anestesiasLista.value = (d.anestesias || []).map((x: any) => ({ ...x }));
    solicitacoesEspeciaisLista.value = (d.solicitacoes_especiais || []).map((x: any) => ({ ...x }));
    observacoes.value = d.observacoes || '';

    procDraft.value.especialidade_seq = c.especialidade_seq ?? null;
    procDraft.value.principal = procedimentosLista.value.length === 0;

    if (c.especialidade_seq) {
      const espEdit = especialidades.value.find(e => e.esp_seq === c.especialidade_seq);
      const labelEspEdit = espEdit
        ? formatarLabelEspecialidade(espEdit)
        : [c.especialidade_sigla, c.especialidade_nome].filter(Boolean).join(' — ');
      espCirurgiaTexto.value = labelEspEdit;
      espProcTexto.value = labelEspEdit;
    }

    if (c.unidade_cirurgica_seq) {
      await carregarSalasDaUnidade(c.unidade_cirurgica_seq);
    }
    if (c.especialidade_seq) {
      await carregarProcedimentosAghu(c.especialidade_seq, '');
    }
  } else {
    // Registro legado v1: carrega o prontuário no AGHU para completar os dados v2
    paciente.value.prontuario = item.prontuario || '';
    observacoes.value = d.observacoes || '';
    if (item.prontuario) {
      await buscarPacienteAghu(false);
    }
    toast.info('Solicitação criada no formato antigo: complete os blocos do AGHU para atualizar.');
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
};

// Ações do modal Formulário Cirurgias / PDT
const abrirModalFormularioAghu = () => {
  modalFormularioAghu.value = {
    aberto: true,
    etapa: 'PERGUNTA',
    analisando: false,
    aplicando: false,
    erro: '',
    resultado: null,
  };
};

const fecharModalFormularioAghu = () => {
  modalFormularioAghu.value.aberto = false;
};

const onSelecionarArquivoHtmlAghu = async (ev: Event) => {
  const input = ev.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  modalFormularioAghu.value.analisando = true;
  modalFormularioAghu.value.erro = '';
  modalFormularioAghu.value.resultado = null;
  try {
    const htmlContent = await file.text();
    const { data } = await api.post('/api/outras-solicitacoes/aghu/formulario/analisar-html', {
      html_content: htmlContent,
      filename: file.name,
    });
    modalFormularioAghu.value.resultado = data;
  } catch (error: any) {
    modalFormularioAghu.value.erro = error.response?.data?.detail || 'Erro ao analisar o arquivo HTML do AGHU.';
  } finally {
    modalFormularioAghu.value.analisando = false;
    input.value = '';
  }
};

const aplicarAtualizacoesHtmlAghu = async () => {
  if (!modalFormularioAghu.value.resultado?.schema_extraido) return;
  modalFormularioAghu.value.aplicando = true;
  try {
    const { data } = await api.post('/api/outras-solicitacoes/aghu/formulario/aplicar-html', {
      schema_extraido: modalFormularioAghu.value.resultado.schema_extraido,
    });
    formularioSchema.value = data;
    toast.success('Formulário atualizado com sucesso a partir do código-fonte do AGHU!');
    modalFormularioAghu.value.aberto = false;
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao aplicar atualizações ao formulário.');
  } finally {
    modalFormularioAghu.value.aplicando = false;
  }
};

const restaurarPadraoFormularioAghu = async () => {
  modalFormularioAghu.value.aplicando = true;
  try {
    const { data } = await api.post('/api/outras-solicitacoes/aghu/formulario/restaurar-padrao');
    formularioSchema.value = data;
    modalFormularioAghu.value.resultado = null;
    toast.success('Schema padrão do AGHUx 10.65.150 restaurado.');
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao restaurar padrão.');
  } finally {
    modalFormularioAghu.value.aplicando = false;
  }
};

// Ações de Acompanhamento (Detalhes, Aprovar/Rejeitar, Solicitar Exclusão)
const abrirModalDetalhes = (item: any) => {
  modalDetalhes.value = { aberto: true, item };
};

const abrirModalResposta = (item: any, decisao: 'APROVAR' | 'REJEITAR') => {
  modalResposta.value = { aberto: true, item, decisao, justificativa: '' };
};

const confirmarResposta = async () => {
  if (!modalResposta.value.item) return;
  if (modalResposta.value.decisao === 'REJEITAR' && !modalResposta.value.justificativa.trim()) {
    toast.warning('Informe o motivo da rejeição.');
    return;
  }
  processandoAcao.value = true;
  try {
    await api.post(`/api/outras-solicitacoes/${modalResposta.value.item.id}/responder`, {
      decisao: modalResposta.value.decisao,
      justificativa: modalResposta.value.justificativa,
      perfil_executor: obterNomePerfilAtivo(),
    });
    toast.success(
      modalResposta.value.decisao === 'APROVAR'
        ? 'Solicitação aprovada com sucesso!'
        : 'Solicitação rejeitada.'
    );
    modalResposta.value.aberto = false;
    await carregarSolicitacoes();
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao responder solicitação.');
  } finally {
    processandoAcao.value = false;
  }
};

const abrirModalExclusao = (item: any) => {
  modalExclusao.value = { aberto: true, item, justificativa: '' };
};

const confirmarSolicitarExclusao = async () => {
  if (!modalExclusao.value.item) return;
  if (!modalExclusao.value.justificativa.trim()) {
    toast.warning('Informe o motivo da solicitação de exclusão.');
    return;
  }
  processandoAcao.value = true;
  try {
    await api.post(`/api/outras-solicitacoes/${modalExclusao.value.item.id}/solicitar-exclusao`, {
      justificativa: modalExclusao.value.justificativa,
      perfil_executor: obterNomePerfilAtivo(),
    });
    toast.success('Solicitação de exclusão enviada e registrada em Solicitações Pendentes!');
    modalExclusao.value.aberto = false;
    subAbaAtiva.value = 'PENDENTES';
    await carregarSolicitacoes();
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao solicitar exclusão.');
  } finally {
    processandoAcao.value = false;
  }
};

watch(() => props.categoria, async () => {
  resetarFormulario();
  vinculoSubstituicao.value = { id: '', prontuario: '' };
  subAbaAtiva.value = 'PENDENTES';
  filtroBusca.value = '';
  await recarregarTudo();
  await aplicarContextoSubstituicaoDaRota();
});

watch(
  () => [route.query.origem_substituicao, route.query.prontuario],
  ([orig]) => {
    if (orig && !editandoId.value) {
      aplicarContextoSubstituicaoDaRota();
    }
  }
);

onMounted(async () => {
  await recarregarTudo();
  await aplicarContextoSubstituicaoDaRota();
});
</script>
