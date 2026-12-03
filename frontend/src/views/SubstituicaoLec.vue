<template>
  <div class="space-y-6">
    <!-- Cabeçalho da Página -->
    <div class="bg-white p-4 rounded-xl border border-gray-200 shadow-xs flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <div class="flex items-center space-x-2 flex-wrap">
          <h1 class="text-xl font-bold text-gray-800">
            Solicitações de Substituição LEC
          </h1>
          <span class="px-2.5 py-0.5 bg-purple-100 text-purple-800 text-xs font-bold rounded-full border border-purple-200">
            Substituição LEC
          </span>
        </div>
        <p class="text-xs text-gray-500 mt-1">
          Solicite a substituição de um paciente agendado da LEC por outro paciente da LEC (com Aviso Cirúrgico no Sistema LEC) ou por paciente em solicitação de Urgência ou de Internado.
        </p>
      </div>

      <button
        type="button"
        @click="carregarSolicitacoes"
        :disabled="loading"
        class="inline-flex items-center space-x-1.5 px-3 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs rounded-lg border border-slate-200 transition cursor-pointer self-start md:self-auto"
        title="Recarrega a lista de solicitações pendentes e concluídas (sem apagar o que você digitou no formulário)"
      >
        <span>{{ loading ? '⏳' : '🔄' }}</span>
        <span>Atualizar Lista</span>
      </button>
    </div>

    <!-- SEÇÃO 1: Nova Solicitação de Substituição LEC -->
    <Card>
      <div class="space-y-4">
        <div class="flex items-center justify-between flex-wrap gap-2 border-b border-gray-100 pb-3">
          <div>
            <h2 class="text-base font-bold text-gray-800">
              {{ editandoId
                ? `✏️ Editando Solicitação de Substituição Pendente #${editandoId}`
                : 'Nova Solicitação de Substituição LEC' }}
            </h2>
            <p class="text-xs text-gray-500 mt-0.5">
              Informe o prontuário do paciente a ser substituído (puxando os dados e procedimentos agendados no AGHU) e o prontuário do paciente substituto.
            </p>
          </div>
          <div class="flex items-center gap-2">
            <button
              v-if="!editandoId"
              type="button"
              @click="limparFormulario"
              class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-300 text-xs font-semibold cursor-pointer transition"
              title="Limpa todos os campos preenchidos neste formulário"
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

        <!-- Aviso em Destaque sobre as origens possíveis do paciente substituto -->
        <div class="p-3 rounded-xl bg-indigo-50 border border-indigo-200 text-xs text-indigo-950 flex items-start space-x-2.5">
          <span class="text-base leading-none">ℹ️</span>
          <div>
            <strong>Como funciona:</strong> o <strong>paciente a ser substituído</strong> deve estar na <strong>LEC</strong>. O <strong>paciente substituto</strong> pode ser outro paciente da <strong>LEC</strong> (caso principal, exigindo Aviso Cirúrgico já preenchido no Sistema LEC) ou um paciente em solicitação de <strong>Urgência</strong> ou de <strong>Internado</strong> (nestes dois casos, após concluir esta solicitação você será redirecionado automaticamente para preencher também a solicitação complementar).
          </div>
        </div>

        <form @submit.prevent="enviarSolicitacao" class="space-y-5">
          <!-- BLOCO 1: Paciente a ser Substituído (Predecessor da LEC) -->
          <div class="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            <div class="flex items-center space-x-2">
              <span class="px-2 py-0.5 rounded bg-rose-600 text-white text-[10px] font-extrabold uppercase">1</span>
              <h3 class="text-sm font-bold text-slate-900">Paciente a ser Substituído (Predecessor — LEC)</h3>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
              <div class="md:col-span-4 form-group">
                <label class="form-label font-semibold text-xs">
                  Prontuário do Paciente a ser Substituído <span class="text-red-500">*</span>
                </label>
                <div class="flex space-x-2">
                  <input
                    v-model="form.substituido_prontuario"
                    type="text"
                    required
                    placeholder="Digite o nº do prontuário..."
                    class="form-control text-xs bg-white"
                    @input="onInputSubstituido"
                    @keydown.enter.prevent="buscarSubstituidoAghu"
                    @blur="onBlurSubstituido"
                  />
                  <Button
                    type="button"
                    variant="info"
                    @click="buscarSubstituidoAghu"
                    :disabled="buscandoSubstituido || !form.substituido_prontuario.trim()"
                  >
                    {{ buscandoSubstituido ? 'Buscando...' : 'Buscar AGHU' }}
                  </Button>
                </div>
              </div>

              <div class="md:col-span-4 form-group">
                <label class="form-label font-semibold text-xs">
                  Nome do Paciente <span class="text-red-500">*</span>
                </label>
                <input
                  :value="form.substituido_nome"
                  type="text"
                  readonly
                  tabindex="-1"
                  placeholder="Preenchido automaticamente pelo AGHU..."
                  class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                />
              </div>

              <div class="md:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">Data de Nascimento</label>
                <input
                  :value="formatarData(form.substituido_dt_nascimento)"
                  type="text"
                  readonly
                  tabindex="-1"
                  placeholder="—"
                  class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                />
              </div>

              <div class="md:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">Nome da Mãe</label>
                <input
                  :value="form.substituido_nome_mae"
                  type="text"
                  readonly
                  tabindex="-1"
                  placeholder="—"
                  class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                />
              </div>
            </div>

            <div v-if="erroSubstituido" class="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-900">
              ⚠️ {{ erroSubstituido }}
            </div>

            <!-- Procedimentos Agendados no AGHU (>= hoje) para o Paciente Substituído -->
            <div v-if="substituidoBuscado" class="pt-2 border-t border-slate-200 space-y-2.5">
              <div class="flex items-center justify-between flex-wrap gap-2">
                <span class="text-xs font-bold text-slate-800">
                  Procedimento(s) agendado(s) no AGHU (data atual ou posterior):
                </span>
                <span
                  v-if="cirurgiasSubstituido.length > 0"
                  class="text-[11px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200"
                >
                  {{ cirurgiasSubstituido.length }} procedimento(s) encontrado(s)
                </span>
              </div>

              <!-- Caso NÃO exista procedimento agendado no AGHU: informa claramente e permite prosseguir -->
              <div
                v-if="cirurgiasSubstituido.length === 0"
                class="p-3 rounded-xl bg-amber-50 border border-amber-300 text-xs text-amber-950"
              >
                <div class="font-bold flex items-center space-x-1.5">
                  <span>⚠️</span>
                  <span>Não há procedimento agendado no AGHU (para hoje ou data posterior) para este paciente.</span>
                </div>
              </div>

              <!-- Caso EXISTA 1 ou mais procedimentos agendados no AGHU -->
              <div v-else class="space-y-2">
                <p v-if="cirurgiasSubstituido.length > 1" class="text-[11px] font-semibold text-indigo-800">
                  Há mais de um procedimento agendado para este prontuário. Selecione abaixo qual procedimento será substituído:
                </p>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                  <label
                    v-for="crg in cirurgiasSubstituido"
                    :key="crg.crg_seq"
                    class="p-3 rounded-xl border-2 cursor-pointer transition flex items-start space-x-2.5"
                    :class="crgSeqSelecionado === crg.crg_seq
                      ? 'bg-indigo-50 border-indigo-500 shadow-xs'
                      : 'bg-white border-slate-200 hover:border-indigo-300'"
                  >
                    <input
                      type="radio"
                      name="cirurgiaSubstituida"
                      :value="crg.crg_seq"
                      v-model="crgSeqSelecionado"
                      class="mt-1 h-4 w-4 text-indigo-600"
                    />
                    <div class="flex-1 text-xs space-y-1 min-w-0">
                      <div class="flex items-center justify-between gap-2 flex-wrap">
                        <span class="font-mono font-extrabold text-indigo-900 bg-indigo-100 px-1.5 py-0.5 rounded text-[10.5px]">
                          ID Proc.: #{{ crg.procedimento_id ?? '—' }}
                        </span>
                        <span class="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-blue-100 text-blue-800 border border-blue-200 uppercase">
                          {{ crg.status }}
                        </span>
                      </div>
                      <div class="font-bold text-gray-900 leading-snug break-words">
                        {{ crg.procedimento_nome }}
                      </div>
                      <div class="text-[11px] text-teal-800 font-semibold">
                        Especialidade: {{ crg.especialidade_sigla ? `${crg.especialidade_sigla} — ` : '' }}{{ crg.especialidade_nome || 'Não informada' }}
                      </div>
                      <div class="text-[11px] text-gray-600 font-mono flex items-center gap-3 flex-wrap">
                        <span>📅 Data: <strong>{{ formatarData(crg.data) }}</strong></span>
                        <span>⏰ Horário: <strong>{{ crg.horario || 'Não informado' }}</strong></span>
                        <span class="text-[10px] text-gray-400">(Cirurgia AGHU #{{ crg.crg_seq }})</span>
                      </div>
                    </div>
                  </label>
                </div>
              </div>
            </div>
          </div>

          <!-- BLOCO 2: Paciente Substituto -->
          <div
            class="p-4 rounded-xl border space-y-3 transition-colors"
            :class="form.tipo_substituto === 'URGENCIA'
              ? 'bg-rose-50/40 border-rose-200'
              : (form.tipo_substituto === 'INTERNADO'
                  ? 'bg-sky-50/50 border-sky-200'
                  : 'bg-emerald-50/50 border-emerald-200')"
          >
            <div class="flex items-center justify-between flex-wrap gap-2">
              <div class="flex items-center space-x-2">
                <span
                  class="px-2 py-0.5 rounded text-white text-[10px] font-extrabold uppercase"
                  :class="form.tipo_substituto === 'URGENCIA'
                    ? 'bg-rose-700'
                    : (form.tipo_substituto === 'INTERNADO' ? 'bg-sky-700' : 'bg-emerald-700')"
                >2</span>
                <h3
                  class="text-sm font-bold"
                  :class="form.tipo_substituto === 'URGENCIA'
                    ? 'text-rose-950'
                    : (form.tipo_substituto === 'INTERNADO' ? 'text-sky-950' : 'text-emerald-950')"
                >
                  Paciente Substituto
                </h3>
              </div>
              <span
                class="px-2.5 py-0.5 rounded-full text-[10.5px] font-bold border"
                :class="form.tipo_substituto === 'URGENCIA'
                  ? 'bg-rose-100 text-rose-900 border-rose-300'
                  : (form.tipo_substituto === 'INTERNADO'
                      ? 'bg-sky-100 text-sky-900 border-sky-300'
                      : 'bg-emerald-100 text-emerald-900 border-emerald-300')"
              >
                {{ form.tipo_substituto === 'URGENCIA'
                  ? '🚨 Substituto em Solicitação de Urgência'
                  : (form.tipo_substituto === 'INTERNADO'
                      ? '🏥 Substituto em Solicitação de Internado'
                      : '✓ Aviso Cirúrgico já deve estar feito no Sistema LEC') }}
              </span>
            </div>

            <!-- Seletor da Origem do Paciente Substituto -->
            <div class="space-y-1.5">
              <label class="form-label font-semibold text-xs text-slate-800">
                Origem do Paciente Substituto <span class="text-red-500">*</span>
              </label>
              <div class="grid grid-cols-1 md:grid-cols-3 gap-2.5">
                <label
                  class="p-2.5 rounded-xl border-2 cursor-pointer transition flex items-start space-x-2.5 bg-white"
                  :class="form.tipo_substituto === 'LEC'
                    ? 'border-emerald-600 bg-emerald-50/70 shadow-xs'
                    : 'border-slate-200 hover:border-emerald-300'"
                >
                  <input
                    type="radio"
                    name="tipoSubstituto"
                    value="LEC"
                    v-model="form.tipo_substituto"
                    @change="onChangeTipoSubstituto"
                    class="mt-0.5 h-4 w-4 text-emerald-600"
                  />
                  <div class="text-xs leading-snug">
                    <div class="font-extrabold text-emerald-950">Paciente da LEC <span class="text-[10px] font-semibold text-emerald-700">(Principal)</span></div>
                    <div class="text-[10.5px] text-gray-600 mt-0.5">Aviso Cirúrgico já realizado no Sistema LEC.</div>
                  </div>
                </label>

                <label
                  class="p-2.5 rounded-xl border-2 cursor-pointer transition flex items-start space-x-2.5 bg-white"
                  :class="form.tipo_substituto === 'URGENCIA'
                    ? 'border-rose-600 bg-rose-50/70 shadow-xs'
                    : 'border-slate-200 hover:border-rose-300'"
                >
                  <input
                    type="radio"
                    name="tipoSubstituto"
                    value="URGENCIA"
                    v-model="form.tipo_substituto"
                    @change="onChangeTipoSubstituto"
                    class="mt-0.5 h-4 w-4 text-rose-600"
                  />
                  <div class="text-xs leading-snug">
                    <div class="font-extrabold text-rose-950">Paciente em Solicitação de Urgência</div>
                    <div class="text-[10.5px] text-gray-600 mt-0.5">Redireciona para preencher a Solicitação de Urgência.</div>
                  </div>
                </label>

                <label
                  class="p-2.5 rounded-xl border-2 cursor-pointer transition flex items-start space-x-2.5 bg-white"
                  :class="form.tipo_substituto === 'INTERNADO'
                    ? 'border-sky-600 bg-sky-50/70 shadow-xs'
                    : 'border-slate-200 hover:border-sky-300'"
                >
                  <input
                    type="radio"
                    name="tipoSubstituto"
                    value="INTERNADO"
                    v-model="form.tipo_substituto"
                    @change="onChangeTipoSubstituto"
                    class="mt-0.5 h-4 w-4 text-sky-600"
                  />
                  <div class="text-xs leading-snug">
                    <div class="font-extrabold text-sky-950">Paciente em Solicitação de Internado</div>
                    <div class="text-[10.5px] text-gray-600 mt-0.5">Redireciona para preencher a Solicitação de Internado.</div>
                  </div>
                </label>
              </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
              <div class="md:col-span-4 form-group">
                <label class="form-label font-semibold text-xs">
                  Prontuário do Paciente Substituto <span class="text-red-500">*</span>
                </label>
                <div class="flex space-x-2">
                  <input
                    v-model="form.substituto_prontuario"
                    type="text"
                    required
                    placeholder="Digite o nº do prontuário..."
                    class="form-control text-xs bg-white"
                    @input="onInputSubstituto"
                    @keydown.enter.prevent="buscarSubstitutoAghu"
                    @blur="onBlurSubstituto"
                  />
                  <Button
                    type="button"
                    variant="info"
                    @click="buscarSubstitutoAghu"
                    :disabled="buscandoSubstituto || !form.substituto_prontuario.trim()"
                  >
                    {{ buscandoSubstituto ? 'Buscando...' : 'Buscar AGHU' }}
                  </Button>
                </div>
              </div>

              <div class="md:col-span-4 form-group">
                <label class="form-label font-semibold text-xs">
                  Nome do Paciente Substituto <span class="text-red-500">*</span>
                </label>
                <input
                  :value="form.substituto_nome"
                  type="text"
                  readonly
                  tabindex="-1"
                  placeholder="Preenchido automaticamente pelo AGHU..."
                  class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                />
              </div>

              <div class="md:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">Data de Nascimento</label>
                <input
                  :value="formatarData(form.substituto_dt_nascimento)"
                  type="text"
                  readonly
                  tabindex="-1"
                  placeholder="—"
                  class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                />
              </div>

              <div class="md:col-span-2 form-group">
                <label class="form-label font-semibold text-xs">Nome da Mãe</label>
                <input
                  :value="form.substituto_nome_mae"
                  type="text"
                  readonly
                  tabindex="-1"
                  placeholder="—"
                  class="form-control text-xs bg-slate-100 text-gray-700 cursor-not-allowed"
                />
              </div>
            </div>

            <div v-if="erroSubstituto" class="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-900">
              ⚠️ {{ erroSubstituto }}
            </div>

            <!-- Detecção automática de Solicitações de Urgência/Internado pré-existentes para o paciente substituto -->
            <div v-if="form.tipo_substituto !== 'LEC' && buscandoComplementaresExistentes" class="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-600 flex items-center space-x-2">
              <span>⏳</span>
              <span>Verificando se já existe Solicitação de {{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }} cadastrada para este paciente substituto...</span>
            </div>

            <div
              v-else-if="form.tipo_substituto !== 'LEC' && solicitacoesComplementaresExistentes.length > 0"
              class="p-3.5 rounded-xl bg-indigo-50/80 border-2 border-indigo-300 space-y-2.5 text-xs"
            >
              <div class="flex items-start space-x-2 text-indigo-950">
                <span class="text-base leading-none">🔎</span>
                <div class="space-y-0.5">
                  <div class="font-extrabold">
                    {{ solicitacoesComplementaresExistentes.length === 1
                      ? `Já existe 1 Solicitação de ${form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado'} cadastrada para este paciente!`
                      : `Já existem ${solicitacoesComplementaresExistentes.length} Solicitações de ${form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado'} cadastradas para este paciente!` }}
                  </div>
                  <p class="text-[11px] text-indigo-900 leading-snug">
                    Selecione abaixo a solicitação já enviada para <strong>vincular diretamente</strong> (sem redirecionamento e sem duplicar o cadastro), ou escolha preencher uma nova solicitação caso se trate de outro procedimento/data:
                  </p>
                </div>
              </div>

              <div class="space-y-2">
                <label
                  v-for="sol in solicitacoesComplementaresExistentes"
                  :key="sol.id"
                  class="p-2.5 rounded-lg border-2 bg-white cursor-pointer transition flex items-start space-x-2.5"
                  :class="modoSolicitacaoComplementar === 'EXISTENTE' && solicitacaoComplementarSelecionadaId === sol.id
                    ? 'border-indigo-600 bg-indigo-50/40 shadow-2xs'
                    : 'border-slate-200 hover:border-indigo-300'"
                >
                  <input
                    type="radio"
                    name="escolhaComplementar"
                    :checked="modoSolicitacaoComplementar === 'EXISTENTE' && solicitacaoComplementarSelecionadaId === sol.id"
                    @change="selecionarComplementarExistente(sol.id)"
                    class="mt-0.5 h-4 w-4 text-indigo-600"
                  />
                  <div class="flex-1 min-w-0 space-y-0.5">
                    <div class="flex items-center gap-1.5 flex-wrap">
                      <span class="font-mono font-extrabold text-indigo-900 bg-indigo-100 px-1.5 py-0.5 rounded text-[10.5px]">
                        #{{ sol.id }}
                      </span>
                      <span
                        class="px-1.5 py-0.5 rounded-full text-[9.5px] font-extrabold uppercase border"
                        :class="getStatusBadgeClass(sol.status)"
                      >
                        {{ sol.status }}
                      </span>
                      <span v-if="sol.carater_atendimento_label" class="px-1.5 py-0.5 rounded-full text-[9.5px] font-bold bg-slate-100 text-slate-700 border border-slate-200">
                        {{ sol.carater_atendimento_label }}
                      </span>
                      <span
                        v-if="sol.substituicao_origem_id && sol.substituicao_origem_id !== editandoId"
                        class="px-1.5 py-0.5 rounded-full text-[9.5px] font-bold bg-amber-100 text-amber-900 border border-amber-300"
                      >
                        Já vinculada à Substituição #{{ sol.substituicao_origem_id }}
                      </span>
                    </div>
                    <div class="font-bold text-gray-900 leading-snug">
                      {{ sol.procedimento || 'Procedimento não informado' }}
                    </div>
                    <div class="text-[11px] text-gray-600 flex flex-wrap gap-x-3 gap-y-0.5">
                      <span v-if="sol.especialidade"><strong>Esp.:</strong> {{ sol.especialidade }}</span>
                      <span v-if="sol.data_cirurgia" class="font-mono">
                        📅 {{ formatarData(sol.data_cirurgia) }}{{ sol.hora_inicio ? ` às ${sol.hora_inicio}` : '' }}
                      </span>
                      <span v-if="sol.unidade_cirurgica_nome">{{ sol.unidade_cirurgica_nome }}</span>
                      <span class="text-gray-400">Enviada em {{ formatarDataHora(sol.data_criacao) }}</span>
                    </div>
                  </div>
                </label>

                <label
                  class="p-2.5 rounded-lg border-2 bg-white cursor-pointer transition flex items-start space-x-2.5"
                  :class="modoSolicitacaoComplementar === 'NOVA'
                    ? 'border-amber-500 bg-amber-50/50 shadow-2xs'
                    : 'border-slate-200 hover:border-amber-300'"
                >
                  <input
                    type="radio"
                    name="escolhaComplementar"
                    :checked="modoSolicitacaoComplementar === 'NOVA'"
                    @change="selecionarNovaComplementar"
                    class="mt-0.5 h-4 w-4 text-amber-600"
                  />
                  <div class="text-xs leading-snug">
                    <div class="font-bold text-slate-900">
                      ➕ Não, vou preencher uma nova Solicitação de {{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }}
                    </div>
                    <div class="text-[10.5px] text-gray-600">
                      Ao concluir esta Substituição LEC, você será redirecionado para cadastrar uma nova solicitação.
                    </div>
                  </div>
                </label>
              </div>
            </div>

            <!-- Confirmação condicional (Aviso Cirúrgico LEC, Vínculo Direto Pré-existente ou Ciência de Nova Solicitação Complementar) + Justificativa Obrigatória -->
            <div class="pt-2 border-t border-slate-200 space-y-2.5">
              <label
                v-if="form.tipo_substituto === 'LEC'"
                class="flex items-start space-x-2.5 p-2.5 rounded-lg bg-white border border-emerald-300 cursor-pointer"
              >
                <input
                  v-model="form.aviso_cirurgico_confirmado"
                  type="checkbox"
                  required
                  class="mt-0.5 h-4 w-4 text-emerald-600 rounded"
                />
                <span class="text-xs font-semibold text-emerald-950">
                  Confirmo que o procedimento cirúrgico deste paciente substituto já teve o <strong>Aviso Cirúrgico realizado no Sistema LEC</strong>.
                </span>
              </label>

              <div
                v-else-if="usandoComplementarExistente"
                class="p-3 rounded-xl bg-emerald-50 border border-emerald-300 text-xs text-emerald-950 flex items-start space-x-2"
              >
                <span class="text-base leading-none">🔗</span>
                <div>
                  <strong>Vínculo direto com solicitação já cadastrada:</strong> ao concluir abaixo, esta Substituição LEC será vinculada automaticamente à Solicitação de <strong>{{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }} #{{ solicitacaoComplementarSelecionadaId }}</strong>, sem necessidade de preenchê-la novamente e sem redirecionamento (mantendo alertas ativos nos submenus com pendência).
                </div>
              </div>

              <div
                v-else
                class="p-3 rounded-xl border space-y-2.5"
                :class="form.tipo_substituto === 'URGENCIA'
                  ? 'bg-rose-50 border-rose-300 text-rose-950'
                  : 'bg-sky-50 border-sky-300 text-sky-950'"
              >
                <div class="flex items-start space-x-2 text-xs">
                  <span class="text-base leading-none">⚠️</span>
                  <div class="space-y-1">
                    <div class="font-extrabold">
                      Atenção — Fluxo em duas etapas obrigatório ({{ form.tipo_substituto === 'URGENCIA' ? 'Substituição LEC + Urgência' : 'Substituição LEC + Internado' }}):
                    </div>
                    <p class="leading-relaxed">
                      Como o paciente substituto é de <strong>{{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }}</strong>, você precisa concluir esta <strong>Solicitação de Substituição LEC</strong> e, em seguida, preencher e enviar também a <strong>Solicitação de {{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }}</strong>.
                      <span v-if="!editandoId"> Ao concluir abaixo, você será redirecionado automaticamente para o submenu <strong>{{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }}</strong> com os dados do paciente substituto pré-carregados. Concluídas ambas as solicitações, será gerado alerta nos dois submenus utilizados.</span>
                    </p>
                  </div>
                </div>

                <label
                  class="flex items-start space-x-2.5 p-2.5 rounded-lg bg-white border cursor-pointer"
                  :class="form.tipo_substituto === 'URGENCIA' ? 'border-rose-300' : 'border-sky-300'"
                >
                  <input
                    v-model="form.ciencia_solicitacao_complementar"
                    type="checkbox"
                    required
                    class="mt-0.5 h-4 w-4 rounded"
                    :class="form.tipo_substituto === 'URGENCIA' ? 'text-rose-600' : 'text-sky-600'"
                  />
                  <span class="text-xs font-bold">
                    Estou ciente de que, além de concluir esta Solicitação de Substituição LEC, devo preencher e concluir a <strong>Solicitação de {{ form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado' }}</strong> para este paciente substituto.
                  </span>
                </label>
              </div>

              <div class="form-group">
                <label class="form-label font-semibold text-xs">
                  Justificativa da Substituição <span class="text-red-500">*</span>
                </label>
                <textarea
                  v-model="form.observacoes"
                  rows="2"
                  required
                  placeholder="Informe obrigatoriamente a justificativa da substituição..."
                  class="form-control text-xs bg-white"
                />
              </div>
            </div>
          </div>

          <div class="flex items-center justify-end space-x-2 pt-2 border-t border-gray-100">
            <Button v-if="!editandoId" type="button" variant="secondary" @click="limparFormulario" :disabled="enviando">
              🧹 Limpar formulário
            </Button>
            <Button v-if="editandoId" type="button" variant="secondary" @click="cancelarEdicao">
              Cancelar Edição
            </Button>
            <Button type="submit" variant="primary" :disabled="enviando">
              {{ enviando
                ? 'Salvando...'
                : (editandoId
                    ? 'Salvar Alterações da Substituição'
                    : (usandoComplementarExistente
                        ? `Concluir e Vincular à ${form.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado'} #${solicitacaoComplementarSelecionadaId}`
                        : (form.tipo_substituto === 'URGENCIA'
                            ? 'Concluir Substituição e Ir para Urgência ➔'
                            : (form.tipo_substituto === 'INTERNADO'
                                ? 'Concluir Substituição e Ir para Internado ➔'
                                : 'Enviar Solicitação de Substituição LEC')))) }}
            </Button>
          </div>
        </form>
      </div>
    </Card>

    <!-- SEÇÃO 2: Acompanhamento das Solicitações de Substituição LEC -->
    <Card>
      <div class="space-y-4">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-3">
          <div>
            <h2 class="text-base font-bold text-gray-800">
              Acompanhamento das Solicitações de Substituição LEC
            </h2>
            <p class="text-xs text-gray-500 mt-0.5">
              Gerencie solicitações pendentes (editar, aprovar ou rejeitar) e concluídas (com solicitação de exclusão apenas nas aprovadas).
            </p>
          </div>
          <div class="w-full sm:w-72">
            <input
              v-model="filtroBusca"
              type="text"
              placeholder="Filtrar por prontuário, paciente ou procedimento..."
              class="form-control text-xs py-1.5"
            />
          </div>
        </div>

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
                Aguardando aprovação/rejeição · Podem ser editadas enquanto pendentes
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
          Nenhuma solicitação {{ subAbaAtiva === 'PENDENTES' ? 'pendente' : 'concluída' }} de Substituição LEC encontrada.
        </div>

        <div v-else class="space-y-3">
          <div
            v-for="item in listaExibida"
            :key="item.id"
            class="p-4 rounded-xl border transition space-y-2.5"
            :class="item.acao === 'EXCLUSAO'
              ? 'bg-rose-50/50 border-rose-200'
              : (item.status === 'PENDENTE'
                  ? 'bg-white border-purple-200 shadow-2xs'
                  : (item.status === 'APROVADA' ? 'bg-emerald-50/30 border-emerald-200' : 'bg-slate-50 border-slate-200'))"
          >
            <div class="flex flex-col lg:flex-row lg:items-start justify-between gap-3">
              <div class="space-y-2 flex-1">
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="font-mono text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                    #{{ item.id }}
                  </span>
                  <span
                    class="px-2 py-0.5 rounded-full text-[10.5px] font-extrabold uppercase border"
                    :class="item.acao === 'EXCLUSAO'
                      ? 'bg-rose-100 text-rose-800 border-rose-300'
                      : 'bg-purple-100 text-purple-800 border-purple-200'"
                  >
                    {{ item.acao === 'EXCLUSAO' ? 'Solicitação de Exclusão' : 'Substituição LEC' }}
                  </span>
                  <span
                    class="px-2 py-0.5 rounded-full text-[10.5px] font-extrabold uppercase border"
                    :class="getStatusBadgeClass(item.status)"
                  >
                    {{ item.status }}
                  </span>
                  <span
                    v-if="item.acao !== 'EXCLUSAO'"
                    class="px-2 py-0.5 rounded-full text-[10px] font-bold border"
                    :class="obterTipoSubstituto(item) === 'URGENCIA'
                      ? 'bg-rose-100 text-rose-900 border-rose-300'
                      : (obterTipoSubstituto(item) === 'INTERNADO'
                          ? 'bg-sky-100 text-sky-900 border-sky-300'
                          : 'bg-emerald-100 text-emerald-900 border-emerald-300')"
                  >
                    {{ obterBadgeTipoSubstituto(item) }}
                  </span>
                  <span
                    v-if="item.dados?.solicitacao_complementar_id"
                    class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-100 text-indigo-900 border border-indigo-300"
                  >
                    🔗 {{ item.dados?.solicitacao_complementar_categoria === 'URGENCIA' ? 'Urgência' : 'Internado' }} #{{ item.dados.solicitacao_complementar_id }} vinculada
                  </span>
                  <span
                    v-else-if="item.acao !== 'EXCLUSAO' && obterTipoSubstituto(item) !== 'LEC' && item.status !== 'REJEITADA'"
                    class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-950 border border-amber-300"
                  >
                    ⏳ Aguardando Solicitação de {{ obterTipoSubstituto(item) === 'URGENCIA' ? 'Urgência' : 'Internado' }}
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

                <!-- Comparativo Predecessor -> Substituto -->
                <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  <!-- Predecessor -->
                  <div class="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1">
                    <div class="text-[10px] font-extrabold uppercase tracking-wider text-rose-700">
                      Paciente Substituído (Predecessor)
                    </div>
                    <div class="font-bold text-gray-900">
                      <span class="font-mono text-indigo-800 mr-1">#{{ item.prontuario }}</span>
                      {{ item.nome_paciente }}
                    </div>
                    <div class="text-[11px] text-gray-500">
                      Nasc.: {{ formatarData(item.dados?.substituido_dt_nascimento) || '—' }} · Mãe: {{ item.dados?.substituido_nome_mae || '—' }}
                    </div>
                    <div class="pt-1.5 mt-1 border-t border-slate-200 space-y-0.5">
                      <div v-if="item.dados?.cirurgia_aghu">
                        <div>
                          <strong>Procedimento AGHU:</strong>
                          <span class="font-mono font-bold text-indigo-900 ml-1">#{{ item.dados.cirurgia_aghu.procedimento_id ?? '—' }}</span>
                          — {{ item.dados.cirurgia_aghu.procedimento_nome }}
                        </div>
                        <div class="text-teal-800 font-semibold">
                          Especialidade: {{ item.dados.cirurgia_aghu.especialidade_sigla ? `${item.dados.cirurgia_aghu.especialidade_sigla} — ` : '' }}{{ item.dados.cirurgia_aghu.especialidade_nome || 'Não informada' }}
                        </div>
                        <div class="font-mono text-[11px] text-gray-600">
                          📅 {{ formatarData(item.dados.cirurgia_aghu.data) }} {{ item.dados.cirurgia_aghu.horario ? `às ${item.dados.cirurgia_aghu.horario}` : '' }}
                          · Status: {{ item.dados.cirurgia_aghu.status }}
                        </div>
                      </div>
                      <div v-else class="text-amber-800">
                        <div><strong>Não há procedimento agendado no AGHU (para hoje ou data posterior)</strong></div>
                      </div>
                    </div>
                  </div>

                  <!-- Substituto -->
                  <div
                    class="p-3 rounded-lg border space-y-1"
                    :class="obterTipoSubstituto(item) === 'URGENCIA'
                      ? 'bg-rose-50/70 border-rose-200'
                      : (obterTipoSubstituto(item) === 'INTERNADO'
                          ? 'bg-sky-50/70 border-sky-200'
                          : 'bg-emerald-50/70 border-emerald-200')"
                  >
                    <div
                      class="text-[10px] font-extrabold uppercase tracking-wider"
                      :class="obterTipoSubstituto(item) === 'URGENCIA'
                        ? 'text-rose-800'
                        : (obterTipoSubstituto(item) === 'INTERNADO' ? 'text-sky-800' : 'text-emerald-800')"
                    >
                      {{ obterTituloCardSubstituto(item) }}
                    </div>
                    <div class="font-bold text-gray-900">
                      <span
                        class="font-mono mr-1"
                        :class="obterTipoSubstituto(item) === 'URGENCIA'
                          ? 'text-rose-900'
                          : (obterTipoSubstituto(item) === 'INTERNADO' ? 'text-sky-900' : 'text-emerald-900')"
                      >
                        #{{ item.dados?.substituto_prontuario || '—' }}
                      </span>
                      {{ item.dados?.substituto_nome || '—' }}
                    </div>
                    <div class="text-[11px] text-gray-600">
                      Nasc.: {{ formatarData(item.dados?.substituto_dt_nascimento) || '—' }} · Mãe: {{ item.dados?.substituto_nome_mae || '—' }}
                    </div>
                    <div
                      v-if="item.dados?.observacoes"
                      class="pt-1.5 mt-1 border-t text-[11px] text-gray-700"
                      :class="obterTipoSubstituto(item) === 'URGENCIA'
                        ? 'border-rose-200'
                        : (obterTipoSubstituto(item) === 'INTERNADO' ? 'border-sky-200' : 'border-emerald-200')"
                    >
                      <strong>Justificativa da Substituição:</strong> {{ item.dados.observacoes }}
                    </div>
                  </div>
                </div>

                <div v-if="item.dados?.motivo_exclusao" class="text-xs text-rose-800 bg-rose-100/70 px-2.5 py-1.5 rounded-lg border border-rose-200">
                  <strong>Motivo da Solicitação de Exclusão:</strong> {{ item.dados.motivo_exclusao }}
                </div>

                <div class="text-[11px] text-gray-500 flex flex-wrap gap-x-4 gap-y-1">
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

              <!-- Ações -->
              <div class="flex flex-wrap lg:flex-col gap-1.5 shrink-0">
                <button
                  v-if="item.acao !== 'EXCLUSAO' && obterTipoSubstituto(item) !== 'LEC' && !item.dados?.solicitacao_complementar_id && item.status !== 'REJEITADA'"
                  type="button"
                  @click="irParaSolicitacaoComplementar(item)"
                  class="px-3 py-1.5 rounded-lg text-white text-xs font-bold cursor-pointer transition shadow-2xs"
                  :class="obterTipoSubstituto(item) === 'URGENCIA'
                    ? 'bg-rose-600 hover:bg-rose-700'
                    : 'bg-sky-600 hover:bg-sky-700'"
                >
                  ➔ Preencher {{ obterTipoSubstituto(item) === 'URGENCIA' ? 'Urgência' : 'Internado' }}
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
            Substituição <strong>#{{ modalResposta.item.id }}</strong> — Substituído <strong>#{{ modalResposta.item.prontuario }}</strong> ({{ modalResposta.item.nome_paciente }}) ➔ Substituto <strong>#{{ modalResposta.item.dados?.substituto_prontuario }}</strong> ({{ modalResposta.item.dados?.substituto_nome }}).
          </p>
          <div class="form-group">
            <label class="form-label font-semibold text-xs">
              {{ modalResposta.decisao === 'REJEITAR' ? 'Motivo da Rejeição *' : 'Observação / Justificativa (opcional)' }}
            </label>
            <textarea
              v-model="modalResposta.justificativa"
              rows="3"
              class="form-control text-xs"
              :placeholder="modalResposta.decisao === 'REJEITAR' ? 'Informe o motivo da rejeição...' : 'Observação opcional...'"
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

    <!-- Modal de Solicitação de Exclusão -->
    <div v-if="modalExclusao.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4 border border-gray-200">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <h3 class="text-base font-bold text-rose-900">
            🗑️ Solicitar Exclusão de Substituição Aprovada
          </h3>
          <button type="button" @click="modalExclusao.aberto = false" class="text-gray-400 hover:text-gray-600 font-bold cursor-pointer">✕</button>
        </div>

        <div class="space-y-3 text-xs text-gray-700">
          <p v-if="modalExclusao.item">
            Esta ação gerará um alerta de exclusão pendente referente à substituição aprovada <strong>#{{ modalExclusao.item.id }}</strong>.
          </p>
          <div class="form-group">
            <label class="form-label font-semibold text-xs">Motivo da Exclusão <span class="text-red-500">*</span></label>
            <textarea
              v-model="modalExclusao.justificativa"
              rows="3"
              class="form-control text-xs"
              placeholder="Informe o motivo da solicitação de exclusão..."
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
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useToast } from 'vue-toastification';
import api from '../services/api';
import Card from '../components/Card.vue';
import Button from '../components/Button.vue';
import LoadingIndicator from '../components/LoadingIndicator.vue';
import { usePerfisStore } from '../stores/perfis';

const router = useRouter();
const toast = useToast();
const perfisStore = usePerfisStore();

const loading = ref(false);
const enviando = ref(false);
const processandoAcao = ref(false);

const buscandoSubstituido = ref(false);
const erroSubstituido = ref('');
const substituidoBuscado = ref(false);
const ultimoSubstituidoBuscado = ref('');
const cirurgiasSubstituido = ref<any[]>([]);
const crgSeqSelecionado = ref<number | null>(null);

const buscandoSubstituto = ref(false);
const erroSubstituto = ref('');
const ultimoSubstitutoBuscado = ref('');

const buscandoComplementaresExistentes = ref(false);
const solicitacoesComplementaresExistentes = ref<any[]>([]);
const modoSolicitacaoComplementar = ref<'NOVA' | 'EXISTENTE'>('NOVA');
const solicitacaoComplementarSelecionadaId = ref('');

const solicitacoes = ref<any[]>([]);
const subAbaAtiva = ref<'PENDENTES' | 'CONCLUIDAS'>('PENDENTES');
const filtroBusca = ref('');
const editandoId = ref<string | null>(null);

const formInicial = () => ({
  substituido_prontuario: '',
  substituido_nome: '',
  substituido_dt_nascimento: '',
  substituido_nome_mae: '',
  tipo_substituto: 'LEC' as 'LEC' | 'URGENCIA' | 'INTERNADO',
  substituto_prontuario: '',
  substituto_nome: '',
  substituto_dt_nascimento: '',
  substituto_nome_mae: '',
  aviso_cirurgico_confirmado: false,
  ciencia_solicitacao_complementar: false,
  observacoes: '',
});

const usandoComplementarExistente = computed(() =>
  form.value.tipo_substituto !== 'LEC' &&
  modoSolicitacaoComplementar.value === 'EXISTENTE' &&
  Boolean(solicitacaoComplementarSelecionadaId.value)
);

const resetarComplementaresExistentes = () => {
  solicitacoesComplementaresExistentes.value = [];
  modoSolicitacaoComplementar.value = 'NOVA';
  solicitacaoComplementarSelecionadaId.value = '';
};

const selecionarComplementarExistente = (id: string) => {
  modoSolicitacaoComplementar.value = 'EXISTENTE';
  solicitacaoComplementarSelecionadaId.value = id;
  form.value.ciencia_solicitacao_complementar = false;
};

const selecionarNovaComplementar = () => {
  modoSolicitacaoComplementar.value = 'NOVA';
  solicitacaoComplementarSelecionadaId.value = '';
};

const buscarSolicitacoesComplementaresExistentes = async (preSelecionarId?: string) => {
  const tipo = form.value.tipo_substituto;
  const pront = form.value.substituto_prontuario.replace(/\D/g, '') || form.value.substituto_prontuario.trim();
  if ((tipo !== 'URGENCIA' && tipo !== 'INTERNADO') || !pront || !form.value.substituto_nome.trim()) {
    resetarComplementaresExistentes();
    return;
  }
  buscandoComplementaresExistentes.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes/existentes-por-prontuario', {
      params: { categoria: tipo, prontuario: pront },
    });
    const lista = Array.isArray(data) ? data : [];
    solicitacoesComplementaresExistentes.value = lista;

    if (preSelecionarId && lista.some(s => s.id === preSelecionarId)) {
      selecionarComplementarExistente(preSelecionarId);
    } else if (!editandoId.value) {
      const disponivel = lista.find(s => !s.substituicao_origem_id);
      if (disponivel) {
        selecionarComplementarExistente(disponivel.id);
      } else {
        selecionarNovaComplementar();
      }
    } else {
      selecionarNovaComplementar();
    }
  } catch {
    resetarComplementaresExistentes();
  } finally {
    buscandoComplementaresExistentes.value = false;
  }
};

const onChangeTipoSubstituto = async () => {
  resetarComplementaresExistentes();
  if (form.value.tipo_substituto === 'LEC') {
    form.value.ciencia_solicitacao_complementar = false;
  } else {
    form.value.aviso_cirurgico_confirmado = false;
    form.value.ciencia_solicitacao_complementar = false;
    if (form.value.substituto_nome.trim()) {
      await buscarSolicitacoesComplementaresExistentes();
    }
  }
};

const obterTipoSubstituto = (item: any): 'LEC' | 'URGENCIA' | 'INTERNADO' => {
  const t = String(item?.dados?.tipo_substituto || 'LEC').trim().toUpperCase();
  if (t === 'URGENCIA' || t === 'INTERNADO') return t;
  return 'LEC';
};

const obterBadgeTipoSubstituto = (item: any) => {
  const t = obterTipoSubstituto(item);
  if (t === 'URGENCIA') return 'Substituto: Urgência';
  if (t === 'INTERNADO') return 'Substituto: Internado';
  return 'Substituto: LEC';
};

const obterTituloCardSubstituto = (item: any) => {
  const t = obterTipoSubstituto(item);
  if (t === 'URGENCIA') return 'Paciente Substituto (Solicitação de Urgência)';
  if (t === 'INTERNADO') return 'Paciente Substituto (Solicitação de Internado)';
  return 'Paciente Substituto (Aviso Cirúrgico no Sistema LEC)';
};

const irParaSolicitacaoComplementar = (item: any) => {
  const tipo = obterTipoSubstituto(item);
  if (tipo !== 'URGENCIA' && tipo !== 'INTERNADO') return;
  const destino = tipo === 'URGENCIA' ? '/outras-solicitacoes/urgencia' : '/outras-solicitacoes/internado';
  router.push({
    path: destino,
    query: {
      origem_substituicao: item.id,
      prontuario: String(item.dados?.substituto_prontuario || ''),
    },
  });
};

const form = ref(formInicial());

const modalResposta = ref<{
  aberto: boolean;
  item: any;
  decisao: 'APROVAR' | 'REJEITAR';
  justificativa: string;
}>({
  aberto: false,
  item: null,
  decisao: 'APROVAR',
  justificativa: '',
});

const modalExclusao = ref<{
  aberto: boolean;
  item: any;
  justificativa: string;
}>({
  aberto: false,
  item: null,
  justificativa: '',
});

const obterNomePerfilAtivo = () => {
  return perfisStore.perfilAtivo?.nome || perfisStore.perfilAtivo?.id || 'Administrador';
};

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

const getStatusBadgeClass = (status: string) => {
  if (status === 'PENDENTE') return 'bg-amber-100 text-amber-900 border-amber-300';
  if (status === 'APROVADA') return 'bg-emerald-100 text-emerald-900 border-emerald-300';
  if (status === 'REJEITADA') return 'bg-rose-100 text-rose-900 border-rose-300';
  return 'bg-gray-100 text-gray-800 border-gray-300';
};

const filtrarPorTexto = (lista: any[]) => {
  const q = filtroBusca.value.trim().toLowerCase();
  if (!q) return lista;
  return lista.filter(s =>
    String(s.prontuario || '').toLowerCase().includes(q) ||
    String(s.nome_paciente || '').toLowerCase().includes(q) ||
    String(s.dados?.substituto_prontuario || '').toLowerCase().includes(q) ||
    String(s.dados?.substituto_nome || '').toLowerCase().includes(q) ||
    String(s.procedimento || '').toLowerCase().includes(q) ||
    String(s.especialidade || '').toLowerCase().includes(q) ||
    String(s.id || '').toLowerCase().includes(q)
  );
};

const pendentesFiltradas = computed(() => filtrarPorTexto(solicitacoes.value.filter(s => s.status === 'PENDENTE')));
const concluidasFiltradas = computed(() => filtrarPorTexto(solicitacoes.value.filter(s => s.status !== 'PENDENTE')));
const listaExibida = computed(() => (subAbaAtiva.value === 'PENDENTES' ? pendentesFiltradas.value : concluidasFiltradas.value));

const carregarSolicitacoes = async () => {
  loading.value = true;
  try {
    const { data } = await api.get('/api/outras-solicitacoes', {
      params: { categoria: 'SUBSTITUICAO_LEC' },
    });
    solicitacoes.value = Array.isArray(data) ? data : [];
    window.dispatchEvent(new CustomEvent('outras-solicitacoes-alertas-updated'));
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao carregar solicitações de Substituição LEC.');
  } finally {
    loading.value = false;
  }
};

const onInputSubstituido = () => {
  const clean = form.value.substituido_prontuario.replace(/\D/g, '');
  if (clean !== ultimoSubstituidoBuscado.value) {
    form.value.substituido_nome = '';
    form.value.substituido_dt_nascimento = '';
    form.value.substituido_nome_mae = '';
    substituidoBuscado.value = false;
    cirurgiasSubstituido.value = [];
    crgSeqSelecionado.value = null;
    erroSubstituido.value = '';
  }
};

const onBlurSubstituido = () => {
  const clean = form.value.substituido_prontuario.replace(/\D/g, '');
  if (clean && clean !== ultimoSubstituidoBuscado.value) {
    buscarSubstituidoAghu();
  }
};

const buscarSubstituidoAghu = async () => {
  const clean = form.value.substituido_prontuario.replace(/\D/g, '');
  if (!clean) return;
  buscandoSubstituido.value = true;
  erroSubstituido.value = '';
  try {
    const { data } = await api.get(`/api/outras-solicitacoes/aghu/paciente/${clean}`, {
      params: { incluir_cirurgias: true },
    });
    ultimoSubstituidoBuscado.value = clean;
    substituidoBuscado.value = true;
    form.value.substituido_prontuario = data.prontuario || clean;
    form.value.substituido_nome = data.nome || '';
    form.value.substituido_dt_nascimento = data.dt_nascimento || '';
    form.value.substituido_nome_mae = data.nome_mae || '';
    cirurgiasSubstituido.value = Array.isArray(data.cirurgias_agendadas) ? data.cirurgias_agendadas : [];
    if (cirurgiasSubstituido.value.length === 1) {
      crgSeqSelecionado.value = cirurgiasSubstituido.value[0].crg_seq;
    } else if (cirurgiasSubstituido.value.length > 1) {
      if (!cirurgiasSubstituido.value.some(c => c.crg_seq === crgSeqSelecionado.value)) {
        crgSeqSelecionado.value = null;
      }
    } else {
      crgSeqSelecionado.value = null;
    }
  } catch (error: any) {
    erroSubstituido.value = error.response?.data?.detail || 'Não foi possível localizar o paciente substituído no AGHU.';
    substituidoBuscado.value = false;
    cirurgiasSubstituido.value = [];
    crgSeqSelecionado.value = null;
  } finally {
    buscandoSubstituido.value = false;
  }
};

const onInputSubstituto = () => {
  const clean = form.value.substituto_prontuario.replace(/\D/g, '');
  if (clean !== ultimoSubstitutoBuscado.value) {
    form.value.substituto_nome = '';
    form.value.substituto_dt_nascimento = '';
    form.value.substituto_nome_mae = '';
    erroSubstituto.value = '';
    resetarComplementaresExistentes();
  }
};

const onBlurSubstituto = () => {
  const clean = form.value.substituto_prontuario.replace(/\D/g, '');
  if (clean && clean !== ultimoSubstitutoBuscado.value) {
    buscarSubstitutoAghu();
  }
};

const buscarSubstitutoAghu = async () => {
  const clean = form.value.substituto_prontuario.replace(/\D/g, '');
  if (!clean) return;
  buscandoSubstituto.value = true;
  erroSubstituto.value = '';
  try {
    const { data } = await api.get(`/api/outras-solicitacoes/aghu/paciente/${clean}`, {
      params: { incluir_cirurgias: false },
    });
    ultimoSubstitutoBuscado.value = clean;
    form.value.substituto_prontuario = data.prontuario || clean;
    form.value.substituto_nome = data.nome || '';
    form.value.substituto_dt_nascimento = data.dt_nascimento || '';
    form.value.substituto_nome_mae = data.nome_mae || '';
    if (form.value.tipo_substituto !== 'LEC') {
      await buscarSolicitacoesComplementaresExistentes();
    }
  } catch (error: any) {
    erroSubstituto.value = error.response?.data?.detail || 'Não foi possível localizar o paciente substituto no AGHU.';
  } finally {
    buscandoSubstituto.value = false;
  }
};

const iniciarEdicao = async (item: any) => {
  editandoId.value = item.id;
  ultimoSubstituidoBuscado.value = String(item.prontuario || '');
  ultimoSubstitutoBuscado.value = String(item.dados?.substituto_prontuario || '');
  const tipoSub = obterTipoSubstituto(item);
  form.value = {
    substituido_prontuario: item.prontuario || '',
    substituido_nome: item.nome_paciente || '',
    substituido_dt_nascimento: item.dados?.substituido_dt_nascimento || '',
    substituido_nome_mae: item.dados?.substituido_nome_mae || '',
    tipo_substituto: tipoSub,
    substituto_prontuario: item.dados?.substituto_prontuario || '',
    substituto_nome: item.dados?.substituto_nome || '',
    substituto_dt_nascimento: item.dados?.substituto_dt_nascimento || '',
    substituto_nome_mae: item.dados?.substituto_nome_mae || '',
    aviso_cirurgico_confirmado: tipoSub === 'LEC' ? (item.dados?.aviso_cirurgico_confirmado !== false) : false,
    ciencia_solicitacao_complementar: tipoSub !== 'LEC' ? Boolean(item.dados?.ciencia_solicitacao_complementar ?? true) : false,
    observacoes: item.dados?.observacoes || '',
  };
  crgSeqSelecionado.value = item.dados?.cirurgia_aghu?.crg_seq || null;
  await buscarSubstituidoAghu();
  if (item.dados?.cirurgia_aghu?.crg_seq && cirurgiasSubstituido.value.some(c => c.crg_seq === item.dados.cirurgia_aghu.crg_seq)) {
    crgSeqSelecionado.value = item.dados.cirurgia_aghu.crg_seq;
  }
  if (tipoSub !== 'LEC') {
    await buscarSolicitacoesComplementaresExistentes(item.dados?.solicitacao_complementar_id || '');
  } else {
    resetarComplementaresExistentes();
  }
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

const cancelarEdicao = () => {
  editandoId.value = null;
  ultimoSubstituidoBuscado.value = '';
  ultimoSubstitutoBuscado.value = '';
  erroSubstituido.value = '';
  erroSubstituto.value = '';
  substituidoBuscado.value = false;
  cirurgiasSubstituido.value = [];
  crgSeqSelecionado.value = null;
  resetarComplementaresExistentes();
  form.value = formInicial();
};

const limparFormulario = () => {
  cancelarEdicao();
  toast.info('Formulário limpo.');
};

const enviarSolicitacao = async () => {
  if (!form.value.substituido_nome.trim()) {
    toast.warning('Busque no AGHU um prontuário válido para o paciente a ser substituído.');
    return;
  }
  if (!form.value.substituto_nome.trim()) {
    toast.warning('Busque no AGHU um prontuário válido para o paciente substituto.');
    return;
  }
  if (cirurgiasSubstituido.value.length > 1 && !crgSeqSelecionado.value) {
    toast.warning('Selecione qual procedimento agendado do paciente substituído será substituído.');
    return;
  }
  if (form.value.tipo_substituto === 'LEC' && !form.value.aviso_cirurgico_confirmado) {
    toast.warning('Confirme que o paciente substituto da LEC já possui o Aviso Cirúrgico feito no Sistema LEC.');
    return;
  }
  if (form.value.tipo_substituto !== 'LEC' && !usandoComplementarExistente.value && !form.value.ciencia_solicitacao_complementar) {
    const alvo = form.value.tipo_substituto === 'URGENCIA' ? 'Urgência' : 'Internado';
    toast.warning(`Marque a ciência de que ainda deverá preencher a Solicitação de ${alvo} após concluir a Substituição LEC.`);
    return;
  }
  if (!form.value.observacoes.trim()) {
    toast.warning('Informe a justificativa da substituição.');
    return;
  }

  const tipoSub = form.value.tipo_substituto;
  const vincularExistenteId = usandoComplementarExistente.value ? solicitacaoComplementarSelecionadaId.value : '';
  const cirurgiaSel = cirurgiasSubstituido.value.find(c => c.crg_seq === crgSeqSelecionado.value) || null;
  const espFinal = cirurgiaSel
    ? (cirurgiaSel.especialidade_nome || cirurgiaSel.especialidade_sigla || '')
    : '';
  const procFinal = cirurgiaSel
    ? `${cirurgiaSel.procedimento_id !== null && cirurgiaSel.procedimento_id !== undefined ? `#${cirurgiaSel.procedimento_id} — ` : ''}${cirurgiaSel.procedimento_nome}`
    : 'Sem procedimento agendado no AGHU';

  const substitutoProntLimpo = form.value.substituto_prontuario.replace(/\D/g, '') || form.value.substituto_prontuario.trim();
  const dadosPayload: Record<string, any> = {
    substituido_dt_nascimento: form.value.substituido_dt_nascimento,
    substituido_nome_mae: form.value.substituido_nome_mae,
    cirurgia_aghu: cirurgiaSel,
    sem_procedimento_agendado_aghu: !cirurgiaSel,
    tipo_substituto: tipoSub,
    substituto_prontuario: substitutoProntLimpo,
    substituto_nome: form.value.substituto_nome.trim(),
    substituto_dt_nascimento: form.value.substituto_dt_nascimento,
    substituto_nome_mae: form.value.substituto_nome_mae,
    aviso_cirurgico_confirmado: tipoSub === 'LEC',
    ciencia_solicitacao_complementar: tipoSub !== 'LEC' && !vincularExistenteId,
    solicitacao_complementar_id: tipoSub !== 'LEC' ? vincularExistenteId : '',
    observacoes: form.value.observacoes.trim(),
  };

  enviando.value = true;
  try {
    if (editandoId.value) {
      await api.put(`/api/outras-solicitacoes/${editandoId.value}`, {
        prontuario: form.value.substituido_prontuario,
        nome_paciente: form.value.substituido_nome,
        especialidade: espFinal,
        procedimento: procFinal,
        perfil_executor: obterNomePerfilAtivo(),
        dados: dadosPayload,
      });
      toast.success(`Solicitação de Substituição #${editandoId.value} atualizada com sucesso!`);
      cancelarEdicao();
      await carregarSolicitacoes();
    } else {
      const { data: criada } = await api.post('/api/outras-solicitacoes', {
        categoria: 'SUBSTITUICAO_LEC',
        prontuario: form.value.substituido_prontuario,
        nome_paciente: form.value.substituido_nome,
        especialidade: espFinal,
        procedimento: procFinal,
        perfil_executor: obterNomePerfilAtivo(),
        dados: dadosPayload,
      });
      window.dispatchEvent(new CustomEvent('outras-solicitacoes-alertas-updated'));

      if (tipoSub === 'URGENCIA' || tipoSub === 'INTERNADO') {
        const alvoNome = tipoSub === 'URGENCIA' ? 'Urgência' : 'Internado';
        if (vincularExistenteId) {
          toast.success(`Substituição LEC #${criada.id} concluída e vinculada à Solicitação de ${alvoNome} #${vincularExistenteId}!`);
          cancelarEdicao();
          await carregarSolicitacoes();
          return;
        }
        const destino = tipoSub === 'URGENCIA' ? '/outras-solicitacoes/urgencia' : '/outras-solicitacoes/internado';
        toast.success(`Substituição LEC #${criada.id} concluída! Complete agora a Solicitação de ${alvoNome}.`);
        cancelarEdicao();
        await router.push({
          path: destino,
          query: {
            origem_substituicao: criada.id,
            prontuario: substitutoProntLimpo,
          },
        });
        return;
      }

      toast.success('Solicitação de Substituição LEC enviada com sucesso!');
      cancelarEdicao();
      await carregarSolicitacoes();
    }
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao salvar solicitação de Substituição LEC.');
  } finally {
    enviando.value = false;
  }
};

const abrirModalResposta = (item: any, decisao: 'APROVAR' | 'REJEITAR') => {
  modalResposta.value = {
    aberto: true,
    item,
    decisao,
    justificativa: '',
  };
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
  modalExclusao.value = {
    aberto: true,
    item,
    justificativa: '',
  };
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

onMounted(() => {
  carregarSolicitacoes();
});
</script>
