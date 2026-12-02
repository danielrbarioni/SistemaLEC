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
          Solicite a substituição de um paciente agendado por outro paciente cujo procedimento já possui Aviso Cirúrgico realizado no Sistema LEC.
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

        <!-- Aviso em Destaque: Aviso Cirúrgico obrigatório no Sistema LEC -->
        <div class="p-3 rounded-xl bg-indigo-50 border border-indigo-200 text-xs text-indigo-950 flex items-start space-x-2.5">
          <span class="text-base leading-none">ℹ️</span>
          <div>
            <strong>Pré-requisito importante:</strong> o procedimento do <strong>paciente substituto</strong> já deve ter tido o <strong>Aviso Cirúrgico</strong> devidamente preenchido no <strong>Sistema LEC</strong> antes de solicitar a substituição.
          </div>
        </div>

        <form @submit.prevent="enviarSolicitacao" class="space-y-5">
          <!-- BLOCO 1: Paciente a ser Substituído (Predecessor) -->
          <div class="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
            <div class="flex items-center space-x-2">
              <span class="px-2 py-0.5 rounded bg-rose-600 text-white text-[10px] font-extrabold uppercase">1</span>
              <h3 class="text-sm font-bold text-slate-900">Paciente a ser Substituído (Predecessor)</h3>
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
          <div class="p-4 rounded-xl bg-emerald-50/50 border border-emerald-200 space-y-3">
            <div class="flex items-center justify-between flex-wrap gap-2">
              <div class="flex items-center space-x-2">
                <span class="px-2 py-0.5 rounded bg-emerald-700 text-white text-[10px] font-extrabold uppercase">2</span>
                <h3 class="text-sm font-bold text-emerald-950">Paciente Substituto</h3>
              </div>
              <span class="px-2.5 py-0.5 rounded-full text-[10.5px] font-bold bg-emerald-100 text-emerald-900 border border-emerald-300">
                ✓ Aviso Cirúrgico já deve estar feito no Sistema LEC
              </span>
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

            <!-- Confirmação do Aviso Cirúrgico no Sistema LEC + Justificativa Obrigatória -->
            <div class="pt-2 border-t border-emerald-200 space-y-2.5">
              <label class="flex items-start space-x-2.5 p-2.5 rounded-lg bg-white border border-emerald-300 cursor-pointer">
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
                : (editandoId ? 'Salvar Alterações da Substituição' : 'Enviar Solicitação de Substituição LEC') }}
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
                  <div class="p-3 rounded-lg bg-emerald-50/70 border border-emerald-200 space-y-1">
                    <div class="text-[10px] font-extrabold uppercase tracking-wider text-emerald-800">
                      Paciente Substituto (Aviso Cirúrgico no Sistema LEC)
                    </div>
                    <div class="font-bold text-gray-900">
                      <span class="font-mono text-emerald-900 mr-1">#{{ item.dados?.substituto_prontuario || '—' }}</span>
                      {{ item.dados?.substituto_nome || '—' }}
                    </div>
                    <div class="text-[11px] text-gray-600">
                      Nasc.: {{ formatarData(item.dados?.substituto_dt_nascimento) || '—' }} · Mãe: {{ item.dados?.substituto_nome_mae || '—' }}
                    </div>
                    <div v-if="item.dados?.observacoes" class="pt-1.5 mt-1 border-t border-emerald-200 text-[11px] text-gray-700">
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
import { useToast } from 'vue-toastification';
import api from '../services/api';
import Card from '../components/Card.vue';
import Button from '../components/Button.vue';
import LoadingIndicator from '../components/LoadingIndicator.vue';
import { usePerfisStore } from '../stores/perfis';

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

const solicitacoes = ref<any[]>([]);
const subAbaAtiva = ref<'PENDENTES' | 'CONCLUIDAS'>('PENDENTES');
const filtroBusca = ref('');
const editandoId = ref<string | null>(null);

const formInicial = () => ({
  substituido_prontuario: '',
  substituido_nome: '',
  substituido_dt_nascimento: '',
  substituido_nome_mae: '',
  substituto_prontuario: '',
  substituto_nome: '',
  substituto_dt_nascimento: '',
  substituto_nome_mae: '',
  aviso_cirurgico_confirmado: false,
  observacoes: '',
});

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
  form.value = {
    substituido_prontuario: item.prontuario || '',
    substituido_nome: item.nome_paciente || '',
    substituido_dt_nascimento: item.dados?.substituido_dt_nascimento || '',
    substituido_nome_mae: item.dados?.substituido_nome_mae || '',
    substituto_prontuario: item.dados?.substituto_prontuario || '',
    substituto_nome: item.dados?.substituto_nome || '',
    substituto_dt_nascimento: item.dados?.substituto_dt_nascimento || '',
    substituto_nome_mae: item.dados?.substituto_nome_mae || '',
    aviso_cirurgico_confirmado: true,
    observacoes: item.dados?.observacoes || '',
  };
  crgSeqSelecionado.value = item.dados?.cirurgia_aghu?.crg_seq || null;
  await buscarSubstituidoAghu();
  if (item.dados?.cirurgia_aghu?.crg_seq && cirurgiasSubstituido.value.some(c => c.crg_seq === item.dados.cirurgia_aghu.crg_seq)) {
    crgSeqSelecionado.value = item.dados.cirurgia_aghu.crg_seq;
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
  if (!form.value.aviso_cirurgico_confirmado) {
    toast.warning('Confirme que o paciente substituto já possui o Aviso Cirúrgico feito no Sistema LEC.');
    return;
  }
  if (!form.value.observacoes.trim()) {
    toast.warning('Informe a justificativa da substituição.');
    return;
  }

  const cirurgiaSel = cirurgiasSubstituido.value.find(c => c.crg_seq === crgSeqSelecionado.value) || null;
  const espFinal = cirurgiaSel
    ? (cirurgiaSel.especialidade_nome || cirurgiaSel.especialidade_sigla || '')
    : '';
  const procFinal = cirurgiaSel
    ? `${cirurgiaSel.procedimento_id !== null && cirurgiaSel.procedimento_id !== undefined ? `#${cirurgiaSel.procedimento_id} — ` : ''}${cirurgiaSel.procedimento_nome}`
    : 'Sem procedimento agendado no AGHU';

  const dadosPayload = {
    substituido_dt_nascimento: form.value.substituido_dt_nascimento,
    substituido_nome_mae: form.value.substituido_nome_mae,
    cirurgia_aghu: cirurgiaSel,
    sem_procedimento_agendado_aghu: !cirurgiaSel,
    substituto_prontuario: form.value.substituto_prontuario.replace(/\D/g, '') || form.value.substituto_prontuario.trim(),
    substituto_nome: form.value.substituto_nome.trim(),
    substituto_dt_nascimento: form.value.substituto_dt_nascimento,
    substituto_nome_mae: form.value.substituto_nome_mae,
    aviso_cirurgico_confirmado: true,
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
    } else {
      await api.post('/api/outras-solicitacoes', {
        categoria: 'SUBSTITUICAO_LEC',
        prontuario: form.value.substituido_prontuario,
        nome_paciente: form.value.substituido_nome,
        especialidade: espFinal,
        procedimento: procFinal,
        perfil_executor: obterNomePerfilAtivo(),
        dados: dadosPayload,
      });
      toast.success('Solicitação de Substituição LEC enviada com sucesso!');
    }
    cancelarEdicao();
    await carregarSolicitacoes();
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
