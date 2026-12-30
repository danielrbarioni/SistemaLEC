<template>
  <div class="space-y-5">
    <!-- Cabeçalho Principal e Controles Globais -->
    <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 bg-white p-4 rounded-xl border border-gray-200 shadow-xs">
      <div>
        <div class="flex items-center space-x-2.5 flex-wrap">
          <h1 class="text-xl font-bold text-gray-800">Jornada Pré-operatória</h1>
          <span class="px-2.5 py-0.5 bg-teal-100 text-teal-800 text-xs font-bold rounded-full border border-teal-200">
            Leitura Direta AGHU
          </span>
          <span v-if="atualizadoEm" class="text-xs text-gray-500 font-mono">
            Atualizado em: {{ atualizadoEm }}
          </span>
        </div>
        <p class="text-xs text-gray-500 mt-1">
          Acompanhamento dos pacientes nos estágios pré-operatórios (Consultas EPO, Exames/Pareceres Pré-Op e Avaliação Pré-Anestésica — APA) a partir das especialidades e exames do AGHU.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <!-- Recorte Temporal -->
        <div class="flex items-center space-x-2 bg-amber-50 border-2 border-amber-400 rounded-lg px-3 py-1.5 shadow-xs">
          <span class="text-xs font-extrabold text-amber-950 flex items-center gap-1">
            <span>🗓️</span>
            <span>Janela AGHU:</span>
          </span>
          <select
            v-model.number="janelaMeses"
            @change="carregarPaineis(true)"
            class="text-xs font-extrabold text-amber-950 bg-white border border-amber-300 rounded-md px-2 py-0.5 focus:outline-none focus:ring-2 focus:ring-amber-400 focus:border-amber-500 cursor-pointer"
          >
            <option :value="3">Últimos 3 meses</option>
            <option :value="6">Últimos 6 meses</option>
            <option :value="12">Últimos 12 meses</option>
            <option :value="18">Últimos 18 meses</option>
            <option :value="24">Últimos 24 meses</option>
          </select>
          <span class="relative inline-flex items-center group">
            <button
              type="button"
              tabindex="0"
              aria-label="Sobre a Janela AGHU"
              class="inline-flex items-center justify-center w-6 h-6 rounded-full bg-amber-200 text-amber-950 border border-amber-400 hover:bg-amber-600 hover:text-white hover:border-amber-600 focus:outline-none focus:ring-2 focus:ring-amber-500 cursor-pointer select-none transition shadow-2xs"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </button>
            <div
              role="tooltip"
              class="pointer-events-none opacity-0 invisible group-hover:opacity-100 group-hover:visible group-focus-within:opacity-100 group-focus-within:visible transition-opacity duration-150 absolute right-0 top-full mt-2 w-80 p-2.5 rounded-lg bg-slate-900 text-white text-[11px] leading-relaxed shadow-lg border border-slate-700 z-50 text-left font-normal"
            >
              <div class="font-bold text-amber-300 mb-1">Regra da Janela AGHU</div>
              <p>
                O recorte temporal aplica-se às <strong>Listas Principais</strong> (sem observação vigente) e às classificações concluídas (<strong>verde</strong>).
              </p>
              <p class="mt-1">
                Permanecem sempre visíveis, mesmo com consulta anterior à janela selecionada: pacientes com <strong>ações pendentes (vermelho)</strong>, <strong>reagendamento futuro (amarelo)</strong> e pacientes nas <strong>Listas Principais com observação vigente</strong>.
              </p>
            </div>
          </span>
        </div>

        <!-- Botão Configurar Consultas e Exames Monitorados -->
        <button
          type="button"
          @click="abrirModalConfig"
          class="inline-flex items-center space-x-1.5 px-3 py-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 font-semibold text-xs rounded-lg border border-indigo-200 transition cursor-pointer"
        >
          <span>⚙️</span>
          <span>Consultas e Exames monitorados</span>
        </button>

        <!-- Botão Atualizar do AGHU -->
        <button
          type="button"
          @click="carregarPaineis(true)"
          :disabled="loading"
          class="inline-flex items-center space-x-1.5 px-3.5 py-2 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-semibold text-xs rounded-lg shadow-xs transition cursor-pointer"
        >
          <span>{{ loading ? '⏳' : '🔄' }}</span>
          <span>{{ loading ? 'Consultando AGHU...' : 'Atualizar do AGHU' }}</span>
        </button>
      </div>
    </div>

    <!-- Busca Global de Paciente em Todos os Estágios da Jornada Cirúrgica -->
    <Card>
      <div class="space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-sm font-bold text-gray-800 flex items-center space-x-1.5">
              <span>🔎</span>
              <span>Localizar Paciente na Jornada Pré-operatória (Busca Global)</span>
            </h2>
            <p class="text-xs text-gray-500">
              Digite o número do prontuário ou nome para verificar se e em qual(is) estágio(s) da jornada pré-operatória o paciente se encontra.
            </p>
          </div>
          <button
            v-if="buscaGlobalProntuario"
            type="button"
            @click="buscaGlobalProntuario = ''"
            class="text-xs text-indigo-600 hover:text-indigo-800 font-semibold self-end sm:self-auto cursor-pointer"
          >
            ✕ Limpar busca global
          </button>
        </div>

        <div class="relative">
          <input
            v-model="buscaGlobalProntuario"
            type="text"
            placeholder="Digite o nº do prontuário (ex.: 22103329) ou nome do paciente..."
            class="form-control text-sm pr-10"
          />
        </div>

        <!-- Resultados da Busca Global -->
        <div v-if="buscaGlobalProntuario.trim().length >= 2" class="pt-2">
          <div v-if="resultadosBuscaGlobal.length === 0" class="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-900">
            Nenhum paciente encontrado com <strong>"{{ buscaGlobalProntuario }}"</strong> na jornada pré-operatória dentro da janela dos últimos {{ janelaMeses }} meses.
          </div>
          <div v-else class="space-y-2.5 max-h-72 overflow-y-auto pr-1">
            <div
              v-for="pac in resultadosBuscaGlobal"
              :key="pac.prontuario"
              class="p-3 bg-slate-50 border border-slate-200 rounded-xl flex flex-col md:flex-row md:items-center justify-between gap-3"
            >
              <div>
                <div class="flex items-center space-x-2 flex-wrap">
                  <span class="font-mono font-bold text-indigo-900 bg-indigo-100 px-2 py-0.5 rounded text-xs">
                    #{{ pac.prontuario }}
                  </span>
                  <span class="font-bold text-gray-900 text-sm">{{ pac.nome_paciente }}</span>
                  <span
                    v-if="pac.possui_nome_social"
                    class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-purple-100 text-purple-800 border border-purple-200 uppercase"
                  >
                    Nome Social
                  </span>
                  <span v-if="pac.dt_nascimento" class="text-xs text-gray-500">
                    (Nasc.: {{ formatarData(pac.dt_nascimento) }})
                  </span>
                </div>
                <div class="text-[11px] text-gray-500 mt-0.5">
                  Presente em <strong>{{ pac.ocorrencias.length }}</strong> registro(s) nos painéis da jornada:
                </div>
              </div>

              <div class="flex flex-wrap gap-1.5">
                <button
                  v-for="(oc, idx) in pac.ocorrencias"
                  :key="idx"
                  type="button"
                  @click="irParaTabelaComProntuario(oc.abaId, pac.prontuario, oc.subtabela, oc.substatusAcao)"
                  class="px-2.5 py-1.5 rounded-lg border text-left transition cursor-pointer hover:shadow-xs text-xs flex flex-col"
                  :class="oc.badgeClass"
                  title="Clique para abrir este painel filtrado neste prontuário"
                >
                  <span class="font-bold flex items-center space-x-1 flex-wrap">
                    <span>{{ oc.tabelaTitulo }}</span>
                    <span v-if="oc.subtabela && oc.subtabela !== 'PRINCIPAL'" class="px-1.5 py-0.2 rounded bg-black/10 text-[10px]">
                      Classificação: {{ oc.subtabelaLabel }}
                      <template v-if="oc.substatusLabel"> · {{ oc.substatusLabel }}</template>
                    </span>
                    <span
                      v-if="oc.fora_janela_aghu"
                      class="px-1.5 py-0.2 rounded bg-amber-200/80 text-amber-950 text-[9.5px] font-bold"
                      :title="`Consulta anterior à janela AGHU de ${janelaMeses} meses — mantido visível por possuir ação pendente, reagendamento futuro ou observação vigente na Lista Principal`"
                    >
                      Fora da janela temporal do AGHU selecionada
                    </span>
                    <span>↗</span>
                  </span>
                  <span class="text-[11px] opacity-90">
                    Especialidade {{ oc.grade_sigla }} · {{ formatarDataHora(oc.data_consulta) }} · {{ oc.status }}
                  </span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>

    <!-- Seleção dos 6 Painéis em 2 Estágios (EPO e APA) com 3 cards lado a lado cada -->
    <div class="space-y-3.5">
      <!-- Legenda compacta das 3 cores dos contadores -->
      <div class="flex flex-wrap items-center justify-end gap-x-4 gap-y-1 px-1 text-[11px] text-gray-600">
        <span class="inline-flex items-center gap-1.5">
          <span class="inline-block w-3 h-3 rounded bg-emerald-100 border border-emerald-300"></span>
          <span><strong>Verde claro:</strong> agendados / solicitados / executados / sem seguimento</span>
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="inline-block w-3 h-3 rounded bg-yellow-100 border border-yellow-300"></span>
          <span><strong>Amarelo claro:</strong> lista principal / reagendamento futuro</span>
        </span>
        <span class="inline-flex items-center gap-1.5">
          <span class="inline-block w-3 h-3 rounded bg-red-600 border border-red-700"></span>
          <span><strong>Vermelho:</strong> ação imediata pendente (alerta)</span>
        </span>
      </div>

      <!-- ESTÁGIO 1: Consulta de Enfermagem Pré-operatória (EPO) — 3 cards lado a lado -->
      <div
        class="rounded-2xl border-2 p-3 transition"
        :class="abaAtiva === 'T1_1' || abaAtiva === 'T1_2' || abaAtiva === 'T2'
          ? 'bg-indigo-50/70 border-indigo-400 shadow-xs'
          : 'bg-indigo-50/25 border-indigo-200/80'"
      >
        <div class="flex items-center justify-between gap-2 mb-2.5 px-0.5">
          <div class="flex items-center space-x-2">
            <span class="px-2 py-0.5 rounded-md text-[10px] font-extrabold uppercase tracking-wider bg-indigo-600 text-white shadow-2xs">
              Estágio 1
            </span>
            <span class="text-xs font-bold text-indigo-950">
              Consulta de Enfermagem Pré-operatória (EPO)
            </span>
          </div>
          <span class="text-[11px] font-bold text-indigo-700 font-mono bg-indigo-100/80 px-2 py-0.5 rounded-full border border-indigo-200">
            {{ tabela11EpoAgendada.length + tabela12EpoNaoRealizada.length + tabela2EpoRealizada.length }} pac.
          </span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-2.5">
          <button
            v-for="aba in abasEstagio1"
            :key="aba.id"
            type="button"
            @click="selecionarAbaTabela(aba.id)"
            class="p-3.5 rounded-xl border text-left transition cursor-pointer flex flex-col justify-between"
            :class="abaAtiva === aba.id ? aba.activeClass : aba.inactiveClass"
          >
            <div>
              <div class="flex items-start justify-between w-full gap-1.5">
                <span
                  class="text-xs font-extrabold px-2 py-0.5 rounded leading-snug"
                  :class="abaAtiva === aba.id ? 'bg-white/20 text-white' : aba.pillClass"
                >
                  {{ aba.titulo }}
                </span>
                <span
                  class="text-[11px] font-bold font-mono shrink-0 leading-none pt-0.5"
                  :class="abaAtiva === aba.id ? 'text-white/85' : 'text-gray-500'"
                  :title="`Total geral de pacientes em ${aba.titulo}: ${aba.total}`"
                >
                  {{ aba.total }}
                </span>
              </div>
              <div class="flex items-center flex-wrap gap-1.5 mt-2.5">
                <span
                  v-if="aba.verde > 0"
                  class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-emerald-100 text-emerald-900 border border-emerald-300 shadow-2xs"
                  :title="aba.tooltipVerde"
                >
                  {{ aba.verde }}
                </span>
                <span
                  v-if="aba.amarelo > 0"
                  class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-yellow-100 text-yellow-900 border border-yellow-300 shadow-2xs"
                  :title="aba.tooltipAmarelo"
                >
                  {{ aba.amarelo }}
                </span>
                <span
                  v-if="aba.vermelho > 0"
                  class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-red-600 text-white border border-red-700 shadow-2xs"
                  :class="abaAtiva === aba.id ? 'ring-1 ring-white/70' : ''"
                  :title="aba.tooltipVermelho"
                >
                  {{ aba.vermelho }}
                </span>
              </div>
            </div>
            <div class="mt-2.5">
              <div class="text-[10.5px] leading-snug" :class="abaAtiva === aba.id ? 'text-white/90' : 'text-gray-500'">
                {{ aba.subtitulo }}
              </div>
            </div>
          </button>
        </div>
      </div>

      <!-- ESTÁGIO 2: Consulta de Avaliação Pré-Anestésica (APA) — 3 cards lado a lado -->
      <div
        class="rounded-2xl border-2 p-3 transition"
        :class="abaAtiva === 'T3_1' || abaAtiva === 'T3_2' || abaAtiva === 'T4'
          ? 'bg-emerald-50/70 border-emerald-500 shadow-xs'
          : 'bg-emerald-50/25 border-emerald-200/80'"
      >
        <div class="flex items-center justify-between gap-2 mb-2.5 px-0.5">
          <div class="flex items-center space-x-2">
            <span class="px-2 py-0.5 rounded-md text-[10px] font-extrabold uppercase tracking-wider bg-emerald-700 text-white shadow-2xs">
              Estágio 2
            </span>
            <span class="text-xs font-bold text-emerald-950">
              Consulta de Avaliação Pré-Anestésica (APA)
            </span>
          </div>
          <span class="text-[11px] font-bold text-emerald-800 font-mono bg-emerald-100/80 px-2 py-0.5 rounded-full border border-emerald-200">
            {{ tabela31ApaAgendada.length + tabela32ApaNaoRealizada.length + tabela4ApaRealizada.length }} pac.
          </span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-2.5">
          <button
            v-for="aba in abasEstagio2"
            :key="aba.id"
            type="button"
            @click="selecionarAbaTabela(aba.id)"
            class="p-3.5 rounded-xl border text-left transition cursor-pointer flex flex-col justify-between"
            :class="abaAtiva === aba.id ? aba.activeClass : aba.inactiveClass"
          >
            <div>
              <div class="flex items-start justify-between w-full gap-1.5">
                <span
                  class="text-xs font-extrabold px-2 py-0.5 rounded leading-snug"
                  :class="abaAtiva === aba.id ? 'bg-white/20 text-white' : aba.pillClass"
                >
                  {{ aba.titulo }}
                </span>
                <span
                  class="text-[11px] font-bold font-mono shrink-0 leading-none pt-0.5"
                  :class="abaAtiva === aba.id ? 'text-white/85' : 'text-gray-500'"
                  :title="`Total geral de pacientes em ${aba.titulo}: ${aba.total}`"
                >
                  {{ aba.total }}
                </span>
              </div>
              <div class="flex items-center flex-wrap gap-1.5 mt-2.5">
                <span
                  v-if="aba.verde > 0"
                  class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-emerald-100 text-emerald-900 border border-emerald-300 shadow-2xs"
                  :title="aba.tooltipVerde"
                >
                  {{ aba.verde }}
                </span>
                <span
                  v-if="aba.amarelo > 0"
                  class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-yellow-100 text-yellow-900 border border-yellow-300 shadow-2xs"
                  :title="aba.tooltipAmarelo"
                >
                  {{ aba.amarelo }}
                </span>
                <span
                  v-if="aba.vermelho > 0"
                  class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-red-600 text-white border border-red-700 shadow-2xs"
                  :class="abaAtiva === aba.id ? 'ring-1 ring-white/70' : ''"
                  :title="aba.tooltipVermelho"
                >
                  {{ aba.vermelho }}
                </span>
              </div>
            </div>
            <div class="mt-2.5">
              <div class="text-[10.5px] leading-snug" :class="abaAtiva === aba.id ? 'text-white/90' : 'text-gray-500'">
                {{ aba.subtitulo }}
              </div>
            </div>
          </button>
        </div>
      </div>
    </div>

    <!-- Barra de Classificações (Lista Principal vs Classificações) -->
    <div v-if="subtabelasAbaAtual.length > 0" class="bg-white p-3.5 rounded-xl border border-gray-200 shadow-xs space-y-2">
      <div class="flex items-center justify-between flex-wrap gap-2">
        <span class="text-xs font-bold text-gray-700 uppercase tracking-wider">
          Classificações dentro de {{ abaAtualInfo?.titulo }}:
        </span>
        <span class="text-[11px] text-gray-500">
          Pacientes classificados saem da <strong>Lista Principal</strong> e ficam segregados na respectiva classificação até novo evento no AGHU (ou desfazimento).
        </span>
      </div>
      <div
        class="grid gap-2.5"
        :class="subtabelasAbaAtual.length === 5
          ? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-5'
          : (subtabelasAbaAtual.length === 4 ? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-4' : 'grid-cols-1 sm:grid-cols-3')"
      >
        <button
          v-for="sub in subtabelasAbaAtual"
          :key="sub.id"
          type="button"
          @click="selecionarSubtabela(sub.id)"
          class="p-3 rounded-xl border text-left transition cursor-pointer flex flex-col justify-between gap-2"
          :class="subtabelaAtiva === sub.id
            ? 'bg-slate-900 border-slate-900 text-white shadow-xs'
            : 'bg-slate-50 border-slate-200 hover:bg-slate-100 text-slate-800'"
        >
          <div class="flex items-start justify-between w-full gap-2">
            <div class="text-xs font-bold flex items-center space-x-1.5 leading-snug">
              <span>{{ sub.icone }}</span>
              <span>{{ sub.titulo }}</span>
            </div>
            <span
              v-if="sub.multiCor"
              class="text-[11px] font-bold font-mono shrink-0 leading-none pt-0.5"
              :class="subtabelaAtiva === sub.id ? 'text-slate-300' : 'text-slate-500'"
              :title="`Total geral em ${sub.titulo}: ${sub.total}`"
            >
              {{ sub.total }}
            </span>
          </div>

          <div class="flex items-end justify-between gap-2 flex-wrap">
            <div class="text-[10px] leading-snug" :class="subtabelaAtiva === sub.id ? 'text-slate-300' : 'text-slate-500'">
              {{ sub.descricao }}
            </div>

            <div class="flex items-center flex-wrap gap-1.5 shrink-0">
              <span
                v-if="sub.verde > 0"
                class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-emerald-100 text-emerald-900 border border-emerald-300 shadow-2xs"
                :title="sub.tooltipVerde"
              >
                {{ sub.verde }}
              </span>
              <span
                v-if="sub.amarelo > 0"
                class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-yellow-100 text-yellow-900 border border-yellow-300 shadow-2xs"
                :title="sub.tooltipAmarelo"
              >
                {{ sub.amarelo }}
              </span>
              <span
                v-if="sub.vermelho > 0"
                class="px-2 py-0.5 rounded-md text-xs font-extrabold font-mono bg-red-600 text-white border border-red-700 shadow-2xs"
                :class="subtabelaAtiva === sub.id ? 'ring-1 ring-white/70' : ''"
                :title="sub.tooltipVermelho"
              >
                {{ sub.vermelho }}
              </span>
              <span
                v-if="!sub.multiCor && sub.total === 0"
                class="text-xs font-bold font-mono"
                :class="subtabelaAtiva === sub.id ? 'text-slate-300' : 'text-slate-400'"
              >
                0
              </span>
            </div>
          </div>
        </button>
      </div>

      <!-- Subclassificação interna para Classificações com Ação -->
      <div v-if="subtabelaPossuiSubdivisao" class="pt-2.5 mt-2 border-t border-slate-200 space-y-2">
        <div class="flex items-center justify-between flex-wrap gap-1">
          <span class="text-[11px] font-bold text-slate-700 uppercase tracking-wider">
            Subclassificação de "{{ subtabelaAtualInfo?.titulo?.replace(/^Classificação:\s*/i, '') }}":
          </span>
          <span v-if="subtabelaPossuiReagendamentoTriplo" class="text-[11px] text-slate-500">
            <strong>1. Reagendamento futuro</strong> (amarelo claro, sem alerta) · <strong>2. Reagendamento imediato</strong> (vermelho, gera alerta) · <strong>3. Reagendamento solicitado</strong> (verde claro, check dado).
          </span>
          <span v-else class="text-[11px] text-slate-500">
            Selecione entre <strong>{{ rotulosSubdivisaoAtual.pendente }}</strong> (vermelho, gera alerta e pode ser cancelada) e <strong>{{ rotulosSubdivisaoAtual.concluida }}</strong> (verde claro, check dado, pode ser desfeita).
          </span>
        </div>

        <!-- Subdivisão em 3 estágios exclusiva de Reagendar consulta EPO (T1.2) e Reagendar consulta APA (T3.2) -->
        <div v-if="subtabelaPossuiReagendamentoTriplo" class="grid grid-cols-1 md:grid-cols-3 gap-2.5">
          <!-- 1. Reagendamento futuro (amarelo claro) -->
          <button
            type="button"
            @click="selecionarSubstatusAcao('FUTURO')"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="substatusAcaoAtiva === 'FUTURO'
              ? 'bg-amber-600 border-amber-600 text-white shadow-xs'
              : 'bg-yellow-50/70 border-yellow-300 hover:bg-yellow-100/70 text-yellow-950'"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>🕒</span>
                <span>1. Reagendamento futuro</span>
              </div>
              <div class="text-[10px] mt-0.5" :class="substatusAcaoAtiva === 'FUTURO' ? 'text-yellow-50' : 'text-yellow-900/80'">
                Não gera alerta · Ordem pela data da EPO (mais antiga → mais recente)
              </div>
            </div>
            <span
              v-if="contagemSubdivisaoAtual.futuro > 0"
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0 bg-yellow-100 text-yellow-900 border border-yellow-300 shadow-2xs"
              title="Amarelo claro: Reagendamento futuro"
            >
              {{ contagemSubdivisaoAtual.futuro }}
            </span>
            <span
              v-else
              class="text-xs font-bold font-mono shrink-0"
              :class="substatusAcaoAtiva === 'FUTURO' ? 'text-yellow-100' : 'text-yellow-800/70'"
            >
              0
            </span>
          </button>

          <!-- 2. Reagendamento imediato (vermelho — gera alerta) -->
          <button
            type="button"
            @click="selecionarSubstatusAcao('PENDENTES')"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="substatusAcaoAtiva === 'PENDENTES'
              ? 'bg-red-700 border-red-700 text-white shadow-xs'
              : 'bg-red-50/50 border-red-200 hover:bg-red-100/60 text-red-950'"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>🔴</span>
                <span>2. Reagendamento imediato</span>
              </div>
              <div class="text-[10px] mt-0.5" :class="substatusAcaoAtiva === 'PENDENTES' ? 'text-red-100' : 'text-red-800/80'">
                Gera alerta vermelho · Ordem pela data da solicitação imediata (mais antiga → mais recente)
              </div>
            </div>
            <span
              v-if="contagemSubdivisaoAtual.pendentes > 0"
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0 bg-red-600 text-white border border-red-700 shadow-2xs"
              :class="substatusAcaoAtiva === 'PENDENTES' ? 'ring-1 ring-white/70' : ''"
              title="Vermelho: Reagendamento imediato (alerta ativo)"
            >
              {{ contagemSubdivisaoAtual.pendentes }}
            </span>
            <span
              v-else
              class="text-xs font-bold font-mono shrink-0"
              :class="substatusAcaoAtiva === 'PENDENTES' ? 'text-red-100' : 'text-red-800/70'"
            >
              0
            </span>
          </button>

          <!-- 3. Reagendamento solicitado (verde claro — check dado) -->
          <button
            type="button"
            @click="selecionarSubstatusAcao('SOLICITADAS')"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="substatusAcaoAtiva === 'SOLICITADAS'
              ? 'bg-emerald-700 border-emerald-700 text-white shadow-xs'
              : 'bg-emerald-50/50 border-emerald-200 hover:bg-emerald-100/60 text-emerald-950'"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>✅</span>
                <span>3. Reagendamento solicitado</span>
              </div>
              <div class="text-[10px] mt-0.5" :class="substatusAcaoAtiva === 'SOLICITADAS' ? 'text-emerald-100' : 'text-emerald-800/80'">
                Não gera alerta · Ordem pela data do check (mais antiga → mais recente) · Pode desfazer
              </div>
            </div>
            <span
              v-if="contagemSubdivisaoAtual.solicitadas > 0"
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0 bg-emerald-100 text-emerald-900 border border-emerald-300 shadow-2xs"
              title="Verde claro: Reagendamento solicitado"
            >
              {{ contagemSubdivisaoAtual.solicitadas }}
            </span>
            <span
              v-else
              class="text-xs font-bold font-mono shrink-0"
              :class="substatusAcaoAtiva === 'SOLICITADAS' ? 'text-emerald-100' : 'text-emerald-800/70'"
            >
              0
            </span>
          </button>
        </div>

        <!-- Subdivisão padrão em 2 estágios (Agendar consulta APA na T2 e Reagendar consulta APA na T3.2 / T4) -->
        <div v-else class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <!-- Sub-aba 1: Pendente (vermelho — Agendamento imediato na T2 / Reclassificação imediata na T4) -->
          <button
            type="button"
            @click="selecionarSubstatusAcao('PENDENTES')"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="substatusAcaoAtiva === 'PENDENTES'
              ? 'bg-red-700 border-red-700 text-white shadow-xs'
              : 'bg-red-50/50 border-red-200 hover:bg-red-100/60 text-red-950'"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>🔴</span>
                <span>{{ rotulosSubdivisaoAtual.pendente }}</span>
              </div>
              <div class="text-[10px] mt-0.5" :class="substatusAcaoAtiva === 'PENDENTES' ? 'text-red-100' : 'text-red-800/80'">
                {{ rotulosSubdivisaoAtual.descPendente }}
              </div>
            </div>
            <span
              v-if="contagemSubdivisaoAtual.pendentes > 0"
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0 bg-red-600 text-white border border-red-700 shadow-2xs"
              :class="substatusAcaoAtiva === 'PENDENTES' ? 'ring-1 ring-white/70' : ''"
              :title="`Vermelho: ${rotulosSubdivisaoAtual.pendenteCurto} (alerta ativo)`"
            >
              {{ contagemSubdivisaoAtual.pendentes }}
            </span>
            <span
              v-else
              class="text-xs font-bold font-mono shrink-0"
              :class="substatusAcaoAtiva === 'PENDENTES' ? 'text-red-100' : 'text-red-800/70'"
            >
              0
            </span>
          </button>

          <!-- Sub-aba 2: Check dado (verde claro — Agendamento solicitado na T2 / Reclassificação executada na T4) -->
          <button
            type="button"
            @click="selecionarSubstatusAcao('SOLICITADAS')"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="substatusAcaoAtiva === 'SOLICITADAS'
              ? 'bg-emerald-700 border-emerald-700 text-white shadow-xs'
              : 'bg-emerald-50/50 border-emerald-200 hover:bg-emerald-100/60 text-emerald-950'"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>✅</span>
                <span>{{ rotulosSubdivisaoAtual.concluida }}</span>
              </div>
              <div class="text-[10px] mt-0.5" :class="substatusAcaoAtiva === 'SOLICITADAS' ? 'text-emerald-100' : 'text-emerald-800/80'">
                {{ rotulosSubdivisaoAtual.descConcluida }}
              </div>
            </div>
            <span
              v-if="contagemSubdivisaoAtual.solicitadas > 0"
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0 bg-emerald-100 text-emerald-900 border border-emerald-300 shadow-2xs"
              :title="`Verde claro: ${rotulosSubdivisaoAtual.concluidaCurto}`"
            >
              {{ contagemSubdivisaoAtual.solicitadas }}
            </span>
            <span
              v-else
              class="text-xs font-bold font-mono shrink-0"
              :class="substatusAcaoAtiva === 'SOLICITADAS' ? 'text-emerald-100' : 'text-emerald-800/70'"
            >
              0
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- Filtros Modificáveis da Tabela Selecionada -->
    <Card>
      <div class="space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 pb-2">
          <div>
            <div class="flex items-center space-x-2">
              <span
                v-if="abaAtualInfo?.estagioLabel"
                class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider"
                :class="abaAtualInfo.estagioBadgeClass"
              >
                {{ abaAtualInfo.estagioLabel }}
              </span>
              <h2 class="text-sm font-bold text-gray-800">
                {{ abaAtualInfo?.titulo }}
              </h2>
            </div>
            <p class="text-xs text-gray-500 mt-0.5">
              {{ abaAtualInfo?.regraAutomatica }}
            </p>
          </div>
          <button
            type="button"
            @click="limparFiltrosTabela"
            class="text-xs text-indigo-600 hover:text-indigo-800 font-semibold cursor-pointer"
          >
            🔄 Limpar filtros
          </button>
        </div>

        <div
          class="grid grid-cols-1 sm:grid-cols-2 gap-3"
          :class="abaAtiva === 'T1_2' || abaAtiva === 'T2' || abaAtiva === 'T3_2' || abaAtiva === 'T4' ? 'md:grid-cols-4' : 'md:grid-cols-3'"
        >
          <!-- 1. Buscar Prontuário ou Nome -->
          <div class="form-group">
            <label class="form-label font-semibold text-xs">Prontuário ou Nome do Paciente</label>
            <input
              v-model="filtroProntuario"
              type="text"
              placeholder="Filtrar por prontuário ou nome..."
              class="form-control text-xs py-1.5"
            />
          </div>

          <!-- 2. Filtro de Data - De -->
          <div class="form-group">
            <label class="form-label font-semibold text-xs">
              Data da {{ isAbaApa ? 'APA' : 'Consulta EPO' }} (De)
            </label>
            <input
              v-model="filtroDataDe"
              type="date"
              class="form-control text-xs py-1.5"
            />
          </div>

          <!-- 3. Filtro de Data - Até -->
          <div class="form-group">
            <label class="form-label font-semibold text-xs">
              Data da {{ isAbaApa ? 'APA' : 'Consulta EPO' }} (Até)
            </label>
            <input
              v-model="filtroDataAte"
              type="date"
              class="form-control text-xs py-1.5"
            />
          </div>

          <!-- 4. Filtro de Status (em Consulta EPO não realizada, Consulta EPO realizada, APA não realizada e APA realizada) -->
          <div v-if="abaAtiva === 'T1_2' || abaAtiva === 'T2' || abaAtiva === 'T3_2' || abaAtiva === 'T4'" class="form-group">
            <label class="form-label font-semibold text-xs">
              Status da {{ isAbaApa ? 'APA' : 'Consulta EPO' }}
            </label>
            <select v-if="abaAtiva === 'T1_2' || abaAtiva === 'T3_2'" v-model="filtroStatusConsulta" class="form-control text-xs py-1.5">
              <option value="">Todos os status não realizados</option>
              <option value="Agendado (data passada)">Agendado (data passada)</option>
              <option value="Falta do paciente">Falta do paciente</option>
              <option value="Falta do profissional">Falta do profissional</option>
            </select>
            <select v-else v-model="filtroStatusConsulta" class="form-control text-xs py-1.5">
              <option value="">Todos os status realizados</option>
              <option value="Realizado">Realizado (registrado no AGHU)</option>
              <option value="Realizado (sem registro no AGHU)">Realizado (sem registro no AGHU)</option>
            </select>
          </div>
        </div>

        <!-- Filtro de Grades (Seleção Múltipla por Pills dentre as grades do filtro automático) -->
        <div class="pt-1">
          <div class="flex items-center justify-between mb-1.5">
            <span class="text-xs font-semibold text-gray-700">
              Filtrar por Especialidade(s) {{ isAbaApa ? 'APA' : 'EPO' }}:
            </span>
            <button
              v-if="gradesSelecionadasFiltro.length > 0"
              type="button"
              @click="gradesSelecionadasFiltro = []"
              class="text-[11px] text-indigo-600 hover:underline cursor-pointer"
            >
              Marcar todas ({{ gradesDisponiveisAbaAtual.length }})
            </button>
          </div>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="g in gradesDisponiveisAbaAtual"
              :key="g.sigla"
              type="button"
              @click="toggleGradeFiltro(g.sigla)"
              class="px-2.5 py-1 rounded-lg text-xs font-semibold border transition cursor-pointer flex items-center space-x-1.5"
              :class="gradesSelecionadasFiltro.length === 0 || gradesSelecionadasFiltro.includes(g.sigla)
                ? 'bg-indigo-600 text-white border-indigo-600 shadow-2xs'
                : 'bg-gray-50 text-gray-500 border-gray-200 hover:bg-gray-100'"
              :title="g.nome"
            >
              <span>{{ g.sigla }}</span>
              <span class="text-[10px] opacity-80 font-normal hidden sm:inline">({{ g.nome }})</span>
            </button>
          </div>
        </div>

        <!-- Filtros Específicos das Tabelas 2 e 4 (Exames Pré-Op e Consultas Pré-Op) -->
        <div v-if="abaAtiva === 'T2' || abaAtiva === 'T4'" class="pt-2 border-t border-gray-100 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
          <div class="form-group">
            <label class="form-label font-semibold text-xs">Filtrar por Grupo ou Exame Solicitado</label>
            <select v-model="filtroGrupoExame22" class="form-control text-xs py-1.5">
              <option value="">Todos os grupos e exames</option>
              <optgroup label="Por Grupo de Exames">
                <option v-for="grp in gruposExamesAtivos" :key="grp.id" :value="grp.id">
                  Grupo: {{ grp.nome }}
                </option>
              </optgroup>
              <optgroup v-if="examesMonitoradosAtivos.length > 0" label="Por Exame Específico Monitorado">
                <option v-for="ex in examesMonitoradosAtivos" :key="ex.sigla" :value="`EXAME:${ex.sigla}`">
                  {{ ex.sigla }} — {{ ex.descricao }} ({{ ex.grupoNome }})
                </option>
              </optgroup>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label font-semibold text-xs">Situação dos Exames Pré-Op</label>
            <select v-model="filtroSituacaoExames22" class="form-control text-xs py-1.5">
              <option value="">Qualquer situação</option>
              <option value="COM_EXAMES">Com pelo menos 1 exame solicitado</option>
              <option value="TODOS_LIBERADOS">Todos os exames solicitados Liberados</option>
              <option value="COM_PENDENTES">Com exame pendente / em execução</option>
              <option value="SEM_EXAMES">Sem exames pré-op solicitados</option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label font-semibold text-xs">Situação das Consultas Pré-Op</label>
            <select v-model="filtroSituacaoConsultaPreop22" class="form-control text-xs py-1.5">
              <option value="">Todas as situações</option>
              <option value="COM_CONSULTA">Com alguma consulta pré-op agendada/realizada</option>
              <option value="REALIZADA">Com consulta pré-op Realizada</option>
              <option value="AGENDADA">Com consulta pré-op Agendada (Hoje / Futuro)</option>
              <option value="NAO_REALIZADA">Com consulta pré-op Não Realizada (Data passada ou Faltosa)</option>
              <option value="AGENDADA_PASSADA">Com consulta pré-op Agendado (data passada)</option>
              <option value="FALTOSA">Com consulta pré-op Faltosa (Paciente / Profissional)</option>
              <option value="SEM_CONSULTA">Sem consulta pré-op registrada</option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label font-semibold text-xs">Consultas Pré-Operatórias</label>
            <select v-model="filtroGradeConsultaPreop22" class="form-control text-xs py-1.5">
              <option value="">Todas as consultas pré-op</option>
              <option v-for="gp in gradesPreopAtivas" :key="gp.sigla" :value="gp.sigla">
                {{ gp.sigla }} — {{ gp.nome }}
              </option>
            </select>
          </div>
        </div>

        <!-- Filtro Específico da Tabela 4 (Cirurgia pós-APA no AGHU) -->
        <div v-if="abaAtiva === 'T4'" class="pt-2 border-t border-gray-100 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
          <div class="form-group sm:col-span-2">
            <label class="form-label font-semibold text-xs">Cirurgia pós-APA (AGHU — data ≥ data da APA)</label>
            <select v-model="filtroCirurgiaPosApa4" class="form-control text-xs py-1.5">
              <option value="">Todas (Com ou sem cirurgia pós-APA)</option>
              <option value="COM_CIRURGIA">Sim — Com cirurgia registrada a partir da APA (qualquer status)</option>
              <option value="SEM_CIRURGIA">Não — Sem cirurgia registrada a partir da APA</option>
              <optgroup label="Sim — Filtrar por Status da Cirurgia no AGHU">
                <option value="RZDA">Sim — Realizada</option>
                <option value="AGND">Sim — Agendada</option>
                <option value="AGND_PASSADA">Sim — Agendada (data passada)</option>
                <option value="PREP">Sim — Em Preparo</option>
                <option value="CHAM">Sim — Chamada</option>
                <option value="TRAN">Sim — Em Transoperatório</option>
                <option value="CANC">Sim — Cancelada</option>
              </optgroup>
            </select>
          </div>
        </div>

        <!-- Filtro de Observação Vigente (Checkboxes no padrão de Pacientes LEC, disponível em todos os 6 painéis, classificações e subclassificações) -->
        <div class="pt-2 border-t border-gray-100 grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label
            class="flex items-center space-x-2 cursor-pointer select-none border px-3.5 py-2 rounded-lg transition shadow-sm"
            :class="filtroApenasComObservacaoVigente
              ? 'bg-amber-50 border-amber-300 hover:bg-amber-100/70'
              : 'bg-slate-50 border-slate-200 hover:bg-slate-100'"
          >
            <input
              type="checkbox"
              v-model="filtroApenasComObservacaoVigente"
              class="h-4 w-4 text-amber-600 rounded border-gray-300 focus:ring-amber-500 cursor-pointer"
            />
            <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes com observação vigente</span>
          </label>

          <label
            class="flex items-center space-x-2 cursor-pointer select-none border px-3.5 py-2 rounded-lg transition shadow-sm"
            :class="filtroApenasSemObservacaoVigente
              ? 'bg-indigo-50 border-indigo-300 hover:bg-indigo-100/70'
              : 'bg-slate-50 border-slate-200 hover:bg-slate-100'"
          >
            <input
              type="checkbox"
              v-model="filtroApenasSemObservacaoVigente"
              class="h-4 w-4 text-indigo-600 rounded border-gray-300 focus:ring-indigo-500 cursor-pointer"
            />
            <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes sem observação vigente</span>
          </label>
        </div>
      </div>
    </Card>

    <!-- Tabela de Dados do Estágio Selecionado -->
    <Card>
      <div class="flex flex-wrap items-center justify-between gap-2 pb-3 mb-3 border-b border-gray-100">
        <div class="text-xs text-gray-600">
          Exibindo <strong class="text-gray-900">{{ linhasFiltradas.length }}</strong> registro(s)
          <span class="text-gray-400">· Ordenação: {{ ordenacaoAtualTexto }}</span>
        </div>
        <button
          type="button"
          @click="exportarTabelaExcel"
          :disabled="loading"
          class="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold text-xs rounded-lg shadow-2xs transition cursor-pointer"
          :title="abaPossuiClassificacoes
            ? 'Exportar planilha Excel (.xlsx) deste painel com 1 aba para cada classificação/subclassificação mantendo os filtros aplicados'
            : 'Exportar planilha Excel (.xlsx) deste painel mantendo os filtros aplicados'"
        >
          <span>📥</span>
          <span>Exportar Excel (.xlsx)</span>
        </button>
      </div>

      <div v-if="loading" class="flex justify-center items-center py-12">
        <LoadingIndicator />
      </div>
      <div v-else-if="linhasFiltradas.length === 0" class="text-center py-12 text-gray-500">
        <p class="text-sm font-semibold text-gray-700">Nenhum paciente encontrado em {{ abaAtualInfo?.titulo }} com os filtros atuais.</p>
        <p class="text-xs text-gray-400 mt-1">Experimente ajustar os filtros acima ou ampliar a janela temporal do AGHU.</p>
      </div>
      <div v-else class="border border-gray-100 rounded-lg overflow-x-auto">
        <table class="w-full table-auto divide-y divide-gray-200 text-xs">
          <thead class="bg-gray-50">
            <tr>
              <th
                class="px-2 py-2.5 text-left font-bold text-gray-600 uppercase tracking-wider"
                :class="abaAtiva === 'T4' ? 'w-[215px]' : 'w-[240px]'"
              >
                Paciente (Prontuário / Nome)
              </th>
              <th
                class="px-2 py-2.5 text-left font-bold text-gray-600 uppercase tracking-wider leading-tight"
                :class="abaAtiva === 'T4' ? 'w-[106px]' : 'w-[122px]'"
              >
                Especialidade<br />{{ isAbaApa ? 'APA' : 'EPO' }}
              </th>
              <th class="px-2 py-2.5 text-center font-bold text-gray-600 uppercase tracking-wider leading-tight w-[78px]">
                Data da<br />{{ isAbaApa ? 'APA' : 'Consulta EPO' }}
              </th>
              <th
                class="px-2 py-2.5 text-center font-bold text-gray-600 uppercase tracking-wider leading-tight"
                :class="abaAtiva === 'T4' ? 'w-[98px]' : 'w-[112px]'"
              >
                Status da<br />{{ isAbaApa ? 'APA' : 'Consulta EPO' }}
              </th>
              <template v-if="abaAtiva === 'T2' || abaAtiva === 'T4'">
                <th
                  class="px-2 py-2.5 text-left font-bold text-gray-600 uppercase tracking-wider"
                  :class="abaAtiva === 'T4' ? 'min-w-[270px]' : 'min-w-[300px]'"
                >
                  Exames Pré-Operatórios Solicitados
                </th>
                <th
                  class="px-2 py-2.5 text-left font-bold text-gray-600 uppercase tracking-wider"
                  :class="abaAtiva === 'T4' ? 'w-[155px]' : 'w-[180px]'"
                >
                  Consultas Pré-Operatórias<br />
                  <span class="text-[10px] font-semibold text-gray-500">({{ siglasPreopTexto }})</span>
                </th>
              </template>
              <th
                v-if="abaAtiva === 'T4'"
                class="px-2 py-2.5 text-left font-bold text-gray-600 uppercase tracking-wider leading-tight w-[195px]"
              >
                Cirurgia pós-APA<br />
                <span class="text-[10px] font-semibold text-gray-500 normal-case">(AGHU · data ≥ APA)</span>
              </th>
              <th
                v-if="abaPossuiClassificacoes"
                class="px-2 py-2.5 text-left font-bold text-gray-600 uppercase tracking-wider"
                :class="abaAtiva === 'T4' ? 'w-[170px]' : 'w-[185px]'"
              >
                Classificação / Ação
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            <tr
              v-for="row in linhasPaginadas"
              :key="`${row.prontuario}-${row.grade_sigla}`"
              class="hover:bg-slate-50/80 transition"
            >
              <!-- Retângulo clicável envolvendo Prontuário e Nome do Paciente (amarelado quando há observação vigente) -->
              <td class="px-2 py-2.5 align-top" :class="abaAtiva === 'T4' ? 'w-[215px] max-w-[230px]' : 'w-[240px] max-w-[260px]'">
                <div
                  role="button"
                  tabindex="0"
                  @click="abrirCardPaciente(row)"
                  @keydown.enter.prevent="abrirCardPaciente(row)"
                  class="group relative w-full text-left p-2 rounded-xl border-2 transition cursor-pointer shadow-2xs space-y-1"
                  :class="row.observacao_vigente
                    ? 'bg-amber-50/95 border-amber-300 hover:bg-amber-100/80 hover:border-amber-400'
                    : 'bg-slate-50/70 border-slate-200 hover:bg-indigo-50/50 hover:border-indigo-300'"
                  :title="row.observacao_vigente
                    ? `Observação vigente: ${row.observacao_vigente.texto} — Clique para abrir o card e a linha do tempo`
                    : 'Clique para abrir o card do paciente, adicionar observação e ver a linha do tempo'"
                >
                  <div class="flex items-center justify-between gap-1 flex-wrap">
                    <div class="flex items-center gap-1 flex-wrap min-w-0">
                      <span
                        class="font-mono font-extrabold text-[11px] px-1.5 py-0.5 rounded"
                        :class="row.observacao_vigente
                          ? 'bg-amber-200/80 text-amber-950'
                          : 'bg-indigo-100/80 text-indigo-900'"
                      >
                        #{{ row.prontuario }}
                      </span>
                      <button
                        type="button"
                        @click.stop="buscaGlobalProntuario = row.prontuario"
                        class="px-1 py-0.5 rounded text-[10px] text-slate-500 hover:text-indigo-700 hover:bg-white/80 transition cursor-pointer"
                        title="Localizar este prontuário na busca global"
                      >
                        🔎
                      </button>
                    </div>
                    <div class="flex items-center gap-1 shrink-0">
                      <span
                        v-if="row.observacao_vigente"
                        class="px-1.5 py-0.5 rounded-md text-[8.5px] font-extrabold uppercase tracking-wide bg-amber-400/90 text-amber-950 border border-amber-500/60 shadow-2xs whitespace-nowrap"
                      >
                        Observação vigente
                      </span>
                      <span
                        v-else-if="row.total_observacoes > 0"
                        class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-200/80 text-slate-600"
                        :title="`${row.total_observacoes} observação(ões) anterior(es) registrada(s)`"
                      >
                        📝 {{ row.total_observacoes }}
                      </span>
                    </div>
                  </div>

                  <div class="flex items-center gap-1 flex-wrap">
                    <span class="font-bold text-gray-900 text-[11.5px] leading-snug break-words group-hover:text-indigo-950">
                      {{ row.nome_paciente }}
                    </span>
                    <span
                      v-if="row.possui_nome_social"
                      class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-purple-100 text-purple-800 border border-purple-200 uppercase"
                    >
                      Nome Social
                    </span>
                  </div>

                  <div v-if="row.dt_nascimento" class="text-[10px] text-gray-500 leading-tight">
                    Nasc.: {{ formatarData(row.dt_nascimento) }}
                  </div>
                  <div
                    v-if="row.observacao_vigente"
                    class="text-[10px] text-amber-950/90 bg-amber-100/70 border border-amber-200/80 rounded-md px-1.5 py-0.5 line-clamp-2 leading-snug"
                  >
                    📝 {{ row.observacao_vigente.texto }}
                  </div>
                </div>
              </td>

              <!-- Grade da Consulta (largura reduzida + nome completo abaixo do card) -->
              <td class="px-2 py-2.5 align-top w-[122px] max-w-[132px]">
                <div class="inline-flex items-center space-x-1 px-2 py-0.5 rounded bg-slate-100 border border-slate-200 text-slate-800 font-bold text-[11px]">
                  <span>{{ row.grade_sigla }}</span>
                  <span v-if="row.grd_seq" class="text-[9px] font-mono text-slate-500">(#{{ row.grd_seq }})</span>
                </div>
                <div class="text-[10px] text-gray-600 mt-1 font-medium leading-tight break-words">
                  {{ row.grade_nome }}
                </div>
              </td>

              <!-- Data da Consulta (largura reduzida com data e hora empilhadas) -->
              <td class="px-2 py-2.5 text-center font-mono text-gray-800 font-semibold align-top w-[92px]">
                <div class="text-[11px] leading-tight">{{ formatarData(row.data_consulta) }}</div>
                <div v-if="formatarHora(row.data_consulta)" class="text-[10px] text-gray-500 mt-0.5">
                  {{ formatarHora(row.data_consulta) }}
                </div>
                <div
                  v-if="row.fora_janela_aghu"
                  class="relative inline-flex mt-1 group/fj"
                >
                  <span class="inline-flex items-center justify-center px-1.5 py-0.5 rounded text-[9px] font-sans font-bold bg-amber-100 text-amber-900 border border-amber-300 leading-tight text-center whitespace-normal cursor-default">
                    Fora da janela temporal do AGHU selecionada
                  </span>
                  <div
                    role="tooltip"
                    class="pointer-events-none opacity-0 invisible group-hover/fj:opacity-100 group-hover/fj:visible transition-opacity duration-150 absolute left-full ml-1.5 top-1/2 -translate-y-1/2 w-56 p-2 rounded-lg bg-slate-900 text-white text-[10.5px] font-sans font-normal leading-snug shadow-lg border border-slate-700 z-50 text-left whitespace-normal"
                  >
                    Consulta anterior à janela AGHU de {{ janelaMeses }} meses — mantido visível por possuir ação pendente, reagendamento futuro ou observação vigente na Lista Principal.
                  </div>
                </div>
              </td>

              <!-- Status da Consulta (largura reduzida com quebra de linha inteligente) -->
              <td class="px-2 py-2.5 text-center align-top w-[112px] max-w-[125px]">
                <div class="inline-flex flex-col items-center gap-1">
                  <span :class="getStatusConsultaBadgeClass(row.status)" class="whitespace-normal leading-tight text-center" :title="row.status_detalhe">
                    {{ row.status_detalhe || row.status }}
                  </span>
                  <!-- Caso promovido por 'Realizada (sem registro no AGHU)' de T1_2 -> T2 ou T3_2 -> T4 -->
                  <div
                    v-if="row.promovido_sem_registro && row.promocao_info"
                    class="p-1 rounded-md bg-amber-50 border border-amber-200 text-[9.5px] text-amber-900 flex flex-col items-center gap-1 whitespace-normal leading-tight"
                  >
                    <span>
                      Orig.: <strong>{{ row.status_original_aghu }}</strong>
                    </span>
                    <button
                      type="button"
                      @click="solicitarConfirmacaoDesfazer(row, row.promocao_info, true)"
                      :disabled="processandoClassificacao"
                      class="px-1.5 py-0.5 rounded bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 font-bold cursor-pointer transition text-[9.5px]"
                      title="Desfazer classificação 'Realizada (sem registro no AGHU)' e retornar paciente para o painel anterior"
                    >
                      ↩ Desfazer
                    </button>
                  </div>
                </div>
              </td>

              <!-- Colunas das Tabelas 2 e 4: Cards de Exames Pré-Op e Consultas Pré-Op -->
              <template v-if="abaAtiva === 'T2' || abaAtiva === 'T4'">
                <!-- Cards de Exames Pré-Operatórios Solicitados (Padrão: Ver todos) -->
                <td
                  class="px-2 py-2.5 align-top"
                  :class="abaAtiva === 'T4' ? 'min-w-[270px]' : 'min-w-[300px]'"
                >
                  <div v-if="!row.exames_solicitados || row.exames_solicitados.length === 0" class="text-[11px] text-gray-400 italic">
                    Nenhum exame pré-op solicitado no período
                  </div>
                  <div v-else class="space-y-1.5">
                    <!-- Resumo de liberação dos exames -->
                    <div class="flex items-center justify-between gap-2 flex-wrap">
                      <span
                        class="text-[10px] font-bold px-2 py-0.5 rounded-full border"
                        :class="contarExamesLiberados(row.exames_solicitados) === row.exames_solicitados.length
                          ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                          : 'bg-amber-50 text-amber-800 border-amber-200'"
                      >
                        {{ contarExamesLiberados(row.exames_solicitados) }}/{{ row.exames_solicitados.length }} Liberado(s)
                      </span>
                      <button
                        v-if="row.exames_solicitados.length > 6"
                        type="button"
                        @click="toggleRecolherExames(row.prontuario)"
                        class="text-[10px] font-semibold text-indigo-600 hover:text-indigo-800 cursor-pointer"
                      >
                        {{ examesRecolhidos[row.prontuario] ? `Ver todos (${row.exames_solicitados.length}) ▼` : 'Recolher ▲' }}
                      </button>
                    </div>

                    <!-- Grid Responsivo Automático de Cards de Exames (items-start evita esticar cards menores ao lado de cards maiores) -->
                    <div class="grid grid-cols-[repeat(auto-fill,minmax(130px,1fr))] items-start gap-1.5">
                      <div
                        v-for="ex in obterExamesVisiveis(row)"
                        :key="ex.sigla"
                        class="min-w-0 overflow-hidden px-2 py-1 rounded-md border text-[10px] flex flex-col shadow-2xs"
                        :class="temDivergenciaStatusVisivelCard(chaveCardExame(row, ex), ex) ? 'bg-white border-slate-300 text-slate-900' : getCardExameClass(ex.cor)"
                        :title="`${ex.grupo_nome}: ${ex.nome} (${ex.sigla}) - ${obterOcorrenciasCard(ex).map((o: any) => `${o.status} (${formatarData(o.data)})`).join(' → ')}`"
                      >
                        <div class="flex items-start justify-between gap-1 min-w-0">
                          <span class="min-w-0 font-bold leading-tight break-words">{{ ex.nome }}</span>
                          <span
                            class="font-mono text-[9px] font-bold px-1 rounded shrink-0"
                            :class="temDivergenciaStatusVisivelCard(chaveCardExame(row, ex), ex) ? 'bg-slate-100 text-slate-700' : 'bg-black/5'"
                          >
                            {{ ex.sigla }}
                          </span>
                        </div>
                        <div
                          class="mt-1 pt-1 border-t flex flex-col gap-0.5 text-[9.5px]"
                          :class="temDivergenciaStatusVisivelCard(chaveCardExame(row, ex), ex) ? 'border-slate-200' : 'border-black/10'"
                        >
                          <div
                            v-if="obterRestantesOcorrenciasCard(chaveCardExame(row, ex), ex) > 0 || obterLimiteOcorrenciasCard(chaveCardExame(row, ex)) > LIMITE_INICIAL_OCORRENCIAS_CARD"
                            class="flex items-center justify-between gap-1 mb-0.5"
                          >
                            <button
                              v-if="obterRestantesOcorrenciasCard(chaveCardExame(row, ex), ex) > 0"
                              type="button"
                              @click="verMaisOcorrenciasCard(chaveCardExame(row, ex))"
                              class="px-1.5 py-0.5 rounded bg-white/85 hover:bg-white border border-black/15 text-[9px] font-bold text-slate-700 cursor-pointer transition leading-tight"
                              :title="`Exibir mais ${Math.min(3, obterRestantesOcorrenciasCard(chaveCardExame(row, ex), ex))} anterior(es) (${obterRestantesOcorrenciasCard(chaveCardExame(row, ex), ex)} restante(s) de ${obterOcorrenciasCard(ex).length})`"
                            >
                              ▲ {{ formatarTextoVerAnteriores(obterRestantesOcorrenciasCard(chaveCardExame(row, ex), ex)) }}
                            </button>
                            <span v-else class="text-[9px] opacity-70">Todas ({{ obterOcorrenciasCard(ex).length }})</span>
                            <button
                              v-if="obterLimiteOcorrenciasCard(chaveCardExame(row, ex)) > LIMITE_INICIAL_OCORRENCIAS_CARD"
                              type="button"
                              @click="recolherOcorrenciasCard(chaveCardExame(row, ex))"
                              class="text-[9px] font-semibold opacity-75 hover:opacity-100 hover:underline cursor-pointer leading-tight shrink-0"
                              title="Voltar a exibir apenas os 3 mais recentes"
                            >
                              Recolher
                            </button>
                          </div>
                          <div
                            v-for="(oc, ocIdx) in obterOcorrenciasVisiveisCard(chaveCardExame(row, ex), ex)"
                            :key="`${ex.sigla}-${ocIdx}-${oc.data}`"
                            class="flex items-center justify-between flex-wrap gap-x-1.5 gap-y-0.5"
                            :class="temDivergenciaStatusVisivelCard(chaveCardExame(row, ex), ex)
                              ? `${getCardExameClass(oc.cor)} px-1.5 py-0.5 rounded border`
                              : (ocIdx > 0 ? 'pt-0.5 border-t border-black/5' : '')"
                          >
                            <span class="font-extrabold uppercase leading-tight break-words">{{ oc.status }}</span>
                            <span class="font-mono opacity-90 shrink-0 leading-tight">{{ formatarData(oc.data) }}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </td>

                <!-- Cards de Consultas Pré-Operatórias Solicitadas -->
                <td
                  class="px-2 py-2.5 align-top"
                  :class="abaAtiva === 'T4' ? 'w-[155px] max-w-[170px]' : 'w-[180px] max-w-[195px]'"
                >
                  <div v-if="!row.consultas_preop || row.consultas_preop.length === 0" class="text-[10.5px] text-gray-400 italic">
                    Nenhuma consulta pré-op registrada
                  </div>
                  <div v-else class="flex flex-col gap-1">
                    <div
                      v-for="cp in row.consultas_preop"
                      :key="cp.sigla"
                      class="min-w-0 overflow-hidden px-2 py-1 rounded-md border text-[10px] flex flex-col shadow-2xs"
                      :class="temDivergenciaStatusVisivelCard(chaveCardConsultaPreop(row, cp), cp) ? 'bg-white border-slate-300 text-slate-900' : getCardConsultaPreopClass(cp.status)"
                      :title="`${cp.sigla} - ${cp.nome} | ${obterOcorrenciasCard(cp).map((o: any) => `${o.status} (${formatarDataHora(o.data)})`).join(' → ')}`"
                    >
                      <div class="min-w-0 break-words leading-tight">
                        <span class="font-extrabold">{{ cp.sigla }}</span>
                        <span class="text-[9.5px] opacity-90 ml-1">— {{ cp.nome }}</span>
                      </div>
                      <div
                        class="mt-1 pt-1 border-t flex flex-col gap-0.5 text-[9.5px]"
                        :class="temDivergenciaStatusVisivelCard(chaveCardConsultaPreop(row, cp), cp) ? 'border-slate-200' : 'border-black/10'"
                      >
                        <div
                          v-if="obterRestantesOcorrenciasCard(chaveCardConsultaPreop(row, cp), cp) > 0 || obterLimiteOcorrenciasCard(chaveCardConsultaPreop(row, cp)) > LIMITE_INICIAL_OCORRENCIAS_CARD"
                          class="flex items-center justify-between gap-1 mb-0.5"
                        >
                          <button
                            v-if="obterRestantesOcorrenciasCard(chaveCardConsultaPreop(row, cp), cp) > 0"
                            type="button"
                            @click="verMaisOcorrenciasCard(chaveCardConsultaPreop(row, cp))"
                            class="px-1.5 py-0.5 rounded bg-white/85 hover:bg-white border border-black/15 text-[9px] font-bold text-slate-700 cursor-pointer transition leading-tight"
                            :title="`Exibir mais ${Math.min(3, obterRestantesOcorrenciasCard(chaveCardConsultaPreop(row, cp), cp))} anterior(es) (${obterRestantesOcorrenciasCard(chaveCardConsultaPreop(row, cp), cp)} restante(s) de ${obterOcorrenciasCard(cp).length})`"
                          >
                            ▲ {{ formatarTextoVerAnteriores(obterRestantesOcorrenciasCard(chaveCardConsultaPreop(row, cp), cp)) }}
                          </button>
                          <span v-else class="text-[9px] opacity-70">Todas ({{ obterOcorrenciasCard(cp).length }})</span>
                          <button
                            v-if="obterLimiteOcorrenciasCard(chaveCardConsultaPreop(row, cp)) > LIMITE_INICIAL_OCORRENCIAS_CARD"
                            type="button"
                            @click="recolherOcorrenciasCard(chaveCardConsultaPreop(row, cp))"
                            class="text-[9px] font-semibold opacity-75 hover:opacity-100 hover:underline cursor-pointer leading-tight shrink-0"
                            title="Voltar a exibir apenas as 3 mais recentes"
                          >
                            Recolher
                          </button>
                        </div>
                        <div
                          v-for="(oc, ocIdx) in obterOcorrenciasVisiveisCard(chaveCardConsultaPreop(row, cp), cp)"
                          :key="`${cp.sigla}-${ocIdx}-${oc.data}`"
                          class="flex items-center justify-between flex-wrap gap-x-1.5 gap-y-0.5"
                          :class="temDivergenciaStatusVisivelCard(chaveCardConsultaPreop(row, cp), cp)
                            ? `${getCardConsultaPreopClass(oc.status)} px-1.5 py-0.5 rounded border`
                            : (ocIdx > 0 ? 'pt-0.5 border-t border-black/5' : '')"
                        >
                          <span class="font-extrabold uppercase leading-tight">{{ oc.status }}</span>
                          <span class="font-mono opacity-90 shrink-0 leading-tight">{{ formatarDataHora(oc.data) }}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </td>
              </template>

              <!-- Coluna exclusiva de APA realizada: Cirurgia pós-APA no AGHU (data >= data da APA) -->
              <td v-if="abaAtiva === 'T4'" class="px-2 py-2.5 align-top w-[195px] max-w-[215px]">
                <div v-if="!row.cirurgias_pos_apa || row.cirurgias_pos_apa.length === 0" class="space-y-1">
                  <span class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 text-slate-600 border border-slate-200">
                    Não há
                  </span>
                  <div class="text-[10px] text-gray-400 italic leading-tight">
                    Sem cirurgia registrada a partir da APA
                  </div>
                </div>
                <div v-else class="space-y-1">
                  <div class="flex items-center justify-between">
                    <span
                      class="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-emerald-100 text-emerald-900 border border-emerald-200"
                      :title="`${row.cirurgias_pos_apa.length} procedimento(s) único(s) · ${contarTotalRegistrosCirurgiasPosApa(row.cirurgias_pos_apa)} registro(s) cirúrgico(s) pós-APA`"
                    >
                      <template v-if="contarTotalRegistrosCirurgiasPosApa(row.cirurgias_pos_apa) > row.cirurgias_pos_apa.length">
                        Sim ({{ row.cirurgias_pos_apa.length }} proc. · {{ contarTotalRegistrosCirurgiasPosApa(row.cirurgias_pos_apa) }} reg.)
                      </template>
                      <template v-else>
                        Sim ({{ row.cirurgias_pos_apa.length }})
                      </template>
                    </span>
                  </div>
                  <div class="flex flex-col gap-1">
                    <div
                      v-for="crg in row.cirurgias_pos_apa"
                      :key="crg.procedimento_id ?? crg.procedimento_nome ?? crg.crg_seq"
                      class="min-w-0 overflow-hidden px-2 py-1 rounded-md border text-[10px] flex flex-col shadow-2xs"
                      :class="temDivergenciaStatusVisivelCard(chaveCardCirurgia(row, crg), crg) ? 'bg-white border-slate-300 text-slate-900' : getCardCirurgiaClass(crg.cor)"
                      :title="`Proc. #${crg.procedimento_id ?? '—'} — ${crg.procedimento_nome}${crg.especialidade_sigla || crg.especialidade_nome ? ` · Esp.: ${[crg.especialidade_sigla, crg.especialidade_nome].filter(Boolean).join(' — ')}` : ''} | ${obterOcorrenciasCard(crg).map((o: any) => `#${o.crg_seq} ${o.status} (${formatarDataHora(o.data)})`).join(' → ')}`"
                    >
                      <div class="min-w-0 leading-tight break-words">
                        <span v-if="crg.procedimento_id !== null && crg.procedimento_id !== undefined" class="font-mono font-extrabold text-[9.5px] mr-1">
                          #{{ crg.procedimento_id }}
                        </span>
                        <span class="font-bold">{{ crg.procedimento_nome }}</span>
                      </div>
                      <div
                        v-if="crg.especialidade_sigla || crg.especialidade_nome"
                        class="mt-1 flex items-baseline gap-1 flex-wrap text-[9.5px] leading-tight opacity-95"
                      >
                        <span
                          v-if="crg.especialidade_sigla"
                          class="font-mono font-extrabold px-1 rounded shrink-0"
                          :class="temDivergenciaStatusVisivelCard(chaveCardCirurgia(row, crg), crg) ? 'bg-slate-100 text-slate-700' : 'bg-black/10'"
                        >
                          {{ crg.especialidade_sigla }}
                        </span>
                        <span v-if="crg.especialidade_nome" class="min-w-0 font-semibold break-words">
                          {{ crg.especialidade_nome }}
                        </span>
                      </div>
                      <div
                        class="mt-1 pt-1 border-t flex flex-col gap-0.5 text-[9.5px]"
                        :class="temDivergenciaStatusVisivelCard(chaveCardCirurgia(row, crg), crg) ? 'border-slate-200' : 'border-black/10'"
                      >
                        <div
                          v-if="obterRestantesOcorrenciasCard(chaveCardCirurgia(row, crg), crg) > 0 || obterLimiteOcorrenciasCard(chaveCardCirurgia(row, crg)) > LIMITE_INICIAL_OCORRENCIAS_CARD"
                          class="flex items-center justify-between gap-1 mb-0.5"
                        >
                          <button
                            v-if="obterRestantesOcorrenciasCard(chaveCardCirurgia(row, crg), crg) > 0"
                            type="button"
                            @click="verMaisOcorrenciasCard(chaveCardCirurgia(row, crg))"
                            class="px-1.5 py-0.5 rounded bg-white/85 hover:bg-white border border-black/15 text-[9px] font-bold text-slate-700 cursor-pointer transition leading-tight"
                            :title="`Exibir mais ${Math.min(3, obterRestantesOcorrenciasCard(chaveCardCirurgia(row, crg), crg))} anterior(es) (${obterRestantesOcorrenciasCard(chaveCardCirurgia(row, crg), crg)} restante(s) de ${obterOcorrenciasCard(crg).length})`"
                          >
                            ▲ {{ formatarTextoVerAnteriores(obterRestantesOcorrenciasCard(chaveCardCirurgia(row, crg), crg)) }}
                          </button>
                          <span v-else class="text-[9px] opacity-70">Todas ({{ obterOcorrenciasCard(crg).length }})</span>
                          <button
                            v-if="obterLimiteOcorrenciasCard(chaveCardCirurgia(row, crg)) > LIMITE_INICIAL_OCORRENCIAS_CARD"
                            type="button"
                            @click="recolherOcorrenciasCard(chaveCardCirurgia(row, crg))"
                            class="text-[9px] font-semibold opacity-75 hover:opacity-100 hover:underline cursor-pointer leading-tight shrink-0"
                            title="Voltar a exibir apenas as 3 mais recentes"
                          >
                            Recolher
                          </button>
                        </div>
                        <div
                          v-for="(oc, ocIdx) in obterOcorrenciasVisiveisCard(chaveCardCirurgia(row, crg), crg)"
                          :key="`${crg.procedimento_id ?? crg.crg_seq}-${oc.crg_seq ?? ocIdx}`"
                          class="flex items-center justify-between flex-wrap gap-x-1.5 gap-y-0.5"
                          :class="temDivergenciaStatusVisivelCard(chaveCardCirurgia(row, crg), crg)
                            ? `${getCardCirurgiaClass(oc.cor)} px-1.5 py-0.5 rounded border`
                            : (ocIdx > 0 ? 'pt-0.5 border-t border-black/5' : '')"
                        >
                          <span class="font-extrabold uppercase leading-tight">{{ oc.status }}</span>
                          <span class="font-mono opacity-90 shrink-0 leading-tight">{{ formatarDataHora(oc.data) }}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </td>

              <!-- Coluna de Classificação / Ação nas Tabelas 1.2, 2, 3.2 e 4 -->
              <td v-if="abaPossuiClassificacoes" class="px-2.5 py-2.5 align-top w-[185px] max-w-[200px]">
                <!-- Se o paciente está na Lista Principal: exibe os botões de classificação disponíveis para esta tabela -->
                <div v-if="!row.classificacao_info" class="flex flex-col gap-1">
                  <button
                    v-for="opt in opcoesClassificacaoAbaAtual"
                    :key="opt.codigo"
                    type="button"
                    @click="solicitarConfirmacaoClassificar(row, opt)"
                    :disabled="processandoClassificacao"
                    class="px-2 py-1 rounded-md border text-left text-[10.5px] font-bold transition cursor-pointer flex items-center justify-between gap-1 leading-tight"
                    :class="opt.btnClass"
                    :title="opt.hint"
                  >
                    <span>{{ opt.icone }} {{ opt.label }}</span>
                    <span class="text-[10px] opacity-75 shrink-0">➔</span>
                  </button>
                </div>

                <!-- Se o paciente já está classificado (exibido na respectiva Subtabela): exibe o Card da Classificação com ações específicas -->
                <div
                  v-else-if="isClassificacaoReagendamentoTriplo(row.classificacao_info)"
                  class="p-2 rounded-xl border text-[11px] space-y-1.5 shadow-2xs"
                  :class="obterSubstatusReagendamentoRow(row) === 'FUTURO'
                    ? 'bg-indigo-50/90 border-indigo-300 text-indigo-950'
                    : (obterSubstatusReagendamentoRow(row) === 'SOLICITADO'
                        ? 'bg-emerald-50/90 border-emerald-300 text-emerald-950'
                        : 'bg-red-50/90 border-red-300 text-red-950')"
                >
                  <div class="flex items-start justify-between gap-1.5">
                    <div class="space-y-0.5 min-w-0">
                      <div class="font-extrabold leading-tight">
                        {{ row.classificacao_info.label }}
                      </div>
                      <span
                        class="inline-block px-1.5 py-0.5 rounded text-[9.5px] font-bold border"
                        :class="obterSubstatusReagendamentoRow(row) === 'FUTURO'
                          ? 'bg-indigo-100 text-indigo-900 border-indigo-300'
                          : (obterSubstatusReagendamentoRow(row) === 'SOLICITADO'
                              ? 'bg-emerald-100 text-emerald-900 border-emerald-300'
                              : 'bg-red-100 text-red-900 border-red-300')"
                      >
                        {{ obterSubstatusReagendamentoRow(row) === 'FUTURO'
                          ? '1. Reagendamento futuro'
                          : (obterSubstatusReagendamentoRow(row) === 'SOLICITADO'
                              ? '3. Reagendamento solicitado'
                              : '2. Reagendamento imediato') }}
                      </span>
                    </div>

                    <!-- Cancelar (Futuro: 2 destinos | Imediato: 3 destinos) ou Desfazer (Solicitado: 4 destinos) -->
                    <button
                      v-if="obterSubstatusReagendamentoRow(row) !== 'SOLICITADO'"
                      type="button"
                      @click="abrirModalTransicaoDestino(row, row.classificacao_info, 'CANCELAR')"
                      :disabled="processandoClassificacao"
                      class="px-1.5 py-0.5 rounded bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 text-[9.5px] font-bold cursor-pointer shrink-0 transition"
                      title="Cancelar e escolher o destino do paciente"
                    >
                      ✕ Cancelar
                    </button>
                    <button
                      v-else
                      type="button"
                      @click="abrirModalTransicaoDestino(row, row.classificacao_info, 'DESFAZER')"
                      :disabled="processandoClassificacao"
                      class="px-1.5 py-0.5 rounded bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 text-[9.5px] font-bold cursor-pointer shrink-0 transition"
                      title="Desfazer e escolher o destino do paciente"
                    >
                      ↩ Desfazer
                    </button>
                  </div>

                  <!-- Especialidade cirúrgica indicada (visível em 1. Futuro, 2. Imediato e preservada em 3. Solicitado) -->
                  <div
                    v-if="row.classificacao_info.especialidade_indicada"
                    class="px-2 py-1 rounded-lg bg-amber-100 border border-amber-300 text-amber-950 text-[10.5px] font-extrabold leading-snug flex items-start gap-1"
                    title="Especialidade cirúrgica indicada para orientar a escolha da grade EPO/APA"
                  >
                    <span class="shrink-0">🏷️</span>
                    <span class="whitespace-normal break-words">Esp. indicada: {{ row.classificacao_info.especialidade_indicada }}</span>
                  </div>

                  <!-- Ação em 1. Reagendamento futuro: enviar para 2. Reagendamento imediato -->
                  <div v-if="obterSubstatusReagendamentoRow(row) === 'FUTURO'" class="pt-1.5 border-t border-black/10">
                    <button
                      type="button"
                      @click="abrirModalPromoverFuturo(row, row.classificacao_info)"
                      :disabled="processandoClassificacao"
                      class="w-full px-2.5 py-2 rounded-lg bg-amber-600 hover:bg-amber-700 text-white border border-amber-700 text-[11px] font-extrabold flex items-center justify-center space-x-1.5 cursor-pointer transition shadow-2xs"
                    >
                      <span>📅</span>
                      <span>{{ row.classificacao_info.classificacao === 'REAGENDAR_EPO' ? 'Reagendar EPO' : 'Reagendar APA' }}</span>
                      <span class="text-[10px]">➔</span>
                    </button>
                  </div>

                  <!-- Ação em 2. Reagendamento imediato: Dar check na ação pendente -->
                  <div v-else-if="obterSubstatusReagendamentoRow(row) === 'IMEDIATO'" class="pt-1.5 border-t border-black/10">
                    <button
                      type="button"
                      @click="solicitarConfirmacaoTicar(row, row.classificacao_info)"
                      :disabled="processandoClassificacao"
                      class="w-full p-2 rounded-lg border text-left text-[11px] font-bold flex items-center space-x-2.5 cursor-pointer transition shadow-2xs bg-white text-red-900 border-red-300 hover:bg-red-50"
                    >
                      <span class="w-6 h-6 rounded-md border-2 flex items-center justify-center shrink-0 transition bg-white border-red-500 text-transparent"></span>
                      <span class="leading-tight">Ação pendente — Marcar como solicitada</span>
                    </button>
                    <div class="text-[9.5px] opacity-85 mt-1 leading-tight">
                      Solicitado imediato em {{ formatarDataHora(row.classificacao_info.data_reagendamento_pendente || row.classificacao_info.data_classificacao) }}
                    </div>
                  </div>

                  <!-- Ação em 3. Reagendamento solicitado: Exibe check concluído (clicar também abre opções de Desfazer) -->
                  <div v-else class="pt-1.5 border-t border-black/10">
                    <button
                      type="button"
                      @click="abrirModalTransicaoDestino(row, row.classificacao_info, 'DESFAZER')"
                      :disabled="processandoClassificacao"
                      class="w-full p-2 rounded-lg border text-left text-[11px] font-bold flex items-center space-x-2.5 cursor-pointer transition shadow-2xs bg-emerald-600 text-white border-emerald-700 hover:bg-emerald-700"
                    >
                      <span class="w-6 h-6 rounded-md border-2 flex items-center justify-center shrink-0 transition bg-white border-white text-emerald-700">
                        <svg class="w-4 h-4 stroke-[3]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                        </svg>
                      </span>
                      <span class="leading-tight">Solicitada</span>
                    </button>
                    <div v-if="row.classificacao_info.data_acao" class="text-[9.5px] opacity-85 mt-1 leading-tight">
                      Check dado em {{ formatarDataHora(row.classificacao_info.data_acao) }} ({{ row.classificacao_info.usuario_acao }})
                    </div>
                  </div>

                  <div class="text-[9.5px] opacity-75 pt-1 border-t border-black/10 leading-tight">
                    Classificado em {{ formatarDataHora(row.classificacao_info.data_classificacao) }} ({{ row.classificacao_info.usuario_classificacao }})
                  </div>
                </div>

                <!-- Card padrão para as demais classificações (T2 Agendar APA, T4 Paciente "liberado para cirurgia" no Sistema LEC, Sem seguimento, Procedimento já realizado) -->
                <div
                  v-else
                  class="p-2 rounded-xl border text-[11px] space-y-1.5 shadow-2xs"
                  :class="row.classificacao_info.requer_acao
                    ? (row.classificacao_info.acao_realizada ? 'bg-emerald-50/90 border-emerald-300 text-emerald-950' : 'bg-red-50/90 border-red-300 text-red-950')
                    : (row.classificacao_info.classificacao === 'PACIENTE_PRONTO_LEC'
                        ? 'bg-emerald-50/90 border-emerald-300 text-emerald-950'
                        : 'bg-slate-100 border-slate-300 text-slate-900')"
                >
                  <div class="flex items-start justify-between gap-1.5">
                    <div class="font-extrabold leading-tight">
                      {{ row.classificacao_info.label }}
                    </div>
                    <!-- Se requer_acao e check ainda não foi dado (Ações Pendentes): botão '✕ Cancelar' (cancela a solicitação e volta para Lista Principal) -->
                    <button
                      v-if="row.classificacao_info.requer_acao && !row.classificacao_info.acao_realizada"
                      type="button"
                      @click="solicitarConfirmacaoDesfazer(row, row.classificacao_info, false)"
                      :disabled="processandoClassificacao"
                      class="px-1.5 py-0.5 rounded bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 text-[9.5px] font-bold cursor-pointer shrink-0 transition"
                      title="Cancelar esta solicitação pendente e retornar o paciente para a Lista Principal"
                    >
                      ✕ Cancelar
                    </button>
                    <!-- Se ação já solicitada (check dado) ou ação direta: botão '↩ Desfazer' -->
                    <button
                      v-else
                      type="button"
                      @click="row.classificacao_info.requer_acao && row.classificacao_info.acao_realizada
                        ? solicitarConfirmacaoTicar(row, row.classificacao_info)
                        : solicitarConfirmacaoDesfazer(row, row.classificacao_info, false)"
                      :disabled="processandoClassificacao"
                      class="px-1.5 py-0.5 rounded bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 text-[9.5px] font-bold cursor-pointer shrink-0 transition"
                      :title="row.classificacao_info.requer_acao && row.classificacao_info.acao_realizada
                        ? `Desfazer marcação (retornar paciente para ${obterRotulosSubdivisaoDupla(row.classificacao_info.classificacao).pendente})`
                        : 'Desfazer esta classificação e retornar o paciente para a Lista Principal'"
                    >
                      ↩ Desfazer
                    </button>
                  </div>

                  <!-- Especialidade cirúrgica indicada (ex.: Agendar consulta APA) -->
                  <div
                    v-if="row.classificacao_info.especialidade_indicada"
                    class="px-2 py-1 rounded-lg bg-amber-100 border border-amber-300 text-amber-950 text-[10.5px] font-extrabold leading-snug flex items-start gap-1"
                    title="Especialidade cirúrgica indicada para orientar a escolha da grade EPO/APA"
                  >
                    <span class="shrink-0">🏷️</span>
                    <span class="whitespace-normal break-words">Esp. indicada: {{ row.classificacao_info.especialidade_indicada }}</span>
                  </div>

                  <!-- Selo de confirmação para Paciente "liberado para cirurgia" no Sistema LEC -->
                  <div
                    v-if="row.classificacao_info.classificacao === 'PACIENTE_PRONTO_LEC'"
                    class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9.5px] font-bold bg-emerald-100 text-emerald-900 border border-emerald-300"
                  >
                    <span>✅</span>
                    <span>Status confirmado no Sistema LEC</span>
                  </div>

                  <!-- Controle de Indicação de Cumprimento da Ação Pendente ('Solicitada') com Quadradinho Maior -->
                  <div v-if="row.classificacao_info.requer_acao" class="pt-1.5 border-t border-black/10">
                    <button
                      type="button"
                      @click="solicitarConfirmacaoTicar(row, row.classificacao_info)"
                      :disabled="processandoClassificacao"
                      class="w-full p-2 rounded-lg border text-left text-[11px] font-bold flex items-center space-x-2.5 cursor-pointer transition shadow-2xs"
                      :class="row.classificacao_info.acao_realizada
                        ? 'bg-emerald-600 text-white border-emerald-700 hover:bg-emerald-700'
                        : 'bg-white text-red-900 border-red-300 hover:bg-red-50'"
                    >
                      <!-- Quadradinho de Checkbox Ampliado (24x24px) -->
                      <span
                        class="w-6 h-6 rounded-md border-2 flex items-center justify-center shrink-0 transition"
                        :class="row.classificacao_info.acao_realizada
                          ? 'bg-white border-white text-emerald-700'
                          : 'bg-white border-red-500 text-transparent'"
                      >
                        <svg v-if="row.classificacao_info.acao_realizada" class="w-4 h-4 stroke-[3]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                        </svg>
                      </span>
                      <span class="leading-tight">
                        {{ obterTextoStatusAcaoSubtabela(row.classificacao_info) }}
                      </span>
                    </button>
                    <div v-if="row.classificacao_info.acao_realizada && row.classificacao_info.data_acao" class="text-[9.5px] opacity-85 mt-1 leading-tight">
                      {{ obterPrefixoDataAcaoSubtabela(row.classificacao_info) }} em {{ formatarDataHora(row.classificacao_info.data_acao) }} ({{ row.classificacao_info.usuario_acao }})
                    </div>
                  </div>

                  <div class="text-[9.5px] opacity-75 pt-1 border-t border-black/10 leading-tight">
                    Classificado em {{ formatarDataHora(row.classificacao_info.data_classificacao) }} ({{ row.classificacao_info.usuario_classificacao }})
                  </div>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Paginação -->
      <div v-if="linhasFiltradas.length > 0" class="mt-3 border border-gray-100 rounded-lg overflow-hidden">
        <Pagination
          :total-items="linhasFiltradas.length"
          v-model:current-page="paginaAtual"
          v-model:items-per-page="itensPorPagina"
          item-name="pacientes neste estágio"
        />
      </div>
    </Card>

    <!-- Modal de Configuração de Grades de Consultas e Exames do Circuito Cirúrgico (Busca no AGHU) -->
    <div v-if="modalConfigAberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-4xl w-full p-6 space-y-4 border border-gray-200 max-h-[90vh] flex flex-col">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <div>
            <h3 class="text-lg font-bold text-gray-900">
              ⚙️ Consultas e Exames monitorados
            </h3>
            <p class="text-xs text-gray-500 mt-0.5">
              Visualize e edite as siglas de especialidades de consultas e os exames consultados no AGHU para cada etapa da jornada pré-operatória. As alterações refletem automaticamente nos painéis e nos filtros.
            </p>
          </div>
          <button
            type="button"
            @click="modalConfigAberto = false"
            class="text-gray-400 hover:text-gray-600 text-lg font-bold p-1 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <!-- Abas internas do Modal de Configuração em 2 Fileiras de Retângulos (Sem Barra de Rolagem) -->
        <div class="bg-slate-50 p-2 rounded-xl border border-slate-200 shrink-0">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <button
              v-for="tab in abasModalConfig"
              :key="tab.id"
              type="button"
              @click="abaModalConfig = tab.id"
              class="p-2.5 rounded-lg border text-left transition cursor-pointer flex flex-col justify-between"
              :class="[
                abaModalConfig === tab.id
                  ? 'bg-indigo-600 border-indigo-600 text-white shadow-xs'
                  : 'bg-white border-gray-200 hover:bg-indigo-50/50 text-gray-800'
              ]"
            >
              <div class="text-xs font-bold leading-snug">{{ tab.titulo }}</div>
              <div class="text-[10px] mt-0.5" :class="abaModalConfig === tab.id ? 'text-indigo-100' : 'text-gray-500'">
                {{ tab.subtitulo }}
              </div>
            </button>
          </div>
        </div>

        <!-- Corpo Scrollável do Modal -->
        <div class="overflow-y-auto flex-1 space-y-4 pr-1 text-xs">
          <!-- ABA 1, 2 ou 3: Grades de Consultas (EPO, Pré-Op ou APA) -->
          <div v-if="abaModalConfig !== 'EXAMES'" class="space-y-4">
            <div class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
              <label class="font-bold text-slate-800 block">
                Pesquisar Especialidade no AGHU para adicionar:
              </label>
              <div class="flex space-x-2">
                <input
                  v-model="termoBuscaGradeAghu"
                  type="text"
                  placeholder="Digite a sigla (ex.: EPO, RIS, ANE, TAN) ou nome da especialidade no AGHU..."
                  class="form-control text-xs"
                  @keydown.enter.prevent="pesquisarGradesNoAghu"
                />
                <Button type="button" @click="pesquisarGradesNoAghu" :disabled="buscandoGradesAghu" variant="info">
                  {{ buscandoGradesAghu ? 'Buscando...' : 'Buscar no AGHU' }}
                </Button>
              </div>

              <!-- Resultados da busca no AGHU -->
              <div v-if="resultadosGradesAghu.length > 0" class="mt-2 max-h-44 overflow-y-auto border border-gray-200 rounded-lg bg-white divide-y divide-gray-100">
                <div
                  v-for="g in resultadosGradesAghu"
                  :key="g.sigla"
                  class="px-3 py-2 flex items-center justify-between hover:bg-indigo-50/50"
                >
                  <div>
                    <span class="font-mono font-bold text-indigo-900">{{ g.sigla }}</span>
                    <span class="text-gray-700 font-medium ml-2">{{ g.nome }}</span>
                    <span class="text-[10px] text-gray-400 ml-2">({{ g.grades_ativas }} grade(s) ativa(s) no AGHU)</span>
                  </div>
                  <button
                    type="button"
                    @click="adicionarGradeNaCategoriaAtual(g)"
                    class="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded text-[11px] cursor-pointer"
                  >
                    + Adicionar
                  </button>
                </div>
              </div>
            </div>

            <!-- Lista de Grades Configuradas na Categoria Selecionada -->
            <div class="space-y-2">
              <h4 class="font-bold text-gray-800">
                Especialidades atualmente monitoradas nesta etapa ({{ listaGradesCategoriaModal.length }}):
              </h4>
              <div class="divide-y divide-gray-200 border border-gray-200 rounded-xl overflow-hidden bg-white">
                <div
                  v-for="(item, idx) in listaGradesCategoriaModal"
                  :key="item.sigla"
                  class="px-4 py-2.5 flex items-center justify-between"
                >
                  <label class="flex items-center space-x-3 cursor-pointer">
                    <input type="checkbox" v-model="item.ativo" class="h-4 w-4 text-indigo-600 rounded" />
                    <div>
                      <span class="font-mono font-bold text-gray-900 text-sm">{{ item.sigla }}</span>
                      <span class="text-gray-600 ml-2">{{ item.nome }}</span>
                    </div>
                  </label>
                  <button
                    type="button"
                    @click="removerGradeDaCategoriaAtual(idx)"
                    class="text-red-600 hover:text-red-800 font-semibold text-xs cursor-pointer"
                  >
                    Remover
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- ABA 4: Grupos e Exames Pré-Operatórios -->
          <div v-else class="space-y-4">
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
              <!-- Coluna Esquerda: Lista dos 8 Grupos -->
              <div class="space-y-2 border-r border-gray-200 pr-3">
                <div class="font-bold text-gray-800">Grupos de Exames Pré-Op:</div>
                <div
                  v-for="(grp, gIdx) in configEdicao.grupos_exames"
                  :key="grp.id"
                  @click="grupoExameSelecionadoIdx = gIdx"
                  class="p-2.5 rounded-lg border cursor-pointer transition flex items-center justify-between"
                  :class="grupoExameSelecionadoIdx === gIdx ? 'bg-indigo-50 border-indigo-400 text-indigo-950 font-bold' : 'bg-white border-gray-200 hover:bg-gray-50'"
                >
                  <div class="flex items-center space-x-2">
                    <input type="checkbox" v-model="grp.ativo" @click.stop class="h-4 w-4 text-indigo-600 rounded" />
                    <span>{{ grp.nome }}</span>
                  </div>
                  <span class="text-[10px] font-mono bg-gray-100 px-1.5 py-0.5 rounded border border-gray-200">
                    {{ grp.incluir_padrao_texto ? `Auto (${grp.incluir_padrao_texto})` : `${(grp.exames || []).length} siglas` }}
                  </span>
                </div>
              </div>

              <!-- Coluna Direita: Exames do Grupo Selecionado e Busca no AGHU -->
              <div v-if="grupoExameAtualModal" class="md:col-span-2 space-y-3">
                <div class="flex items-center justify-between border-b border-gray-100 pb-2">
                  <div>
                    <h4 class="font-bold text-gray-900 text-sm">{{ grupoExameAtualModal.nome }}</h4>
                    <p v-if="grupoExameAtualModal.incluir_padrao_texto" class="text-[11px] text-emerald-700 font-semibold">
                      ✓ Inclui automaticamente todos os exames ativos do AGHU que contenham "{{ grupoExameAtualModal.incluir_padrao_texto }}" (ex.: todas as 205 Ressonâncias Magnéticas), além das siglas extras abaixo.
                    </p>
                  </div>
                </div>

                <!-- Busca de Exame no AGHU -->
                <div class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
                  <label class="font-bold text-slate-800 block">
                    Pesquisar Exame no Catálogo do AGHU (`agh.ael_exames`) para adicionar a "{{ grupoExameAtualModal.nome }}":
                  </label>
                  <div class="flex space-x-2">
                    <input
                      v-model="termoBuscaExameAghu"
                      type="text"
                      placeholder="Digite a sigla (ex.: HOLT, ERGO, ETT, RXPAP) ou nome do exame..."
                      class="form-control text-xs"
                      @keydown.enter.prevent="pesquisarExamesNoAghu"
                    />
                    <Button type="button" @click="pesquisarExamesNoAghu" :disabled="buscandoExamesAghu" variant="info">
                      {{ buscandoExamesAghu ? 'Buscando...' : 'Buscar Exame' }}
                    </Button>
                  </div>

                  <div v-if="resultadosExamesAghu.length > 0" class="mt-2 max-h-40 overflow-y-auto border border-gray-200 rounded-lg bg-white divide-y divide-gray-100">
                    <div
                      v-for="ex in resultadosExamesAghu"
                      :key="ex.sigla"
                      class="px-3 py-1.5 flex items-center justify-between hover:bg-indigo-50/50"
                    >
                      <div>
                        <span class="font-mono font-bold text-indigo-900">{{ ex.sigla }}</span>
                        <span class="text-gray-700 ml-2">{{ ex.descricao }}</span>
                      </div>
                      <button
                        type="button"
                        @click="adicionarExameNoGrupoAtual(ex)"
                        class="px-2 py-0.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold rounded text-[11px] cursor-pointer shrink-0"
                      >
                        + Incluir
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Siglas cadastradas no grupo -->
                <div class="space-y-1.5">
                  <div class="font-bold text-gray-700">
                    Siglas vinculadas ao grupo "{{ grupoExameAtualModal.nome }}" ({{ (grupoExameAtualModal.exames || []).length }}):
                  </div>
                  <div v-if="(!grupoExameAtualModal.exames || grupoExameAtualModal.exames.length === 0)" class="text-gray-400 italic">
                    {{ grupoExameAtualModal.incluir_padrao_texto ? `Monitorando automaticamente todas as siglas do AGHU com "${grupoExameAtualModal.incluir_padrao_texto}".` : 'Nenhuma sigla vinculada.' }}
                  </div>
                  <div v-else class="flex flex-wrap gap-1.5 max-h-48 overflow-y-auto p-2 bg-gray-50 rounded-lg border border-gray-200">
                    <div
                      v-for="(exItem, eIdx) in grupoExameAtualModal.exames"
                      :key="exItem.sigla"
                      class="inline-flex items-center space-x-1.5 px-2.5 py-1 bg-white rounded-md border border-gray-300 text-xs shadow-2xs"
                    >
                      <span class="font-mono font-bold text-indigo-900">{{ exItem.sigla }}</span>
                      <span class="text-gray-600 text-[11px]">{{ exItem.descricao }}</span>
                      <button
                        type="button"
                        @click="grupoExameAtualModal.exames.splice(eIdx, 1)"
                        class="text-red-500 hover:text-red-700 font-bold ml-1 cursor-pointer"
                        title="Remover sigla deste grupo"
                      >
                        ✕
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Rodapé do Modal -->
        <div class="flex items-center justify-between pt-3 border-t border-gray-150 shrink-0">
          <span class="text-[11px] text-gray-500">
            As alterações ficam salvas no Comunicação Cirúrgica e atualizam imediatamente a leitura do AGHU.
          </span>
          <div class="flex space-x-2">
            <Button type="button" @click="modalConfigAberto = false" variant="secondary">
              Cancelar
            </Button>
            <Button type="button" @click="salvarConfiguracao" :disabled="salvandoConfig" variant="primary">
              {{ salvandoConfig ? 'Salvando...' : 'Salvar Configuração e Atualizar Painéis' }}
            </Button>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal de Confirmação para Executar, Ticar ou Desfazer Classificação -->
    <div v-if="modalConfirmacao.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4 border border-gray-200 max-h-[92vh] overflow-y-auto">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <div>
            <span
              class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider"
              :class="modalConfirmacao.badgeClass"
            >
              {{ modalConfirmacao.tipoLabel }}
            </span>
            <h3 class="text-base font-bold text-gray-900 mt-1">
              {{ modalConfirmacao.titulo }}
            </h3>
          </div>
          <button
            type="button"
            @click="fecharModalConfirmacao"
            class="text-gray-400 hover:text-gray-600 text-lg font-bold p-1 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <div class="space-y-3 text-xs text-gray-700">
          <!-- Resumo do Paciente e Consulta -->
          <div v-if="modalConfirmacao.row" class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
            <div class="flex items-center space-x-1.5 flex-wrap">
              <span class="font-mono font-bold text-indigo-900 bg-indigo-100 px-1.5 py-0.5 rounded">
                #{{ modalConfirmacao.row.prontuario }}
              </span>
              <span class="font-bold text-gray-900">{{ modalConfirmacao.row.nome_paciente }}</span>
            </div>
            <div class="text-[11px] text-gray-600">
              Especialidade <strong>{{ modalConfirmacao.row.grade_sigla }}</strong> ({{ modalConfirmacao.row.grade_nome }}) ·
              Consulta em <strong>{{ formatarDataHora(modalConfirmacao.row.data_consulta) }}</strong>
            </div>
          </div>

          <p class="leading-relaxed text-gray-700 font-medium">
            {{ modalConfirmacao.mensagem }}
          </p>

          <!-- Indicação opcional de especialidade cirúrgica (ex.: Agendar consulta APA) -->
          <div
            v-if="modalConfirmacao.permitirEspecialidadeIndicada"
            class="form-group bg-amber-50/70 p-3 rounded-xl border border-amber-200 space-y-1.5"
          >
            <label class="block text-[11px] font-bold text-amber-950">
              Indicar especialidade cirúrgica (opcional — auxilia na escolha da grade):
            </label>
            <select
              v-model="modalConfirmacao.especialidadeIndicada"
              class="form-control text-xs bg-white"
            >
              <option value="">Não indicar especialidade</option>
              <option v-for="esp in especialidadesCirurgicasUsuarios" :key="esp" :value="esp">
                {{ esp }}
              </option>
            </select>
          </div>

          <!-- Check obrigatório de confirmação (ex.: Paciente "liberado para cirurgia" no Sistema LEC) -->
          <label
            v-if="modalConfirmacao.requerConfirmacaoCheck"
            class="flex items-start space-x-2.5 p-3 rounded-xl border-2 cursor-pointer transition"
            :class="modalConfirmacao.confirmacaoCheckMarcada
              ? 'bg-emerald-50 border-emerald-400 text-emerald-950'
              : 'bg-amber-50/70 border-amber-300 text-amber-950 hover:bg-amber-50'"
          >
            <input
              type="checkbox"
              v-model="modalConfirmacao.confirmacaoCheckMarcada"
              class="mt-0.5 h-4 w-4 text-emerald-600 rounded border-gray-300 cursor-pointer shrink-0"
            />
            <span class="text-xs font-bold leading-snug">
              {{ modalConfirmacao.textoConfirmacaoCheck }}
            </span>
          </label>

          <!-- Decisão explícita sobre Observação Vigente (quando permanece na mesma tabela) -->
          <div
            v-if="modalConfirmacao.row?.observacao_vigente && !modalConfirmacao.mudaDeTabela"
            class="p-3 rounded-xl bg-amber-50 border-2 border-amber-300 space-y-2.5"
          >
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <span class="text-[11px] font-extrabold text-amber-950 uppercase tracking-wide flex items-center gap-1">
                <span>📝</span>
                <span>Observação vigente do paciente</span>
              </span>
              <span
                v-if="!modalConfirmacao.decisaoObservacaoVigente"
                class="px-1.5 py-0.5 rounded text-[9.5px] font-bold bg-amber-200 text-amber-950"
              >
                Escolha obrigatória
              </span>
            </div>
            <p class="text-[11px] text-amber-950 bg-white/85 border border-amber-200 rounded-lg px-2.5 py-1.5 whitespace-pre-wrap break-words leading-snug max-h-24 overflow-y-auto">
              {{ modalConfirmacao.row.observacao_vigente.texto }}
            </p>
            <div class="text-[11px] font-bold text-amber-950">
              O que deseja fazer com esta observação vigente?
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button
                type="button"
                @click="modalConfirmacao.decisaoObservacaoVigente = 'MANTER'"
                class="px-2.5 py-2 rounded-lg border-2 text-left text-[11px] font-bold transition cursor-pointer flex items-center gap-1.5"
                :class="modalConfirmacao.decisaoObservacaoVigente === 'MANTER'
                  ? 'bg-amber-200/90 border-amber-600 text-amber-950 shadow-2xs ring-1 ring-amber-500'
                  : 'bg-white border-amber-200 text-gray-700 hover:border-amber-400 hover:bg-amber-50'"
              >
                <span>⭐</span>
                <span>Manter observação vigente</span>
              </button>
              <button
                type="button"
                @click="modalConfirmacao.decisaoObservacaoVigente = 'ENCERRAR'"
                class="px-2.5 py-2 rounded-lg border-2 text-left text-[11px] font-bold transition cursor-pointer flex items-center gap-1.5"
                :class="modalConfirmacao.decisaoObservacaoVigente === 'ENCERRAR'
                  ? 'bg-slate-800 border-slate-900 text-white shadow-2xs ring-1 ring-slate-700'
                  : 'bg-white border-slate-300 text-gray-700 hover:border-slate-500 hover:bg-slate-50'"
              >
                <span>🗂️</span>
                <span>Encerrar observação vigente</span>
              </button>
            </div>
          </div>

          <!-- Aviso informativo de encerramento automático em mudança de tabela -->
          <div
            v-else-if="modalConfirmacao.row?.observacao_vigente && modalConfirmacao.mudaDeTabela"
            class="p-3 rounded-xl bg-amber-50/80 border border-amber-300 space-y-1"
          >
            <div class="text-[11px] font-extrabold text-amber-950 flex items-center gap-1">
              <span>ℹ️</span>
              <span>Observação vigente será encerrada automaticamente</span>
            </div>
            <p class="text-[11px] text-amber-900 leading-snug">
              Este paciente possui uma observação vigente na tabela atual, que será encerrada automaticamente porque esta ação realoca o paciente para outra tabela.
            </p>
          </div>
        </div>

        <div class="flex justify-end space-x-2 pt-3 border-t border-gray-150">
          <Button type="button" @click="fecharModalConfirmacao" :disabled="processandoClassificacao" variant="secondary">
            Cancelar
          </Button>
          <Button
            type="button"
            @click="confirmarAcaoModal"
            :disabled="processandoClassificacao || (modalConfirmacao.requerConfirmacaoCheck && !modalConfirmacao.confirmacaoCheckMarcada) || (Boolean(modalConfirmacao.row?.observacao_vigente && !modalConfirmacao.mudaDeTabela) && !modalConfirmacao.decisaoObservacaoVigente)"
            :variant="modalConfirmacao.variantBtn"
          >
            {{ processandoClassificacao ? 'Processando...' : modalConfirmacao.textoBotaoConfirmar }}
          </Button>
        </div>
      </div>
    </div>

    <!-- Modal de Escolha: 1. Reagendamento futuro vs 2. Reagendamento imediato (com dropdown opcional de especialidade cirúrgica) -->
    <div v-if="modalReagendamento.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-lg w-full p-6 space-y-4 border border-gray-200 max-h-[92vh] overflow-y-auto">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <div>
            <span class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider bg-amber-100 text-amber-900 border border-amber-300">
              {{ modalReagendamento.modo === 'LISTA_PRINCIPAL' ? 'Reagendamento EPO / APA' : 'Solicitar Reagendamento Imediato' }}
            </span>
            <h3 class="text-base font-bold text-gray-900 mt-1">
              {{ modalReagendamento.modo === 'LISTA_PRINCIPAL'
                ? `Como deseja encaminhar "${modalReagendamento.label}"?`
                : `Enviar para 2. Reagendamento imediato (${modalReagendamento.label})` }}
            </h3>
          </div>
          <button
            type="button"
            @click="fecharModalReagendamento"
            class="text-gray-400 hover:text-gray-600 text-lg font-bold p-1 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <div class="space-y-3 text-xs text-gray-700">
          <!-- Resumo do Paciente e Consulta -->
          <div v-if="modalReagendamento.row" class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
            <div class="flex items-center space-x-1.5 flex-wrap">
              <span class="font-mono font-bold text-indigo-900 bg-indigo-100 px-1.5 py-0.5 rounded">
                #{{ modalReagendamento.row.prontuario }}
              </span>
              <span class="font-bold text-gray-900">{{ modalReagendamento.row.nome_paciente }}</span>
            </div>
            <div class="text-[11px] text-gray-600">
              Especialidade <strong>{{ modalReagendamento.row.grade_sigla }}</strong> ({{ modalReagendamento.row.grade_nome }}) ·
              Consulta em <strong>{{ formatarDataHora(modalReagendamento.row.data_consulta) }}</strong>
            </div>
          </div>

          <!-- Decisão explícita sobre Observação Vigente -->
          <div
            v-if="modalReagendamento.row?.observacao_vigente"
            class="p-3 rounded-xl bg-amber-50 border-2 border-amber-300 space-y-2.5"
          >
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <span class="text-[11px] font-extrabold text-amber-950 uppercase tracking-wide flex items-center gap-1">
                <span>📝</span>
                <span>Observação vigente do paciente</span>
              </span>
              <span
                v-if="!modalReagendamento.decisaoObservacaoVigente"
                class="px-1.5 py-0.5 rounded text-[9.5px] font-bold bg-amber-200 text-amber-950"
              >
                Escolha obrigatória
              </span>
            </div>
            <p class="text-[11px] text-amber-950 bg-white/85 border border-amber-200 rounded-lg px-2.5 py-1.5 whitespace-pre-wrap break-words leading-snug max-h-24 overflow-y-auto">
              {{ modalReagendamento.row.observacao_vigente.texto }}
            </p>
            <div class="text-[11px] font-bold text-amber-950">
              O que deseja fazer com esta observação vigente?
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button
                type="button"
                @click="modalReagendamento.decisaoObservacaoVigente = 'MANTER'"
                class="px-2.5 py-2 rounded-lg border-2 text-left text-[11px] font-bold transition cursor-pointer flex items-center gap-1.5"
                :class="modalReagendamento.decisaoObservacaoVigente === 'MANTER'
                  ? 'bg-amber-200/90 border-amber-600 text-amber-950 shadow-2xs ring-1 ring-amber-500'
                  : 'bg-white border-amber-200 text-gray-700 hover:border-amber-400 hover:bg-amber-50'"
              >
                <span>⭐</span>
                <span>Manter observação vigente</span>
              </button>
              <button
                type="button"
                @click="modalReagendamento.decisaoObservacaoVigente = 'ENCERRAR'"
                class="px-2.5 py-2 rounded-lg border-2 text-left text-[11px] font-bold transition cursor-pointer flex items-center gap-1.5"
                :class="modalReagendamento.decisaoObservacaoVigente === 'ENCERRAR'
                  ? 'bg-slate-800 border-slate-900 text-white shadow-2xs ring-1 ring-slate-700'
                  : 'bg-white border-slate-300 text-gray-700 hover:border-slate-500 hover:bg-slate-50'"
              >
                <span>🗂️</span>
                <span>Encerrar observação vigente</span>
              </button>
            </div>
          </div>

          <!-- Fluxo a partir da Lista Principal: dropdown opcional de especialidade cirúrgica (aplica-se a Futuro ou Imediato) + 2 opções -->
          <template v-if="modalReagendamento.modo === 'LISTA_PRINCIPAL'">
            <div class="form-group bg-amber-50/70 p-3 rounded-xl border border-amber-200 space-y-1.5">
              <label class="block text-[11px] font-bold text-amber-950">
                Indicar especialidade cirúrgica (opcional — auxilia na escolha da grade):
              </label>
              <select
                v-model="modalReagendamento.especialidadeIndicada"
                class="form-control text-xs bg-white"
              >
                <option value="">Não indicar especialidade</option>
                <option v-for="esp in especialidadesCirurgicasUsuarios" :key="esp" :value="esp">
                  {{ esp }}
                </option>
              </select>
            </div>

            <!-- Opção 1 (em cima): 1. Reagendamento futuro -->
            <div class="p-3.5 rounded-xl bg-indigo-50/70 border-2 border-indigo-200 space-y-2.5">
              <div class="space-y-0.5">
                <div class="text-xs font-extrabold text-indigo-950 flex items-center gap-1.5">
                  <span>🕒</span>
                  <span>1. Reagendamento futuro</span>
                  <span class="px-1.5 py-0.5 rounded-full text-[9.5px] font-bold bg-white text-indigo-800 border border-indigo-200">Sem alerta</span>
                </div>
                <p class="text-[11px] text-indigo-900 leading-snug">
                  O paciente precisará aguardar sua vez conforme a LEC antes do reagendamento. Ordenado pela data da consulta (mais antiga → mais recente). A especialidade indicada acima fica salva e poderá ser ajustada ao promover para imediato.
                </p>
              </div>
              <div class="flex justify-end">
                <button
                  type="button"
                  @click="confirmarReagendamentoFuturo"
                  :disabled="processandoClassificacao || (Boolean(modalReagendamento.row?.observacao_vigente) && !modalReagendamento.decisaoObservacaoVigente)"
                  class="px-3.5 py-2 rounded-lg bg-indigo-700 hover:bg-indigo-800 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-bold cursor-pointer transition shadow-2xs"
                >
                  {{ processandoClassificacao ? 'Processando...' : '🕒 Enviar para 1. Reagendamento futuro' }}
                </button>
              </div>
            </div>

            <!-- Opção 2 (abaixo): 2. Reagendamento imediato -->
            <div class="p-3.5 rounded-xl bg-red-50/70 border-2 border-red-200 space-y-2.5">
              <div class="space-y-0.5">
                <div class="text-xs font-extrabold text-red-950 flex items-center gap-1.5">
                  <span>🔴</span>
                  <span>2. Reagendamento imediato</span>
                  <span class="px-1.5 py-0.5 rounded-full text-[9.5px] font-bold bg-red-600 text-white">Gera alerta</span>
                </div>
                <p class="text-[11px] text-red-900 leading-snug">
                  O reagendamento deve ser feito no momento atual. Gera alerta vermelho até receber o check de ação solicitada ou até a consulta ser efetivamente agendada no AGHU (novo evento).
                </p>
              </div>

              <div class="flex justify-end">
                <button
                  type="button"
                  @click="confirmarReagendamentoImediato"
                  :disabled="processandoClassificacao || (Boolean(modalReagendamento.row?.observacao_vigente) && !modalReagendamento.decisaoObservacaoVigente)"
                  class="px-3.5 py-2 rounded-lg bg-red-700 hover:bg-red-800 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-bold cursor-pointer transition shadow-2xs"
                >
                  {{ processandoClassificacao ? 'Processando...' : '🔴 Enviar para 2. Reagendamento imediato' }}
                </button>
              </div>
            </div>
          </template>

          <!-- Fluxo a partir de 1. Reagendamento futuro -> 2. Reagendamento imediato -->
          <template v-else>
            <p class="leading-relaxed text-gray-700 font-medium">
              O paciente sairá de <strong>1. Reagendamento futuro</strong> e irá para <strong>2. Reagendamento imediato</strong>, passando a gerar alerta vermelho até ser marcado como solicitado ou até a consulta ser efetivamente agendada no AGHU (novo evento).
            </p>
            <div class="form-group bg-red-50/60 p-3 rounded-xl border border-red-200 space-y-1.5">
              <label class="block text-[11px] font-bold text-red-950">
                Indicar especialidade cirúrgica (opcional — auxilia na escolha da grade):
              </label>
              <select
                v-model="modalReagendamento.especialidadeIndicada"
                class="form-control text-xs bg-white"
              >
                <option value="">Não indicar especialidade</option>
                <option v-for="esp in especialidadesCirurgicasUsuarios" :key="esp" :value="esp">
                  {{ esp }}
                </option>
              </select>
            </div>
          </template>
        </div>

        <div class="flex justify-end space-x-2 pt-3 border-t border-gray-150">
          <Button type="button" @click="fecharModalReagendamento" :disabled="processandoClassificacao" variant="secondary">
            Fechar
          </Button>
          <Button
            v-if="modalReagendamento.modo === 'PROMOVER_FUTURO'"
            type="button"
            @click="confirmarReagendamentoImediato"
            :disabled="processandoClassificacao || (Boolean(modalReagendamento.row?.observacao_vigente) && !modalReagendamento.decisaoObservacaoVigente)"
            variant="danger"
          >
            {{ processandoClassificacao ? 'Processando...' : 'Confirmar 2. Reagendamento imediato' }}
          </Button>
        </div>
      </div>
    </div>

    <!-- Modal de Escolha de Destino ao Cancelar (Futuro: 2 opções | Imediato: 3 opções) ou Desfazer (Solicitado: 4 opções) -->
    <div v-if="modalTransicaoDestino.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4 border border-gray-200 max-h-[92vh] overflow-y-auto">
        <div class="flex items-start justify-between border-b border-gray-150 pb-3">
          <div>
            <span class="px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider bg-rose-100 text-rose-800 border border-rose-200">
              {{ modalTransicaoDestino.tipoAcao === 'CANCELAR' ? 'Cancelar Reagendamento' : 'Desfazer Reagendamento Solicitado' }}
            </span>
            <h3 class="text-base font-bold text-gray-900 mt-1">
              Para onde deseja enviar este paciente?
            </h3>
          </div>
          <button
            type="button"
            @click="fecharModalTransicaoDestino"
            class="text-gray-400 hover:text-gray-600 text-lg font-bold p-1 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <div class="space-y-3 text-xs text-gray-700">
          <div v-if="modalTransicaoDestino.row" class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
            <div class="flex items-center space-x-1.5 flex-wrap">
              <span class="font-mono font-bold text-indigo-900 bg-indigo-100 px-1.5 py-0.5 rounded">
                #{{ modalTransicaoDestino.row.prontuario }}
              </span>
              <span class="font-bold text-gray-900">{{ modalTransicaoDestino.row.nome_paciente }}</span>
            </div>
            <div class="text-[11px] text-gray-600">
              Local atual: <strong>{{ modalTransicaoDestino.origemLabel }}</strong>
            </div>
          </div>

          <div class="space-y-2">
            <label
              v-for="op in modalTransicaoDestino.opcoes"
              :key="op.destino"
              class="p-3 rounded-xl border-2 cursor-pointer transition flex items-start space-x-2.5 bg-white"
              :class="modalTransicaoDestino.destinoSelecionado === op.destino
                ? 'border-indigo-600 bg-indigo-50/50 shadow-2xs'
                : 'border-slate-200 hover:border-indigo-300'"
            >
              <input
                type="radio"
                name="destinoTransicaoReag"
                :value="op.destino"
                v-model="modalTransicaoDestino.destinoSelecionado"
                class="mt-0.5 h-4 w-4 text-indigo-600"
              />
              <div class="leading-snug">
                <div class="font-extrabold text-gray-900">{{ op.titulo }}</div>
                <div class="text-[10.5px] text-gray-600 mt-0.5">{{ op.descricao }}</div>
              </div>
            </label>
          </div>

          <!-- Decisão explícita sobre Observação Vigente -->
          <div
            v-if="modalTransicaoDestino.row?.observacao_vigente"
            class="p-3 rounded-xl bg-amber-50 border-2 border-amber-300 space-y-2.5"
          >
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <span class="text-[11px] font-extrabold text-amber-950 uppercase tracking-wide flex items-center gap-1">
                <span>📝</span>
                <span>Observação vigente do paciente</span>
              </span>
              <span
                v-if="!modalTransicaoDestino.decisaoObservacaoVigente"
                class="px-1.5 py-0.5 rounded text-[9.5px] font-bold bg-amber-200 text-amber-950"
              >
                Escolha obrigatória
              </span>
            </div>
            <p class="text-[11px] text-amber-950 bg-white/85 border border-amber-200 rounded-lg px-2.5 py-1.5 whitespace-pre-wrap break-words leading-snug max-h-24 overflow-y-auto">
              {{ modalTransicaoDestino.row.observacao_vigente.texto }}
            </p>
            <div class="text-[11px] font-bold text-amber-950">
              O que deseja fazer com esta observação vigente?
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button
                type="button"
                @click="modalTransicaoDestino.decisaoObservacaoVigente = 'MANTER'"
                class="px-2.5 py-2 rounded-lg border-2 text-left text-[11px] font-bold transition cursor-pointer flex items-center gap-1.5"
                :class="modalTransicaoDestino.decisaoObservacaoVigente === 'MANTER'
                  ? 'bg-amber-200/90 border-amber-600 text-amber-950 shadow-2xs ring-1 ring-amber-500'
                  : 'bg-white border-amber-200 text-gray-700 hover:border-amber-400 hover:bg-amber-50'"
              >
                <span>⭐</span>
                <span>Manter observação vigente</span>
              </button>
              <button
                type="button"
                @click="modalTransicaoDestino.decisaoObservacaoVigente = 'ENCERRAR'"
                class="px-2.5 py-2 rounded-lg border-2 text-left text-[11px] font-bold transition cursor-pointer flex items-center gap-1.5"
                :class="modalTransicaoDestino.decisaoObservacaoVigente === 'ENCERRAR'
                  ? 'bg-slate-800 border-slate-900 text-white shadow-2xs ring-1 ring-slate-700'
                  : 'bg-white border-slate-300 text-gray-700 hover:border-slate-500 hover:bg-slate-50'"
              >
                <span>🗂️</span>
                <span>Encerrar observação vigente</span>
              </button>
            </div>
          </div>
        </div>

        <div class="flex justify-end space-x-2 pt-3 border-t border-gray-150">
          <Button type="button" @click="fecharModalTransicaoDestino" :disabled="processandoClassificacao" variant="secondary">
            Voltar
          </Button>
          <Button
            type="button"
            @click="confirmarTransicaoDestino"
            :disabled="processandoClassificacao || !modalTransicaoDestino.destinoSelecionado || (Boolean(modalTransicaoDestino.row?.observacao_vigente) && !modalTransicaoDestino.decisaoObservacaoVigente)"
            variant="danger"
          >
            {{ processandoClassificacao ? 'Processando...' : 'Confirmar Transição' }}
          </Button>
        </div>
      </div>
    </div>

    <!-- Card Modal do Paciente: Observação Vigente + Nova Observação + Linha do Tempo Única -->
    <div v-if="modalPaciente.aberto" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div class="bg-white rounded-2xl shadow-2xl max-w-3xl w-full p-5 sm:p-6 space-y-4 border border-gray-200 max-h-[92vh] flex flex-col">
        <!-- Cabeçalho do Paciente -->
        <div class="flex items-start justify-between gap-3 border-b border-gray-200 pb-3 shrink-0">
          <div class="space-y-1 min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-mono font-extrabold text-xs px-2 py-0.5 rounded bg-indigo-100 text-indigo-900 border border-indigo-200">
                #{{ modalPaciente.row?.prontuario }}
              </span>
              <h3 class="text-base font-extrabold text-gray-900 leading-snug break-words">
                {{ modalPaciente.row?.nome_paciente }}
              </h3>
              <span
                v-if="modalPaciente.row?.possui_nome_social"
                class="px-1.5 py-0.5 rounded text-[9.5px] font-bold bg-purple-100 text-purple-800 border border-purple-200 uppercase"
              >
                Nome Social
              </span>
              <span
                v-if="modalPaciente.observacaoVigente"
                class="px-2 py-0.5 rounded-full text-[10px] font-extrabold uppercase bg-amber-300 text-amber-950 border border-amber-400"
              >
                Observação Vigente
              </span>
            </div>
            <div class="text-[11px] text-gray-600 flex items-center flex-wrap gap-x-2 gap-y-0.5">
              <span v-if="modalPaciente.row?.dt_nascimento">Nasc.: <strong>{{ formatarData(modalPaciente.row.dt_nascimento) }}</strong></span>
              <span>· Local atual: <strong>{{ modalPaciente.localAtualTexto }}</strong></span>
              <span v-if="modalPaciente.row?.grade_sigla">
                · AGHU: <strong>{{ modalPaciente.row.grade_sigla }}</strong> ({{ formatarDataHora(modalPaciente.row.data_consulta) }} · {{ modalPaciente.row.status_detalhe || modalPaciente.row.status }})
              </span>
            </div>
          </div>
          <button
            type="button"
            @click="fecharCardPaciente"
            class="text-gray-400 hover:text-gray-700 text-lg font-bold p-1 cursor-pointer shrink-0"
          >
            ✕
          </button>
        </div>

        <!-- Corpo Scrollável -->
        <div class="overflow-y-auto flex-1 space-y-4 pr-1 text-xs">
          <!-- Destaque Amarelo da Observação Vigente (se existir) -->
          <div
            v-if="modalPaciente.observacaoVigente"
            class="p-4 rounded-xl bg-amber-50 border-2 border-amber-300 shadow-2xs space-y-2"
          >
            <div class="flex items-start justify-between gap-2 flex-wrap">
              <div class="flex items-center gap-1.5 flex-wrap">
                <span class="px-2 py-0.5 rounded-md text-[10px] font-extrabold uppercase tracking-wider bg-amber-400 text-amber-950">
                  ⭐ Observação Vigente
                </span>
                <span class="text-[11px] font-semibold text-amber-900">
                  em {{ modalPaciente.observacaoVigente.tabela_nome }}
                </span>
              </div>
              <button
                type="button"
                @click="encerrarObservacaoVigenteModal(modalPaciente.observacaoVigente.id)"
                :disabled="modalPaciente.encerrandoObs"
                class="px-2 py-0.5 rounded bg-white hover:bg-rose-50 text-rose-700 border border-rose-200 text-[10px] font-bold cursor-pointer transition"
                title="Encerrar a vigência desta observação mantendo-a no histórico abaixo"
              >
                {{ modalPaciente.encerrandoObs ? 'Encerrando...' : 'Encerrar vigência' }}
              </button>
            </div>
            <p class="text-xs text-amber-950 font-medium whitespace-pre-wrap leading-relaxed">
              {{ modalPaciente.observacaoVigente.texto }}
            </p>
            <div class="text-[10.5px] text-amber-900/80 flex items-center flex-wrap gap-x-2">
              <span>Registrada em <strong>{{ formatarDataHora(modalPaciente.observacaoVigente.data_criacao) }}</strong></span>
              <span>por <strong>{{ modalPaciente.observacaoVigente.usuario_criacao || '—' }}</strong></span>
              <span v-if="modalPaciente.observacaoVigente.perfil_criacao">({{ modalPaciente.observacaoVigente.perfil_criacao }})</span>
            </div>
          </div>

          <!-- Formulário para Adicionar Nova Observação -->
          <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
            <div class="flex items-center justify-between gap-2 flex-wrap">
              <label class="font-bold text-slate-800 text-xs">
                📝 {{ modalPaciente.observacaoVigente ? 'Adicionar nova observação vigente' : 'Adicionar observação vigente' }}
                <span class="font-normal text-slate-500">(vinculada a {{ modalPaciente.tabelaTitulo }})</span>
              </label>
              <span v-if="modalPaciente.observacaoVigente" class="text-[10px] text-amber-800 font-medium">
                A observação vigente atual passará para o histórico abaixo.
              </span>
            </div>
            <textarea
              v-model="modalPaciente.novaObservacaoTexto"
              rows="2"
              placeholder="Escreva a observação sobre este paciente (permanece vigente enquanto o paciente estiver neste painel)..."
              class="form-control text-xs resize-y"
            ></textarea>
            <div class="flex items-center justify-between gap-2">
              <span class="text-[10.5px] text-slate-500">
                A observação deixará de ser vigente automaticamente se o paciente for movimentado para outro painel.
              </span>
              <Button
                type="button"
                @click="salvarNovaObservacao"
                :disabled="modalPaciente.salvandoObs || !modalPaciente.novaObservacaoTexto.trim()"
                variant="primary"
              >
                {{ modalPaciente.salvandoObs ? 'Salvando...' : 'Salvar observação' }}
              </Button>
            </div>
          </div>

          <!-- Linha do Tempo Única (da mais recente para a mais antiga) -->
          <div class="space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2 border-b border-gray-150 pb-2">
              <div>
                <h4 class="text-xs font-extrabold text-gray-800 uppercase tracking-wider">
                  Linha do Tempo Única do Paciente
                </h4>
                <p class="text-[10.5px] text-gray-500">
                  Ordem cronológica da mais recente para a mais antiga (observações, classificações manuais e eventos/transições do AGHU).
                </p>
              </div>
              <div class="flex flex-wrap gap-1">
                <button
                  v-for="tabTl in [
                    { id: 'TODOS' as const, label: `Todos (${modalPaciente.timeline.length})` },
                    { id: 'OBSERVACAO' as const, label: `📝 Observações (${contagemTimelineModal.obs})` },
                    { id: 'CLASSIFICACAO_MANUAL' as const, label: `🧭 Classificações (${contagemTimelineModal.cls})` },
                    { id: 'EVENTO_AGHU' as const, label: `🏥 AGHU (${contagemTimelineModal.aghu})` },
                  ]"
                  :key="tabTl.id"
                  type="button"
                  @click="modalPaciente.filtroTipoTimeline = tabTl.id"
                  class="px-2 py-1 rounded-md text-[10.5px] font-bold border transition cursor-pointer"
                  :class="modalPaciente.filtroTipoTimeline === tabTl.id
                    ? 'bg-slate-900 text-white border-slate-900'
                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-100'"
                >
                  {{ tabTl.label }}
                </button>
              </div>
            </div>

            <div v-if="modalPaciente.carregando" class="flex justify-center items-center py-8">
              <LoadingIndicator />
            </div>
            <div v-else-if="timelineFiltradaModal.length === 0" class="text-center py-6 text-gray-400 italic">
              Nenhum registro encontrado para este filtro na linha do tempo.
            </div>
            <div v-else class="relative border-l-2 border-slate-200 ml-2.5 pl-4 space-y-3">
              <div
                v-for="ev in timelineFiltradaModal"
                :key="ev.id"
                class="relative"
              >
                <!-- Marcador lateral na linha do tempo -->
                <span
                  class="absolute -left-[23px] top-2.5 w-3 h-3 rounded-full border-2 border-white shadow-2xs"
                  :class="ev.tipo_evento === 'OBSERVACAO'
                    ? (ev.vigente ? 'bg-amber-500' : 'bg-amber-300')
                    : (ev.tipo_evento === 'CLASSIFICACAO_MANUAL' ? 'bg-indigo-600' : 'bg-teal-600')"
                ></span>

                <!-- Item 1: OBSERVAÇÃO -->
                <div
                  v-if="ev.tipo_evento === 'OBSERVACAO'"
                  class="p-3 rounded-xl border space-y-1.5"
                  :class="ev.vigente
                    ? 'bg-amber-50/90 border-amber-300 text-amber-950'
                    : 'bg-slate-50 border-slate-200 text-slate-800'"
                >
                  <div class="flex items-center justify-between gap-2 flex-wrap">
                    <div class="flex items-center gap-1.5 flex-wrap">
                      <span
                        class="px-1.5 py-0.5 rounded text-[9.5px] font-extrabold uppercase"
                        :class="ev.vigente ? 'bg-amber-400 text-amber-950' : 'bg-slate-200 text-slate-700'"
                      >
                        📝 {{ ev.vigente ? 'Observação Vigente' : 'Observação Anterior' }}
                      </span>
                      <span class="text-[10.5px] font-semibold opacity-85">{{ ev.tabela_nome }}</span>
                    </div>
                    <span class="font-mono text-[10.5px] font-semibold opacity-80">
                      {{ formatarDataHora(ev.data_evento) }}
                    </span>
                  </div>
                  <p class="text-xs whitespace-pre-wrap leading-relaxed font-medium">
                    {{ ev.texto }}
                  </p>
                  <div class="text-[10px] opacity-75 flex items-center flex-wrap gap-x-2">
                    <span>Por <strong>{{ ev.usuario }}</strong><template v-if="ev.perfil"> ({{ ev.perfil }})</template></span>
                    <span v-if="!ev.vigente && ev.motivo_encerramento">
                      · Encerrada<template v-if="ev.data_encerramento"> em {{ formatarDataHora(ev.data_encerramento) }}</template>: <em>{{ ev.motivo_encerramento }}</em>
                    </span>
                  </div>
                </div>

                <!-- Item 2: CLASSIFICAÇÃO / SUBCLASSIFICAÇÃO MANUAL -->
                <div
                  v-else-if="ev.tipo_evento === 'CLASSIFICACAO_MANUAL'"
                  class="p-3 rounded-xl border bg-indigo-50/40 border-indigo-200 text-slate-800 space-y-1.5"
                >
                  <div class="flex items-center justify-between gap-2 flex-wrap">
                    <span class="px-1.5 py-0.5 rounded text-[9.5px] font-extrabold uppercase bg-indigo-100 text-indigo-900 border border-indigo-200">
                      🧭 Classificação / Ação Manual
                    </span>
                    <span class="font-mono text-[10.5px] font-semibold text-slate-500">
                      {{ formatarDataHora(ev.data_evento) }}
                    </span>
                  </div>
                  <div v-if="ev.origem && ev.destino" class="flex items-center flex-wrap gap-1.5 text-[11px] leading-snug">
                    <span class="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 font-semibold">
                      {{ ev.origem }}
                    </span>
                    <span class="font-extrabold text-indigo-700">➔</span>
                    <span class="px-2 py-0.5 rounded bg-indigo-100 border border-indigo-300 text-indigo-950 font-bold">
                      {{ ev.destino }}
                    </span>
                  </div>
                  <p v-else class="text-[11px] text-slate-700 leading-snug">
                    {{ ev.resumo }}
                  </p>
                  <div v-if="ev.especialidade_indicada" class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-100 border border-amber-300 text-amber-950 text-[10px] font-bold">
                    <span>🏷️</span>
                    <span>Especialidade indicada: {{ ev.especialidade_indicada }}</span>
                  </div>
                  <div class="text-[10px] text-slate-500">
                    Por <strong>{{ ev.usuario }}</strong><template v-if="ev.perfil"> ({{ ev.perfil }})</template>
                  </div>
                </div>

                <!-- Item 3: EVENTO / TRANSIÇÃO DO AGHU -->
                <div
                  v-else
                  class="p-3 rounded-xl border bg-teal-50/45 border-teal-200 text-slate-800 space-y-1.5"
                >
                  <div class="flex items-center justify-between gap-2 flex-wrap">
                    <div class="flex items-center gap-1.5 flex-wrap">
                      <span class="px-1.5 py-0.5 rounded text-[9.5px] font-extrabold uppercase bg-teal-100 text-teal-900 border border-teal-300">
                        🏥 Evento AGHU · {{ ev.etapa }}
                      </span>
                      <span
                        v-if="ev.futuro"
                        class="px-1.5 py-0.5 rounded text-[9.5px] font-bold bg-blue-100 text-blue-800 border border-blue-200"
                      >
                        Agendamento futuro
                      </span>
                    </div>
                    <span class="font-mono text-[10.5px] font-semibold text-slate-600">
                      {{ formatarDataHora(ev.data_evento) }}
                    </span>
                  </div>
                  <div class="flex items-center flex-wrap gap-1.5 text-[11px] leading-snug">
                    <template v-if="ev.tabela_origem_nome">
                      <span class="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 font-semibold">
                        {{ ev.tabela_origem_nome }}
                      </span>
                      <span class="font-extrabold text-teal-700">➔</span>
                      <span class="px-2 py-0.5 rounded bg-teal-100 border border-teal-300 text-teal-950 font-bold">
                        {{ ev.tabela_destino_nome }}
                      </span>
                    </template>
                    <template v-else>
                      <span class="px-2 py-0.5 rounded bg-teal-100 border border-teal-300 text-teal-950 font-bold">
                        {{ ev.tabela_destino_nome }}
                      </span>
                    </template>
                  </div>
                  <div class="text-[10.5px] text-slate-600 flex items-center flex-wrap gap-x-2">
                    <span v-if="ev.grade_sigla">Especialidade <strong>{{ ev.grade_sigla }}</strong><template v-if="ev.grade_nome"> ({{ ev.grade_nome }})</template></span>
                    <span v-if="ev.status_consulta">· Status: <strong>{{ ev.status_consulta }}</strong></span>
                    <span v-if="ev.numero_consulta" class="font-mono text-[10px] text-slate-500">· Consulta #{{ ev.numero_consulta }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Rodapé -->
        <div class="flex justify-end pt-3 border-t border-gray-200 shrink-0">
          <Button type="button" @click="fecharCardPaciente" variant="secondary">
            Fechar
          </Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue';
import { useToast } from 'vue-toastification';
import * as XLSX from 'xlsx-js-style';
import api from '../services/api';
import Card from '../components/Card.vue';
import Button from '../components/Button.vue';
import LoadingIndicator from '../components/LoadingIndicator.vue';
import Pagination from '../components/Pagination.vue';
import { usePerfisStore } from '../stores/perfis';

const toast = useToast();
const perfisStore = usePerfisStore();

const loading = ref(false);
const atualizadoEm = ref('');
const janelaMeses = ref(12);

const config = ref<any>({
  janela_meses: 12,
  grades_epo: [],
  grades_preop: [],
  grades_apa: [],
  grupos_exames: []
});

type AbaTabelaId = 'T1_1' | 'T1_2' | 'T2' | 'T3_1' | 'T3_2' | 'T4';

const tabela11EpoAgendada = ref<any[]>([]);
const tabela12EpoNaoRealizada = ref<any[]>([]);
const tabela2EpoRealizada = ref<any[]>([]);
const tabela31ApaAgendada = ref<any[]>([]);
const tabela32ApaNaoRealizada = ref<any[]>([]);
const tabela4ApaRealizada = ref<any[]>([]);

// Aba ativa entre as 6 tabelas, Subtabela ativa e Subdivisão de Status da Ação
type SubstatusAcaoTipo = 'FUTURO' | 'PENDENTES' | 'SOLICITADAS';
const abaAtiva = ref<AbaTabelaId>('T1_1');
const subtabelaAtiva = ref<string>('PRINCIPAL');
const substatusAcaoAtiva = ref<SubstatusAcaoTipo>('PENDENTES');
const processandoClassificacao = ref(false);

// Especialidades cirúrgicas cadastradas no menu Usuários (para indicação opcional em 2. Reagendamento imediato)
const especialidadesCirurgicasUsuarios = computed(() => {
  const seen = new Set<string>();
  return (perfisStore.perfis || [])
    .filter(p => p.tipo === 'ESPECIALIDADE')
    .map(p => (p.especialidade || p.nome || '').trim())
    .filter(nome => {
      if (!nome) return false;
      const key = nome.toUpperCase();
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    })
    .sort((a, b) => a.localeCompare(b, 'pt-BR'));
});

// Busca global por prontuário/nome em todas as 6 tabelas
const buscaGlobalProntuario = ref('');

// Filtros modificáveis da tabela ativa
const filtroProntuario = ref('');
const filtroDataDe = ref('');
const filtroDataAte = ref('');
const filtroStatusConsulta = ref('');
const filtroApenasComObservacaoVigente = ref(false);
const filtroApenasSemObservacaoVigente = ref(false);
const gradesSelecionadasFiltro = ref<string[]>([]);

watch(filtroApenasComObservacaoVigente, (val) => {
  if (val) filtroApenasSemObservacaoVigente.value = false;
});
watch(filtroApenasSemObservacaoVigente, (val) => {
  if (val) filtroApenasComObservacaoVigente.value = false;
});

// Filtros adicionais das Tabelas 2 e 4 (Exames Pré-Op e Consultas Pré-Op)
const filtroGrupoExame22 = ref('');
const filtroSituacaoExames22 = ref('');
const filtroSituacaoConsultaPreop22 = ref('');
const filtroGradeConsultaPreop22 = ref('');

// Filtro adicional exclusivo da Tabela 4 (Cirurgia pós-APA no AGHU)
const filtroCirurgiaPosApa4 = ref('');

// Controle de recolhimento de cards de exames por prontuário (Padrão: todos visíveis = false)
const examesRecolhidos = ref<Record<string, boolean>>({});

// Paginação
const paginaAtual = ref(1);
const itensPorPagina = ref(50);

const isAbaApa = computed(() => abaAtiva.value === 'T3_1' || abaAtiva.value === 'T3_2' || abaAtiva.value === 'T4');
const abaPossuiClassificacoes = computed(() => ['T1_2', 'T2', 'T3_2', 'T4'].includes(abaAtiva.value));

const contarResumoTabela = (tabelaId: AbaTabelaId, lista: any[]) => {
  let totalPrincipal = 0;
  let totalSubtabelas = 0;
  let alertasPendentes = 0;
  let verde = 0;
  let amarelo = 0;
  let vermelho = 0;

  if (tabelaId === 'T1_1' || tabelaId === 'T3_1') {
    totalPrincipal = lista.length;
    verde = lista.length;
    return {
      total: lista.length,
      totalPrincipal,
      totalSubtabelas: 0,
      alertasPendentes: 0,
      verde,
      amarelo: 0,
      vermelho: 0,
      tooltipVerde: `Verde claro (${verde}): todos os pacientes deste painel (não há ação a ser feita)`,
      tooltipAmarelo: '',
      tooltipVermelho: '',
    };
  }

  for (const r of lista) {
    const sub = r.subtabela || 'PRINCIPAL';
    if (sub === 'PRINCIPAL') {
      totalPrincipal++;
      amarelo++;
      continue;
    }

    totalSubtabelas++;
    if (r.classificacao_info?.requer_acao && !r.classificacao_info?.acao_realizada) {
      alertasPendentes++;
    }

    if (tabelaId === 'T1_2') {
      if (sub === 'REAGENDAR_EPO') {
        const stReag = obterSubstatusReagendamentoRow(r);
        if (stReag === 'FUTURO') amarelo++;
        else if (stReag === 'SOLICITADO') verde++;
        else vermelho++;
      } else {
        verde++;
      }
    } else if (tabelaId === 'T2') {
      if (sub === 'REAGENDAR_EPO') {
        const stReag = obterSubstatusReagendamentoRow(r);
        if (stReag === 'FUTURO') amarelo++;
        else if (stReag === 'SOLICITADO') verde++;
        else vermelho++;
      } else if (sub === 'AGENDAR_APA') {
        if (r.classificacao_info?.acao_realizada) verde++;
        else vermelho++;
      } else {
        verde++;
      }
    } else if (tabelaId === 'T3_2' || tabelaId === 'T4') {
      if (sub === 'REAGENDAR_APA') {
        if (r.classificacao_info?.acao_realizada) verde++;
        else vermelho++;
      } else {
        verde++;
      }
    }
  }

  const tooltipsPorTabela: Record<string, { verde: string; amarelo: string; vermelho: string }> = {
    T1_2: {
      verde: `Verde claro (${verde}): Reagendamento solicitado + Sem seguimento cirúrgico`,
      amarelo: `Amarelo claro (${amarelo}): Lista Principal + Reagendamento futuro`,
      vermelho: `Vermelho (${vermelho}): Reagendamento imediato (alerta ativo)`,
    },
    T2: {
      verde: `Verde claro (${verde}): Reagendamento solicitado + Agendamento solicitado + Sem seguimento cirúrgico`,
      amarelo: `Amarelo claro (${amarelo}): Lista Principal + Reagendamento futuro`,
      vermelho: `Vermelho (${vermelho}): Reagendamento imediato + Agendamento imediato (alerta ativo)`,
    },
    T3_2: {
      verde: `Verde claro (${verde}): Reagendamento solicitado + Sem seguimento cirúrgico`,
      amarelo: `Amarelo claro (${amarelo}): Lista Principal`,
      vermelho: `Vermelho (${vermelho}): Reagendamento imediato (alerta ativo)`,
    },
    T4: {
      verde: `Verde claro (${verde}): Reagendamento solicitado + Paciente "liberado para cirurgia" no Sistema LEC + Procedimento já realizado + Sem seguimento cirúrgico`,
      amarelo: `Amarelo claro (${amarelo}): Lista Principal`,
      vermelho: `Vermelho (${vermelho}): Reagendamento imediato (alerta ativo)`,
    },
  };

  const tt = tooltipsPorTabela[tabelaId] || { verde: '', amarelo: '', vermelho: '' };
  return {
    total: lista.length,
    totalPrincipal,
    totalSubtabelas,
    alertasPendentes,
    verde,
    amarelo,
    vermelho,
    tooltipVerde: tt.verde,
    tooltipAmarelo: tt.amarelo,
    tooltipVermelho: tt.vermelho,
  };
};

const abasTabelas = computed(() => {
  const r11 = contarResumoTabela('T1_1', tabela11EpoAgendada.value);
  const r12 = contarResumoTabela('T1_2', tabela12EpoNaoRealizada.value);
  const r2 = contarResumoTabela('T2', tabela2EpoRealizada.value);
  const r31 = contarResumoTabela('T3_1', tabela31ApaAgendada.value);
  const r32 = contarResumoTabela('T3_2', tabela32ApaNaoRealizada.value);
  const r4 = contarResumoTabela('T4', tabela4ApaRealizada.value);

  return [
    {
      id: 'T1_1' as const,
      estagio: 1,
      estagioLabel: 'Estágio 1 — EPO',
      estagioBadgeClass: 'bg-indigo-100 text-indigo-800 border border-indigo-200',
      slugArquivo: 'consulta_epo_agendada',
      titulo: 'Consulta EPO agendada',
      subtitulo: 'Somente agendadas para hoje / data futura',
      regraAutomatica: 'Filtro automático: consulta mais recente por (Prontuário + Especialidade EPO) com status Agendado para hoje ou data futura · Ordenação: da data mais antiga para a mais recente.',
      ordenacaoTexto: 'Data da consulta EPO (mais antiga ➔ mais recente)',
      ...r11,
      activeClass: 'bg-indigo-700 border-indigo-700 text-white shadow-sm ring-2 ring-indigo-300',
      inactiveClass: 'bg-white border-indigo-200 border-l-4 border-l-indigo-500 hover:bg-indigo-50/40 text-gray-800',
      pillClass: 'bg-indigo-100 text-indigo-800'
    },
    {
      id: 'T1_2' as const,
      estagio: 1,
      estagioLabel: 'Estágio 1 — EPO',
      estagioBadgeClass: 'bg-indigo-100 text-indigo-800 border border-indigo-200',
      slugArquivo: 'consulta_epo_nao_realizada',
      titulo: 'Consulta EPO não realizada',
      subtitulo: 'Faltas (paciente/profissional) e agendadas em data passada',
      regraAutomatica: 'Filtro automático: consulta mais recente por (Prontuário + Especialidade EPO) com status Falta do paciente, Falta do profissional ou Agendado (data passada) · Ordenação: da data mais antiga para a mais recente.',
      ordenacaoTexto: 'Data da consulta EPO (mais antiga ➔ mais recente)',
      ...r12,
      activeClass: 'bg-rose-700 border-rose-700 text-white shadow-sm ring-2 ring-rose-300',
      inactiveClass: 'bg-white border-indigo-200 border-l-4 border-l-rose-500 hover:bg-rose-50/40 text-gray-800',
      pillClass: 'bg-rose-100 text-rose-800'
    },
    {
      id: 'T2' as const,
      estagio: 1,
      estagioLabel: 'Estágio 1 — EPO',
      estagioBadgeClass: 'bg-indigo-100 text-indigo-800 border border-indigo-200',
      slugArquivo: 'consulta_epo_realizada',
      titulo: 'Consulta EPO realizada',
      subtitulo: 'Cards de Exames e Pareceres Pré-Op solicitados',
      regraAutomatica: 'Filtro automático: consulta mais recente por (Prontuário + Especialidade EPO) com status Realizado (ou enviada como Realizada sem registro no AGHU), exibindo os cards dos exames e consultas pré-operatórias solicitados · Ordenação: da data mais antiga para a mais recente.',
      ordenacaoTexto: 'Data da consulta EPO (mais antiga ➔ mais recente)',
      ...r2,
      activeClass: 'bg-teal-700 border-teal-700 text-white shadow-sm ring-2 ring-teal-300',
      inactiveClass: 'bg-white border-indigo-200 border-l-4 border-l-teal-600 hover:bg-teal-50/40 text-gray-800',
      pillClass: 'bg-teal-100 text-teal-800'
    },
    {
      id: 'T3_1' as const,
      estagio: 2,
      estagioLabel: 'Estágio 2 — APA',
      estagioBadgeClass: 'bg-emerald-100 text-emerald-800 border border-emerald-200',
      slugArquivo: 'apa_agendada',
      titulo: 'APA agendada',
      subtitulo: `Somente agendadas para hoje / data futura (${siglasApaTexto.value})`,
      regraAutomatica: 'Filtro automático: consulta mais recente por (Prontuário + Especialidade APA) com status Agendado para hoje ou data futura · Ordenação: da data mais antiga para a mais recente.',
      ordenacaoTexto: 'Data da APA (mais antiga ➔ mais recente)',
      ...r31,
      activeClass: 'bg-amber-600 border-amber-600 text-white shadow-sm ring-2 ring-amber-300',
      inactiveClass: 'bg-white border-emerald-200 border-l-4 border-l-amber-500 hover:bg-amber-50/40 text-gray-800',
      pillClass: 'bg-amber-100 text-amber-800'
    },
    {
      id: 'T3_2' as const,
      estagio: 2,
      estagioLabel: 'Estágio 2 — APA',
      estagioBadgeClass: 'bg-emerald-100 text-emerald-800 border border-emerald-200',
      slugArquivo: 'apa_nao_realizada',
      titulo: 'APA não realizada',
      subtitulo: 'Faltas (paciente/profissional) e agendadas em data passada',
      regraAutomatica: 'Filtro automático: consulta mais recente por (Prontuário + Especialidade APA) com status Falta do paciente, Falta do profissional ou Agendado (data passada) · Ordenação: da data mais antiga para a mais recente.',
      ordenacaoTexto: 'Data da APA (mais antiga ➔ mais recente)',
      ...r32,
      activeClass: 'bg-orange-700 border-orange-700 text-white shadow-sm ring-2 ring-orange-300',
      inactiveClass: 'bg-white border-emerald-200 border-l-4 border-l-orange-600 hover:bg-orange-50/40 text-gray-800',
      pillClass: 'bg-orange-100 text-orange-800'
    },
    {
      id: 'T4' as const,
      estagio: 2,
      estagioLabel: 'Estágio 2 — APA',
      estagioBadgeClass: 'bg-emerald-100 text-emerald-800 border border-emerald-200',
      slugArquivo: 'apa_realizada',
      titulo: 'APA realizada',
      subtitulo: 'Cards de Exames, Consultas Pré-Op e Cirurgia pós-APA',
      regraAutomatica: 'Filtro automático: consulta mais recente por (Prontuário + Especialidade APA) com status Realizado (ou enviada como Realizada sem registro no AGHU), exibindo os cards dos exames e consultas pré-operatórias do período selecionado e cirurgias registradas no AGHU a partir da data da APA · Ordenação: da data mais antiga para a mais recente.',
      ordenacaoTexto: 'Data da APA (mais antiga ➔ mais recente)',
      ...r4,
      activeClass: 'bg-emerald-700 border-emerald-700 text-white shadow-sm ring-2 ring-emerald-300',
      inactiveClass: 'bg-white border-emerald-200 border-l-4 border-l-emerald-600 hover:bg-emerald-50/40 text-gray-800',
      pillClass: 'bg-emerald-100 text-emerald-800'
    }
  ];
});

const abasEstagio1 = computed(() => abasTabelas.value.filter(a => a.estagio === 1));
const abasEstagio2 = computed(() => abasTabelas.value.filter(a => a.estagio === 2));

const abaAtualInfo = computed(() => abasTabelas.value.find(a => a.id === abaAtiva.value));

const gradesEpoAtivas = computed(() => (config.value.grades_epo || []).filter((g: any) => g.ativo !== false));
const gradesPreopAtivas = computed(() => (config.value.grades_preop || []).filter((g: any) => g.ativo !== false));
const gradesApaAtivas = computed(() => (config.value.grades_apa || []).filter((g: any) => g.ativo !== false));
const gruposExamesAtivos = computed(() => (config.value.grupos_exames || []).filter((g: any) => g.ativo !== false));

const siglasPreopTexto = computed(() => {
  const list = gradesPreopAtivas.value.map((g: any) => g.sigla);
  return list.length > 0 ? list.join(' / ') : 'Consultas Pré-Op';
});

const siglasApaTexto = computed(() => {
  const list = gradesApaAtivas.value.map((g: any) => g.sigla);
  return list.length > 0 ? list.join(' / ') : 'APA';
});

// Definição das Subtabelas e Opções de Classificação por Tabela (1.2, 2, 3.2 e 4)
const subtabelasAbaAtual = computed(() => {
  const lista = listaBaseAbaAtiva.value;

  const resumoSub = (cod: string) => {
    const rowsSub = lista.filter(r => (r.subtabela || 'PRINCIPAL') === cod);
    let alertasPendentes = 0;
    let verde = 0;
    let amarelo = 0;
    let vermelho = 0;

    if (cod === 'PRINCIPAL') {
      amarelo = rowsSub.length;
      return {
        total: rowsSub.length,
        multiCor: false,
        alertasPendentes: 0,
        verde,
        amarelo,
        vermelho,
        tooltipVerde: '',
        tooltipAmarelo: `Amarelo claro (${amarelo}): Lista Principal`,
        tooltipVermelho: '',
      };
    }

    if (cod === 'REAGENDAR_EPO') {
      for (const r of rowsSub) {
        const st = obterSubstatusReagendamentoRow(r);
        if (st === 'FUTURO') amarelo++;
        else if (st === 'SOLICITADO') verde++;
        else {
          vermelho++;
          alertasPendentes++;
        }
      }
      return {
        total: rowsSub.length,
        multiCor: true,
        alertasPendentes,
        verde,
        amarelo,
        vermelho,
        tooltipVerde: `Verde claro (${verde}): 3. Reagendamento solicitado`,
        tooltipAmarelo: `Amarelo claro (${amarelo}): 1. Reagendamento futuro`,
        tooltipVermelho: `Vermelho (${vermelho}): 2. Reagendamento imediato (alerta ativo)`,
      };
    }

    if (cod === 'AGENDAR_APA' || cod === 'REAGENDAR_APA') {
      const isReagApa = cod === 'REAGENDAR_APA';
      for (const r of rowsSub) {
        if (r.classificacao_info?.acao_realizada) verde++;
        else {
          vermelho++;
          alertasPendentes++;
        }
      }
      return {
        total: rowsSub.length,
        multiCor: true,
        alertasPendentes,
        verde,
        amarelo: 0,
        vermelho,
        tooltipVerde: `Verde claro (${verde}): ${isReagApa ? '2. Reagendamento solicitado' : '2. Agendamento solicitado'}`,
        tooltipAmarelo: '',
        tooltipVermelho: `Vermelho (${vermelho}): ${isReagApa ? '1. Reagendamento imediato' : '1. Agendamento imediato'} (alerta ativo)`,
      };
    }

    // PACIENTE_PRONTO_LEC, SEM_SEGUIMENTO ou PROCEDIMENTO_JA_REALIZADO (cor única verde claro, sem pendência)
    verde = rowsSub.length;
    const lblVerde =
      cod === 'PACIENTE_PRONTO_LEC'
        ? 'Paciente "liberado para cirurgia" no Sistema LEC'
        : (cod === 'PROCEDIMENTO_JA_REALIZADO' ? 'Procedimento já realizado' : 'Sem seguimento cirúrgico');
    return {
      total: rowsSub.length,
      multiCor: false,
      alertasPendentes: 0,
      verde,
      amarelo: 0,
      vermelho: 0,
      tooltipVerde: `Verde claro (${verde}): ${lblVerde}`,
      tooltipAmarelo: '',
      tooltipVermelho: '',
    };
  };

  if (abaAtiva.value === 'T1_2') {
    return [
      { id: 'PRINCIPAL', icone: '📋', titulo: 'Lista Principal', descricao: 'Pacientes aguardando análise / classificação', ...resumoSub('PRINCIPAL') },
      { id: 'REAGENDAR_EPO', icone: '📅', titulo: 'Classificação: Reagendar consulta EPO', descricao: 'Solicitação de reagendamento de EPO', ...resumoSub('REAGENDAR_EPO') },
      { id: 'SEM_SEGUIMENTO', icone: '🚫', titulo: 'Classificação: Sem seguimento cirúrgico', descricao: 'Sem seguimento cirúrgico identificado', ...resumoSub('SEM_SEGUIMENTO') },
    ];
  }
  if (abaAtiva.value === 'T2') {
    return [
      { id: 'PRINCIPAL', icone: '📋', titulo: 'Lista Principal', descricao: 'Pacientes com EPO realizada aguardando liberação/ação', ...resumoSub('PRINCIPAL') },
      { id: 'REAGENDAR_EPO', icone: '📅', titulo: 'Classificação: Reagendar consulta EPO', descricao: 'Solicitação de reagendamento de EPO', ...resumoSub('REAGENDAR_EPO') },
      { id: 'AGENDAR_APA', icone: '📅', titulo: 'Classificação: Agendar consulta APA', descricao: 'Solicitação de marcação da APA', ...resumoSub('AGENDAR_APA') },
      { id: 'SEM_SEGUIMENTO', icone: '🚫', titulo: 'Classificação: Sem seguimento cirúrgico', descricao: 'Sem seguimento cirúrgico identificado', ...resumoSub('SEM_SEGUIMENTO') },
    ];
  }
  if (abaAtiva.value === 'T3_2') {
    return [
      { id: 'PRINCIPAL', icone: '📋', titulo: 'Lista Principal', descricao: 'Pacientes aguardando análise / classificação', ...resumoSub('PRINCIPAL') },
      { id: 'REAGENDAR_APA', icone: '📅', titulo: 'Classificação: Reagendar consulta APA', descricao: 'Solicitação de reagendamento de APA', ...resumoSub('REAGENDAR_APA') },
      { id: 'SEM_SEGUIMENTO', icone: '🚫', titulo: 'Classificação: Sem seguimento cirúrgico', descricao: 'Sem seguimento cirúrgico identificado', ...resumoSub('SEM_SEGUIMENTO') },
    ];
  }
  if (abaAtiva.value === 'T4') {
    return [
      { id: 'PRINCIPAL', icone: '📋', titulo: 'Lista Principal', descricao: 'Pacientes com APA realizada aguardando ação', ...resumoSub('PRINCIPAL') },
      { id: 'REAGENDAR_APA', icone: '📅', titulo: 'Classificação: Reagendar consulta APA', descricao: 'Solicitação de reagendamento de APA', ...resumoSub('REAGENDAR_APA') },
      { id: 'PACIENTE_PRONTO_LEC', icone: '🏥', titulo: 'Classificação: Paciente "liberado para cirurgia" no Sistema LEC', descricao: 'Sinalizar paciente "liberado para cirurgia" no Sistema LEC', ...resumoSub('PACIENTE_PRONTO_LEC') },
      { id: 'PROCEDIMENTO_JA_REALIZADO', icone: '🩺', titulo: 'Classificação: Procedimento já realizado', descricao: 'Procedimento cirúrgico já realizado (manual)', ...resumoSub('PROCEDIMENTO_JA_REALIZADO') },
      { id: 'SEM_SEGUIMENTO', icone: '🚫', titulo: 'Classificação: Sem seguimento cirúrgico', descricao: 'Sem seguimento cirúrgico identificado', ...resumoSub('SEM_SEGUIMENTO') },
    ];
  }
  return [];
});

const opcoesClassificacaoAbaAtual = computed(() => {
  if (abaAtiva.value === 'T1_2') {
    return [
      { codigo: 'REAGENDAR_EPO', icone: '📅', label: 'Reagendar consulta EPO', hint: 'Segrega para a classificação Reagendar consulta EPO (futuro ou imediato com alerta)', btnClass: 'bg-amber-50 hover:bg-amber-100 text-amber-900 border-amber-300' },
      { codigo: 'SEM_SEGUIMENTO', icone: '🚫', label: 'Sem seguimento cirúrgico', hint: 'Segrega para a classificação Sem seguimento cirúrgico', btnClass: 'bg-slate-50 hover:bg-slate-100 text-slate-700 border-slate-300' },
      { codigo: 'REALIZADA_SEM_REGISTRO_AGHU', icone: '✅', label: 'Realizada (sem registro no AGHU)', hint: 'Envia para a Lista Principal de Consulta EPO realizada com status equivalente a Realizada', btnClass: 'bg-emerald-50 hover:bg-emerald-100 text-emerald-900 border-emerald-300' },
    ];
  }
  if (abaAtiva.value === 'T2') {
    return [
      { codigo: 'REAGENDAR_EPO', icone: '📅', label: 'Reagendar consulta EPO', hint: 'Segrega para a classificação Reagendar consulta EPO (futuro ou imediato com alerta)', btnClass: 'bg-amber-50 hover:bg-amber-100 text-amber-900 border-amber-300' },
      { codigo: 'AGENDAR_APA', icone: '📅', label: 'Agendar consulta APA', hint: 'Segrega para a classificação Agendar consulta APA e gera alerta vermelho até ser marcada como solicitada ou até a consulta ser efetivamente agendada no AGHU (novo evento)', btnClass: 'bg-amber-50 hover:bg-amber-100 text-amber-900 border-amber-300' },
      { codigo: 'SEM_SEGUIMENTO', icone: '🚫', label: 'Sem seguimento cirúrgico', hint: 'Segrega para a classificação Sem seguimento cirúrgico', btnClass: 'bg-slate-50 hover:bg-slate-100 text-slate-700 border-slate-300' },
    ];
  }
  if (abaAtiva.value === 'T3_2') {
    return [
      { codigo: 'REAGENDAR_APA', icone: '📅', label: 'Reagendar consulta APA', hint: 'Segrega para a classificação Reagendar consulta APA e gera alerta vermelho até ser marcada como solicitada ou até a consulta ser efetivamente agendada no AGHU (novo evento)', btnClass: 'bg-amber-50 hover:bg-amber-100 text-amber-900 border-amber-300' },
      { codigo: 'SEM_SEGUIMENTO', icone: '🚫', label: 'Sem seguimento cirúrgico', hint: 'Segrega para a classificação Sem seguimento cirúrgico', btnClass: 'bg-slate-50 hover:bg-slate-100 text-slate-700 border-slate-300' },
      { codigo: 'REALIZADA_SEM_REGISTRO_AGHU', icone: '✅', label: 'Realizada (sem registro no AGHU)', hint: 'Envia para a Lista Principal de APA realizada com status equivalente a Realizada', btnClass: 'bg-emerald-50 hover:bg-emerald-100 text-emerald-900 border-emerald-300' },
    ];
  }
  if (abaAtiva.value === 'T4') {
    return [
      { codigo: 'REAGENDAR_APA', icone: '📅', label: 'Reagendar consulta APA', hint: 'Segrega para a classificação Reagendar consulta APA e gera alerta vermelho até ser marcada como solicitada ou até a consulta ser efetivamente agendada no AGHU (novo evento)', btnClass: 'bg-amber-50 hover:bg-amber-100 text-amber-900 border-amber-300' },
      { codigo: 'PACIENTE_PRONTO_LEC', icone: '🏥', label: 'Paciente "liberado para cirurgia" no Sistema LEC', hint: 'Classifica o paciente como "liberado para cirurgia" no Sistema LEC mediante confirmação (sem pendência)', btnClass: 'bg-emerald-50 hover:bg-emerald-100 text-emerald-900 border-emerald-300' },
      { codigo: 'PROCEDIMENTO_JA_REALIZADO', icone: '🩺', label: 'Procedimento já realizado', hint: 'Segrega manualmente o paciente para a classificação Procedimento já realizado', btnClass: 'bg-emerald-50 hover:bg-emerald-100 text-emerald-900 border-emerald-300' },
      { codigo: 'SEM_SEGUIMENTO', icone: '🚫', label: 'Sem seguimento cirúrgico', hint: 'Segrega para a classificação Sem seguimento cirúrgico', btnClass: 'bg-slate-50 hover:bg-slate-100 text-slate-700 border-slate-300' },
    ];
  }
  return [];
});

const isAcaoAgendamentoConsulta = (clsInfo: any) => {
  return ['REAGENDAR_EPO', 'AGENDAR_APA', 'REAGENDAR_APA'].includes(clsInfo?.classificacao);
};

const isClassificacaoReagendamentoTriplo = (clsInfo: any) => {
  return clsInfo?.classificacao === 'REAGENDAR_EPO';
};

const obterSubstatusReagendamentoRow = (row: any): 'FUTURO' | 'IMEDIATO' | 'SOLICITADO' => {
  const info = row?.classificacao_info;
  const raw = String(info?.substatus_reagendamento || '').trim().toUpperCase();
  if (raw === 'FUTURO' || raw === 'SOLICITADO') return raw;
  if (raw === 'IMEDIATO' || raw === 'PENDENTE') return 'IMEDIATO';
  return info?.acao_realizada ? 'SOLICITADO' : 'IMEDIATO';
};

const obterRotulosSubdivisaoDupla = (subId: string) => {
  if (subId === 'AGENDAR_APA') {
    return {
      pendente: '1. Agendamento imediato',
      pendenteCurto: 'Agendamento imediato',
      concluida: '2. Agendamento solicitado',
      concluidaCurto: 'Agendamento solicitado',
      descPendente: 'Gera alerta vermelho · Ordem pela data da solicitação imediata (mais antiga → mais recente)',
      descConcluida: 'Não gera alerta · Ordem pela data do check (mais antiga → mais recente) · Pode desfazer',
      textoBotaoCheck: 'Agendamento imediato — Marcar como solicitado',
      textoBotaoConcluido: 'Agendamento solicitado',
      prefixoData: 'Solicitado',
      termoCumprimento: 'solicitado',
    };
  }
  if (subId === 'REAGENDAR_APA') {
    return {
      pendente: '1. Reagendamento imediato',
      pendenteCurto: 'Reagendamento imediato',
      concluida: '2. Reagendamento solicitado',
      concluidaCurto: 'Reagendamento solicitado',
      descPendente: 'Gera alerta vermelho · Ordem pela data da solicitação imediata (mais antiga → mais recente)',
      descConcluida: 'Não gera alerta · Ordem pela data do check (mais antiga → mais recente) · Pode desfazer',
      textoBotaoCheck: 'Reagendamento imediato — Marcar como solicitado',
      textoBotaoConcluido: 'Reagendamento solicitado',
      prefixoData: 'Solicitado',
      termoCumprimento: 'solicitado',
    };
  }
  return {
    pendente: '1. Reclassificação imediata',
    pendenteCurto: 'Reclassificação imediata',
    concluida: '2. Reclassificação executada',
    concluidaCurto: 'Reclassificação executada',
    descPendente: 'Gera alerta vermelho · Pode receber o check (marcar como executada) ou ser cancelada',
    descConcluida: 'Não gera mais alerta · Aguarda novo evento no AGHU · Pode ser desfeita',
    textoBotaoCheck: 'Reclassificação imediata — Marcar como executada',
    textoBotaoConcluido: 'Reclassificação executada no Sistema LEC',
    prefixoData: 'Executada',
    termoCumprimento: 'executada',
  };
};

const rotulosSubdivisaoAtual = computed(() => obterRotulosSubdivisaoDupla(subtabelaAtiva.value));

const obterTextoStatusAcaoSubtabela = (clsInfo: any) => {
  const rot = obterRotulosSubdivisaoDupla(clsInfo?.classificacao || '');
  if (clsInfo?.acao_realizada) {
    return rot.textoBotaoConcluido;
  }
  return rot.textoBotaoCheck;
};

const obterPrefixoDataAcaoSubtabela = (clsInfo: any) => {
  return obterRotulosSubdivisaoDupla(clsInfo?.classificacao || '').prefixoData;
};

const selecionarSubtabela = (subId: string) => {
  subtabelaAtiva.value = subId;
  if (subId === 'REAGENDAR_EPO') {
    const infoSub = subtabelasAbaAtual.value.find(s => s.id === subId);
    substatusAcaoAtiva.value = (infoSub?.alertasPendentes || 0) > 0 ? 'PENDENTES' : 'FUTURO';
  } else {
    substatusAcaoAtiva.value = 'PENDENTES';
  }
  paginaAtual.value = 1;
};

const selecionarSubstatusAcao = (statusAcao: SubstatusAcaoTipo) => {
  substatusAcaoAtiva.value = statusAcao;
  paginaAtual.value = 1;
};

const subtabelaPossuiSubdivisao = computed(() => {
  return ['REAGENDAR_EPO', 'AGENDAR_APA', 'REAGENDAR_APA'].includes(subtabelaAtiva.value);
});

const subtabelaPossuiReagendamentoTriplo = computed(() => {
  return subtabelaAtiva.value === 'REAGENDAR_EPO';
});

const subtabelaAtualInfo = computed(() => {
  return subtabelasAbaAtual.value.find(s => s.id === subtabelaAtiva.value) || null;
});

const contagemSubdivisaoAtual = computed(() => {
  if (!subtabelaPossuiSubdivisao.value) return { futuro: 0, pendentes: 0, solicitadas: 0 };
  const rowsSub = listaBaseAbaAtiva.value.filter(r => (r.subtabela || 'PRINCIPAL') === subtabelaAtiva.value);
  let futuro = 0;
  let pendentes = 0;
  let solicitadas = 0;
  const isTriplo = subtabelaPossuiReagendamentoTriplo.value;
  for (const r of rowsSub) {
    if (isTriplo) {
      const st = obterSubstatusReagendamentoRow(r);
      if (st === 'FUTURO') futuro++;
      else if (st === 'SOLICITADO') solicitadas++;
      else pendentes++;
    } else if (r.classificacao_info?.acao_realizada) {
      solicitadas++;
    } else {
      pendentes++;
    }
  }
  return { futuro, pendentes, solicitadas };
});

// Modal de Escolha: 1. Reagendamento futuro vs 2. Reagendamento imediato (com especialidade opcional)
const modalReagendamento = ref<{
  aberto: boolean;
  modo: 'LISTA_PRINCIPAL' | 'PROMOVER_FUTURO';
  row: any;
  codigoClassificacao: string;
  label: string;
  clsInfo?: any;
  especialidadeIndicada: string;
  decisaoObservacaoVigente: '' | 'MANTER' | 'ENCERRAR';
}>({
  aberto: false,
  modo: 'LISTA_PRINCIPAL',
  row: null,
  codigoClassificacao: '',
  label: '',
  clsInfo: undefined,
  especialidadeIndicada: '',
  decisaoObservacaoVigente: '',
});

const fecharModalReagendamento = () => {
  modalReagendamento.value.aberto = false;
};

const abrirModalPromoverFuturo = (row: any, clsInfo: any) => {
  modalReagendamento.value = {
    aberto: true,
    modo: 'PROMOVER_FUTURO',
    row,
    codigoClassificacao: clsInfo.classificacao,
    label: clsInfo.label || clsInfo.classificacao,
    clsInfo,
    especialidadeIndicada: clsInfo.especialidade_indicada || '',
    decisaoObservacaoVigente: '',
  };
};

const confirmarReagendamentoFuturo = async () => {
  const m = modalReagendamento.value;
  if (!m.aberto || !m.row) return;
  if (m.row.observacao_vigente && !m.decisaoObservacaoVigente) return;
  const encerrarObs = Boolean(m.row.observacao_vigente && m.decisaoObservacaoVigente === 'ENCERRAR');
  await aplicarClassificacao(m.row, m.codigoClassificacao, 'FUTURO', m.especialidadeIndicada, encerrarObs);
  fecharModalReagendamento();
};

const confirmarReagendamentoImediato = async () => {
  const m = modalReagendamento.value;
  if (!m.aberto || !m.row) return;
  if (m.row.observacao_vigente && !m.decisaoObservacaoVigente) return;
  const encerrarObs = Boolean(m.row.observacao_vigente && m.decisaoObservacaoVigente === 'ENCERRAR');
  if (m.modo === 'LISTA_PRINCIPAL') {
    await aplicarClassificacao(m.row, m.codigoClassificacao, 'IMEDIATO', m.especialidadeIndicada, encerrarObs);
  } else if (m.clsInfo) {
    await executarTransicaoClassificacao(m.row, m.clsInfo.id, 'IMEDIATO', m.especialidadeIndicada, encerrarObs);
  }
  fecharModalReagendamento();
};

// Modal de Escolha de Destino ao Cancelar (Futuro/Imediato) ou Desfazer (Solicitado)
const modalTransicaoDestino = ref<{
  aberto: boolean;
  tipoAcao: 'CANCELAR' | 'DESFAZER';
  row: any;
  clsInfo: any;
  origemLabel: string;
  destinoSelecionado: string;
  opcoes: Array<{ destino: string; titulo: string; descricao: string }>;
  decisaoObservacaoVigente: '' | 'MANTER' | 'ENCERRAR';
}>({
  aberto: false,
  tipoAcao: 'CANCELAR',
  row: null,
  clsInfo: null,
  origemLabel: '',
  destinoSelecionado: '',
  opcoes: [],
  decisaoObservacaoVigente: '',
});

const abrirModalTransicaoDestino = (row: any, clsInfo: any, tipoAcao: 'CANCELAR' | 'DESFAZER') => {
  const sub = obterSubstatusReagendamentoRow(row);
  let origemLabel = '2. Reagendamento imediato';
  let opcoes: Array<{ destino: string; titulo: string; descricao: string }> = [];

  if (sub === 'FUTURO') {
    origemLabel = `${clsInfo.label} › 1. Reagendamento futuro`;
    opcoes = [
      { destino: 'PRINCIPAL', titulo: '1) Voltar para a Lista Principal', descricao: 'Remove a classificação e devolve o paciente à Lista Principal.' },
      { destino: 'SEM_SEGUIMENTO', titulo: '2) Ir para Sem seguimento cirúrgico', descricao: 'Move diretamente para a classificação Sem seguimento cirúrgico.' },
    ];
  } else if (sub === 'IMEDIATO') {
    origemLabel = `${clsInfo.label} › 2. Reagendamento imediato`;
    opcoes = [
      { destino: 'PRINCIPAL', titulo: '1) Voltar para a Lista Principal', descricao: 'Cancela a solicitação imediata, baixa o alerta e devolve à Lista Principal.' },
      { destino: 'FUTURO', titulo: '2) Voltar para 1. Reagendamento futuro', descricao: 'Cancela a solicitação imediata, baixa o alerta e retorna para Reagendamento futuro.' },
      { destino: 'SEM_SEGUIMENTO', titulo: '3) Ir para Sem seguimento cirúrgico', descricao: 'Cancela o alerta e move diretamente para a classificação Sem seguimento cirúrgico.' },
    ];
  } else {
    origemLabel = `${clsInfo.label} › 3. Reagendamento solicitado`;
    opcoes = [
      { destino: 'PRINCIPAL', titulo: '1) Voltar para a Lista Principal', descricao: 'Desfaz a classificação e devolve o paciente à Lista Principal.' },
      { destino: 'FUTURO', titulo: '2) Voltar para 1. Reagendamento futuro', descricao: 'Desfaz a solicitação e move o paciente para 1. Reagendamento futuro (sem alerta).' },
      { destino: 'IMEDIATO', titulo: '3) Voltar para 2. Reagendamento imediato', descricao: 'Desfaz o check e retorna para 2. Reagendamento imediato (volta a gerar alerta vermelho).' },
      { destino: 'SEM_SEGUIMENTO', titulo: '4) Ir para Sem seguimento cirúrgico', descricao: 'Desfaz o reagendamento e move diretamente para Sem seguimento cirúrgico.' },
    ];
  }

  modalTransicaoDestino.value = {
    aberto: true,
    tipoAcao,
    row,
    clsInfo,
    origemLabel,
    destinoSelecionado: opcoes[0]?.destino || '',
    opcoes,
    decisaoObservacaoVigente: '',
  };
};

const fecharModalTransicaoDestino = () => {
  modalTransicaoDestino.value.aberto = false;
};

const confirmarTransicaoDestino = async () => {
  const m = modalTransicaoDestino.value;
  if (!m.aberto || !m.row || !m.clsInfo || !m.destinoSelecionado) return;
  if (m.row.observacao_vigente && !m.decisaoObservacaoVigente) return;
  const encerrarObs = Boolean(m.row.observacao_vigente && m.decisaoObservacaoVigente === 'ENCERRAR');
  await executarTransicaoClassificacao(m.row, m.clsInfo.id, m.destinoSelecionado, undefined, encerrarObs);
  fecharModalTransicaoDestino();
};

// Modal de Confirmação para Executar, Ticar ou Desfazer Classificação
const modalConfirmacao = ref<{
  aberto: boolean;
  acaoTipo: 'CLASSIFICAR' | 'TICAR' | 'DESFAZER';
  tipoLabel: string;
  badgeClass: string;
  titulo: string;
  mensagem: string;
  textoBotaoConfirmar: string;
  variantBtn: 'primary' | 'danger' | 'success' | 'warning';
  row: any;
  codigoClassificacao?: string;
  clsInfo?: any;
  permitirEspecialidadeIndicada?: boolean;
  especialidadeIndicada?: string;
  requerConfirmacaoCheck?: boolean;
  confirmacaoCheckMarcada?: boolean;
  textoConfirmacaoCheck?: string;
  mudaDeTabela?: boolean;
  decisaoObservacaoVigente?: '' | 'MANTER' | 'ENCERRAR';
}>({
  aberto: false,
  acaoTipo: 'CLASSIFICAR',
  tipoLabel: '',
  badgeClass: '',
  titulo: '',
  mensagem: '',
  textoBotaoConfirmar: 'Confirmar',
  variantBtn: 'primary',
  row: null,
  permitirEspecialidadeIndicada: false,
  especialidadeIndicada: '',
  requerConfirmacaoCheck: false,
  confirmacaoCheckMarcada: false,
  textoConfirmacaoCheck: '',
  mudaDeTabela: false,
  decisaoObservacaoVigente: '',
});

const solicitarConfirmacaoClassificar = (row: any, opt: any) => {
  // Para Reagendar consulta EPO (T1.2), abre o modal de escolha:
  // especialidade cirúrgica opcional + 1. Reagendamento futuro (em cima) | 2. Reagendamento imediato (abaixo)
  if (opt.codigo === 'REAGENDAR_EPO') {
    modalReagendamento.value = {
      aberto: true,
      modo: 'LISTA_PRINCIPAL',
      row,
      codigoClassificacao: opt.codigo,
      label: opt.label,
      clsInfo: undefined,
      especialidadeIndicada: '',
      decisaoObservacaoVigente: '',
    };
    return;
  }

  const isPromocao = opt.codigo === 'REALIZADA_SEM_REGISTRO_AGHU';
  const isAgendarOuReagendarApa = opt.codigo === 'AGENDAR_APA' || opt.codigo === 'REAGENDAR_APA';
  const isProntoLec = opt.codigo === 'PACIENTE_PRONTO_LEC';
  const isComAlerta = ['REAGENDAR_EPO', 'AGENDAR_APA', 'REAGENDAR_APA'].includes(opt.codigo);
  const isAgend = ['REAGENDAR_EPO', 'AGENDAR_APA', 'REAGENDAR_APA'].includes(opt.codigo);
  const destinoTexto = isPromocao
    ? (abaAtiva.value === 'T1_2' ? 'enviado para a Lista Principal de Consulta EPO realizada' : 'enviado para a Lista Principal de APA realizada')
    : `movido para a classificação "${opt.label}" dentro de ${abaAtualInfo.value?.titulo}`;

  modalConfirmacao.value = {
    aberto: true,
    acaoTipo: 'CLASSIFICAR',
    tipoLabel: isProntoLec
      ? 'Confirmação — Sistema LEC'
      : (isComAlerta ? 'Solicitação com Alerta' : 'Execução de Classificação'),
    badgeClass: isProntoLec
      ? 'bg-emerald-100 text-emerald-900 border border-emerald-300'
      : (isComAlerta ? 'bg-amber-100 text-amber-900 border border-amber-300' : 'bg-indigo-100 text-indigo-800 border border-indigo-200'),
    titulo: `Confirmar classificação: ${opt.label}`,
    mensagem: isProntoLec
      ? `O paciente será movido para a classificação "${opt.label}" (sem pendência). Para concluir, confirme abaixo que o paciente já foi colocado neste status no Sistema LEC.`
      : `Confirma aplicar a classificação "${opt.label}" para este paciente? Ele será ${destinoTexto}${
          isComAlerta
            ? (isAgend ? ' e gerará um alerta de ação pendente até ser marcada como solicitada ou até a consulta ser efetivamente agendada no AGHU (novo evento).' : ' e gerará um alerta de ação pendente.')
            : '.'
        }`,
    textoBotaoConfirmar: isProntoLec ? 'Confirmar "Liberado para cirurgia" no LEC' : 'Confirmar Classificação',
    variantBtn: isProntoLec ? 'success' : 'primary',
    row,
    codigoClassificacao: opt.codigo,
    permitirEspecialidadeIndicada: isAgendarOuReagendarApa,
    especialidadeIndicada: '',
    requerConfirmacaoCheck: isProntoLec,
    confirmacaoCheckMarcada: false,
    textoConfirmacaoCheck: isProntoLec
      ? 'Confirmo que este paciente já foi colocado com o status "Liberado para cirurgia" no Sistema LEC.'
      : '',
    mudaDeTabela: isPromocao,
    decisaoObservacaoVigente: '',
  };
};

const solicitarConfirmacaoTicar = (row: any, clsInfo: any) => {
  const vaiMarcar = !clsInfo.acao_realizada;
  const isAgend = isAcaoAgendamentoConsulta(clsInfo);
  const isTriplo = isClassificacaoReagendamentoTriplo(clsInfo);
  const rot = obterRotulosSubdivisaoDupla(clsInfo?.classificacao || '');
  const termo = isAgend ? 'solicitado' : 'executada';

  modalConfirmacao.value = {
    aberto: true,
    acaoTipo: 'TICAR',
    tipoLabel: vaiMarcar ? 'Resposta / Cumprimento de Pendência' : `Desfazer ${rot.concluidaCurto}`,
    badgeClass: vaiMarcar ? 'bg-emerald-100 text-emerald-800 border border-emerald-200' : 'bg-rose-100 text-rose-800 border border-rose-200',
    titulo: vaiMarcar ? `Marcar "${clsInfo.label}" como ${termo}` : `Desfazer marcação de "${clsInfo.label}"`,
    mensagem: vaiMarcar
      ? (isTriplo
          ? `Confirma que a marcação de "${clsInfo.label}" foi solicitada? O alerta vermelho será baixado e o paciente passará para "3. Reagendamento solicitado" até que a nova consulta seja agendada no AGHU.`
          : (isAgend
              ? `Confirma que o agendamento de "${clsInfo.label}" foi solicitado? O alerta vermelho será baixado e o paciente passará para a subclassificação "${rot.concluida}" até que a nova consulta seja agendada no AGHU.`
              : `Confirma que a reclassificação de "${clsInfo.label}" foi executada? O alerta vermelho será baixado e o paciente passará para a subclassificação "${rot.concluida}".`))
      : `Confirma desfazer a marcação de "${clsInfo.label}"? O paciente retornará para a subclassificação "${rot.pendente}" e voltará a gerar alerta vermelho.`,
    textoBotaoConfirmar: vaiMarcar
      ? (isAgend ? 'Confirmar como Solicitado' : 'Confirmar como Executada')
      : `Sim, Desfazer e Voltar para ${rot.pendenteCurto}`,
    variantBtn: vaiMarcar ? 'success' : 'danger',
    row,
    clsInfo,
    mudaDeTabela: false,
    decisaoObservacaoVigente: '',
  };
};

const solicitarConfirmacaoDesfazer = (row: any, clsInfo: any, isPromocao = false) => {
  const isCancelamentoSolicitacaoPendente = Boolean(clsInfo?.requer_acao && !clsInfo?.acao_realizada);
  modalConfirmacao.value = {
    aberto: true,
    acaoTipo: 'DESFAZER',
    tipoLabel: isCancelamentoSolicitacaoPendente ? 'Cancelamento de Solicitação' : 'Desfazer Classificação',
    badgeClass: 'bg-rose-100 text-rose-800 border border-rose-200',
    titulo: isCancelamentoSolicitacaoPendente ? `Cancelar solicitação: "${clsInfo.label}"` : `Desfazer "${clsInfo.label}"`,
    mensagem: isPromocao
      ? `Confirma desfazer a classificação "${clsInfo.label}"? O paciente retornará imediatamente para a Lista Principal de ${abaAtiva.value === 'T2' ? 'Consulta EPO não realizada' : 'APA não realizada'} com seu status original do AGHU.`
      : (isCancelamentoSolicitacaoPendente
          ? `Confirma cancelar a solicitação pendente "${clsInfo.label}"? O alerta vermelho será removido e o paciente retornará imediatamente para a Lista Principal.`
          : `Confirma desfazer a classificação "${clsInfo.label}"? O paciente sairá desta classificação e retornará imediatamente para a Lista Principal.`),
    textoBotaoConfirmar: isCancelamentoSolicitacaoPendente ? 'Sim, Cancelar Solicitação' : 'Sim, Desfazer Classificação',
    variantBtn: 'danger',
    row,
    clsInfo,
    mudaDeTabela: isPromocao,
    decisaoObservacaoVigente: '',
  };
};

const fecharModalConfirmacao = () => {
  modalConfirmacao.value.aberto = false;
};

const confirmarAcaoModal = async () => {
  const m = modalConfirmacao.value;
  if (!m.aberto) return;
  if (m.requerConfirmacaoCheck && !m.confirmacaoCheckMarcada) return;
  const exigeDecisaoObs = Boolean(m.row?.observacao_vigente && !m.mudaDeTabela);
  if (exigeDecisaoObs && !m.decisaoObservacaoVigente) return;
  const encerrarObs = Boolean(exigeDecisaoObs && m.decisaoObservacaoVigente === 'ENCERRAR');
  if (m.acaoTipo === 'CLASSIFICAR' && m.row && m.codigoClassificacao) {
    await aplicarClassificacao(
      m.row,
      m.codigoClassificacao,
      undefined,
      m.permitirEspecialidadeIndicada ? (m.especialidadeIndicada || '') : undefined,
      encerrarObs
    );
  } else if (m.acaoTipo === 'TICAR' && m.row && m.clsInfo) {
    await alternarTicarAcao(m.row, m.clsInfo, encerrarObs);
  } else if (m.acaoTipo === 'DESFAZER' && m.row && m.clsInfo) {
    await desfazerClassificacao(m.row, m.clsInfo.id, encerrarObs);
  }
  fecharModalConfirmacao();
};

const obterNomePerfilAtivo = () => {
  return perfisStore.perfilAtivo?.nome || perfisStore.perfilAtivo?.id || 'ADMIN';
};

const aplicarClassificacao = async (
  row: any,
  codigoClassificacao: string,
  modoReagendamento?: 'FUTURO' | 'IMEDIATO',
  especialidadeIndicada?: string,
  encerrarObservacaoVigente = false
) => {
  processandoClassificacao.value = true;
  try {
    await api.post('/api/navegacao/classificar', {
      pac_codigo: row.pac_codigo,
      prontuario: row.prontuario,
      nome_paciente: row.nome_paciente,
      tabela_origem: abaAtiva.value,
      numero_consulta_ref: row.numero_consulta,
      data_consulta_ref: row.data_consulta,
      grade_sigla_ref: row.grade_sigla,
      grade_nome_ref: row.grade_nome,
      status_consulta_ref: row.status_original_aghu || row.status,
      classificacao: codigoClassificacao,
      modo_reagendamento: modoReagendamento || undefined,
      especialidade_indicada: (especialidadeIndicada || '').trim() || undefined,
      perfil_executor: obterNomePerfilAtivo(),
      encerrar_observacao_vigente: Boolean(encerrarObservacaoVigente),
    });
    toast.success(
      `Classificação aplicada ao prontuário #${row.prontuario}!${encerrarObservacaoVigente ? ' (Observação vigente encerrada.)' : ''}`
    );
    await carregarPaineis(true);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao aplicar classificação.');
  } finally {
    processandoClassificacao.value = false;
  }
};

const executarTransicaoClassificacao = async (
  row: any,
  classificacaoId: string,
  destino: string,
  especialidadeIndicada?: string,
  encerrarObservacaoVigente = false
) => {
  processandoClassificacao.value = true;
  try {
    await api.post('/api/navegacao/classificacao/transicao', {
      id: classificacaoId,
      destino,
      especialidade_indicada: (especialidadeIndicada || '').trim() || undefined,
      nome_paciente: row?.nome_paciente,
      perfil_executor: obterNomePerfilAtivo(),
      encerrar_observacao_vigente: Boolean(encerrarObservacaoVigente),
    });
    const labelsDest: Record<string, string> = {
      PRINCIPAL: 'Lista Principal',
      FUTURO: '1. Reagendamento futuro',
      IMEDIATO: '2. Reagendamento imediato',
      SEM_SEGUIMENTO: 'Sem seguimento cirúrgico',
    };
    toast.success(
      `Paciente #${row?.prontuario || ''} movido para ${labelsDest[destino] || destino}!${encerrarObservacaoVigente ? ' (Observação vigente encerrada.)' : ''}`
    );
    await carregarPaineis(true);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao executar transição da classificação.');
  } finally {
    processandoClassificacao.value = false;
  }
};

const alternarTicarAcao = async (row: any, clsInfo: any, encerrarObservacaoVigente = false) => {
  processandoClassificacao.value = true;
  try {
    const novoValor = !clsInfo.acao_realizada;
    await api.post('/api/navegacao/classificacao/ticar', {
      id: clsInfo.id,
      acao_realizada: novoValor,
      nome_paciente: row?.nome_paciente,
      perfil_executor: obterNomePerfilAtivo(),
      encerrar_observacao_vigente: Boolean(encerrarObservacaoVigente),
    });
    const termoToast = isAcaoAgendamentoConsulta(clsInfo) ? 'solicitado' : 'executada';
    toast.success(
      `${novoValor ? `Marcado como ${termoToast}!` : 'Marcação desfeita.'}${encerrarObservacaoVigente ? ' (Observação vigente encerrada.)' : ''}`
    );
    await carregarPaineis(true);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao atualizar status da ação.');
  } finally {
    processandoClassificacao.value = false;
  }
};

const desfazerClassificacao = async (row: any, classificacaoId: string, encerrarObservacaoVigente = false) => {
  processandoClassificacao.value = true;
  try {
    await api.delete(`/api/navegacao/classificacao/${encodeURIComponent(classificacaoId)}`, {
      params: {
        perfil_executor: obterNomePerfilAtivo(),
        nome_paciente: row?.nome_paciente,
        encerrar_observacao_vigente: Boolean(encerrarObservacaoVigente),
      }
    });
    toast.info(
      `Classificação desfeita. Paciente retornado ao status anterior.${encerrarObservacaoVigente ? ' (Observação vigente encerrada.)' : ''}`
    );
    await carregarPaineis(true);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao desfazer classificação.');
  } finally {
    processandoClassificacao.value = false;
  }
};

const examesMonitoradosAtivos = computed(() => {
  const out: Array<{ sigla: string; descricao: string; grupoId: string; grupoNome: string }> = [];
  const seen = new Set<string>();
  for (const grp of gruposExamesAtivos.value) {
    for (const ex of (grp.exames || [])) {
      const s = String(ex.sigla || '').trim().toUpperCase();
      if (s && !seen.has(s)) {
        seen.add(s);
        out.push({
          sigla: s,
          descricao: ex.descricao || s,
          grupoId: grp.id,
          grupoNome: grp.nome
        });
      }
    }
  }
  return out;
});

const gradesDisponiveisAbaAtual = computed(() => {
  return isAbaApa.value ? gradesApaAtivas.value : gradesEpoAtivas.value;
});

const toggleGradeFiltro = (sigla: string) => {
  const idx = gradesSelecionadasFiltro.value.indexOf(sigla);
  if (idx === -1) {
    gradesSelecionadasFiltro.value.push(sigla);
  } else {
    gradesSelecionadasFiltro.value.splice(idx, 1);
  }
};

const selecionarAbaTabela = (id: AbaTabelaId) => {
  abaAtiva.value = id;
  subtabelaAtiva.value = 'PRINCIPAL';
  substatusAcaoAtiva.value = 'PENDENTES';
  gradesSelecionadasFiltro.value = [];
  filtroStatusConsulta.value = '';
  paginaAtual.value = 1;
};

const limparFiltrosTabela = () => {
  filtroProntuario.value = '';
  filtroDataDe.value = '';
  filtroDataAte.value = '';
  filtroStatusConsulta.value = '';
  filtroApenasComObservacaoVigente.value = false;
  filtroApenasSemObservacaoVigente.value = false;
  gradesSelecionadasFiltro.value = [];
  filtroGrupoExame22.value = '';
  filtroSituacaoExames22.value = '';
  filtroSituacaoConsultaPreop22.value = '';
  filtroGradeConsultaPreop22.value = '';
  filtroCirurgiaPosApa4.value = '';
  paginaAtual.value = 1;
};

// =========================================================================
// Card Modal do Paciente: Observação Vigente + Linha do Tempo Única
// =========================================================================
const modalPaciente = ref<{
  aberto: boolean;
  carregando: boolean;
  salvandoObs: boolean;
  encerrandoObs: boolean;
  row: any;
  tabelaOrigem: AbaTabelaId;
  tabelaTitulo: string;
  localAtualTexto: string;
  novaObservacaoTexto: string;
  filtroTipoTimeline: 'TODOS' | 'OBSERVACAO' | 'CLASSIFICACAO_MANUAL' | 'EVENTO_AGHU';
  observacaoVigente: any | null;
  observacoes: any[];
  timeline: any[];
}>({
  aberto: false,
  carregando: false,
  salvandoObs: false,
  encerrandoObs: false,
  row: null,
  tabelaOrigem: 'T1_1',
  tabelaTitulo: '',
  localAtualTexto: '',
  novaObservacaoTexto: '',
  filtroTipoTimeline: 'TODOS',
  observacaoVigente: null,
  observacoes: [],
  timeline: [],
});

const contagemTimelineModal = computed(() => {
  const tl = modalPaciente.value.timeline || [];
  return {
    obs: tl.filter((e: any) => e.tipo_evento === 'OBSERVACAO').length,
    cls: tl.filter((e: any) => e.tipo_evento === 'CLASSIFICACAO_MANUAL').length,
    aghu: tl.filter((e: any) => e.tipo_evento === 'EVENTO_AGHU').length,
  };
});

const timelineFiltradaModal = computed(() => {
  const f = modalPaciente.value.filtroTipoTimeline;
  if (f === 'TODOS') return modalPaciente.value.timeline;
  return modalPaciente.value.timeline.filter((e: any) => e.tipo_evento === f);
});

const carregarTimelinePacienteModal = async () => {
  const r = modalPaciente.value.row;
  if (!r?.pac_codigo) return;
  modalPaciente.value.carregando = true;
  try {
    const { data } = await api.get(`/api/navegacao/paciente/${r.pac_codigo}/timeline`, {
      params: { prontuario: r.prontuario || '' }
    });
    modalPaciente.value.observacaoVigente = data.observacao_vigente || null;
    modalPaciente.value.observacoes = data.observacoes || [];
    modalPaciente.value.timeline = data.timeline || [];
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao carregar linha do tempo do paciente.');
  } finally {
    modalPaciente.value.carregando = false;
  }
};

const abrirCardPaciente = async (row: any) => {
  const tabTitulo = abaAtualInfo.value?.titulo || abaAtiva.value;
  let localTxt = tabTitulo;
  if (abaPossuiClassificacoes.value) {
    if (!row.classificacao_info) {
      localTxt = `${tabTitulo} › Lista Principal`;
    } else {
      const clsLbl = row.classificacao_info.label || row.subtabela;
      if (isClassificacaoReagendamentoTriplo(row.classificacao_info)) {
        const st = obterSubstatusReagendamentoRow(row);
        const subLbl = st === 'FUTURO' ? '1. Reagendamento futuro' : (st === 'SOLICITADO' ? '3. Reagendamento solicitado' : '2. Reagendamento imediato');
        localTxt = `${tabTitulo} › ${clsLbl} › ${subLbl}`;
      } else if (row.classificacao_info.requer_acao) {
        const rot = obterRotulosSubdivisaoDupla(row.classificacao_info.classificacao || '');
        localTxt = `${tabTitulo} › ${clsLbl} › ${row.classificacao_info.acao_realizada ? rot.concluida : rot.pendente}`;
      } else {
        localTxt = `${tabTitulo} › ${clsLbl}`;
      }
    }
  }
  modalPaciente.value = {
    aberto: true,
    carregando: true,
    salvandoObs: false,
    encerrandoObs: false,
    row,
    tabelaOrigem: abaAtiva.value,
    tabelaTitulo: tabTitulo,
    localAtualTexto: localTxt,
    novaObservacaoTexto: '',
    filtroTipoTimeline: 'TODOS',
    observacaoVigente: row.observacao_vigente || null,
    observacoes: [],
    timeline: [],
  };
  await carregarTimelinePacienteModal();
};

const fecharCardPaciente = () => {
  modalPaciente.value.aberto = false;
};

const salvarNovaObservacao = async () => {
  const m = modalPaciente.value;
  const txt = m.novaObservacaoTexto.trim();
  if (!m.row || !txt) return;
  m.salvandoObs = true;
  try {
    await api.post('/api/navegacao/observacoes', {
      pac_codigo: m.row.pac_codigo,
      prontuario: m.row.prontuario,
      nome_paciente: m.row.nome_paciente,
      tabela_origem: m.tabelaOrigem,
      numero_consulta_ref: m.row.numero_consulta,
      data_consulta_ref: m.row.data_consulta,
      texto: txt,
      perfil_executor: obterNomePerfilAtivo(),
    });
    m.novaObservacaoTexto = '';
    toast.success(`Observação vigente salva para o prontuário #${m.row.prontuario}!`);
    await Promise.all([carregarTimelinePacienteModal(), carregarPaineis(true)]);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao salvar observação.');
  } finally {
    m.salvandoObs = false;
  }
};

const encerrarObservacaoVigenteModal = async (obsId: string) => {
  if (!obsId) return;
  modalPaciente.value.encerrandoObs = true;
  try {
    await api.post(`/api/navegacao/observacoes/${encodeURIComponent(obsId)}/encerrar`);
    toast.info('Vigência da observação encerrada. O registro permanece na linha do tempo.');
    await Promise.all([carregarTimelinePacienteModal(), carregarPaineis(true)]);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao encerrar vigência da observação.');
  } finally {
    modalPaciente.value.encerrandoObs = false;
  }
};

const irParaTabelaComProntuario = (id: AbaTabelaId, prontuario: string, subtabela = 'PRINCIPAL', substatusAcao: SubstatusAcaoTipo = 'PENDENTES') => {
  limparFiltrosTabela();
  abaAtiva.value = id;
  subtabelaAtiva.value = subtabela || 'PRINCIPAL';
  substatusAcaoAtiva.value = substatusAcao || 'PENDENTES';
  filtroProntuario.value = prontuario;
};

// Busca Global em todas as 6 tabelas
const resultadosBuscaGlobal = computed(() => {
  const q = buscaGlobalProntuario.value.trim().toLowerCase();
  if (q.length < 2) return [];

  const mapPac = new Map<string, any>();
  const fontes = [
    { abaId: 'T1_1' as const, tabelaTitulo: 'Consulta EPO agendada', badgeClass: 'bg-indigo-50 border-indigo-200 text-indigo-900', lista: tabela11EpoAgendada.value },
    { abaId: 'T1_2' as const, tabelaTitulo: 'Consulta EPO não realizada', badgeClass: 'bg-rose-50 border-rose-200 text-rose-900', lista: tabela12EpoNaoRealizada.value },
    { abaId: 'T2' as const, tabelaTitulo: 'Consulta EPO realizada', badgeClass: 'bg-teal-50 border-teal-200 text-teal-900', lista: tabela2EpoRealizada.value },
    { abaId: 'T3_1' as const, tabelaTitulo: 'APA agendada', badgeClass: 'bg-amber-50 border-amber-200 text-amber-900', lista: tabela31ApaAgendada.value },
    { abaId: 'T3_2' as const, tabelaTitulo: 'APA não realizada', badgeClass: 'bg-orange-50 border-orange-200 text-orange-900', lista: tabela32ApaNaoRealizada.value },
    { abaId: 'T4' as const, tabelaTitulo: 'APA realizada', badgeClass: 'bg-emerald-50 border-emerald-200 text-emerald-900', lista: tabela4ApaRealizada.value },
  ];

  for (const f of fontes) {
    for (const row of f.lista) {
      if (String(row.prontuario).toLowerCase().includes(q) || (row.nome_paciente || '').toLowerCase().includes(q)) {
        let entry = mapPac.get(row.prontuario);
        if (!entry) {
          entry = {
            prontuario: row.prontuario,
            nome_paciente: row.nome_paciente,
            possui_nome_social: row.possui_nome_social,
            dt_nascimento: row.dt_nascimento,
            ocorrencias: []
          };
          mapPac.set(row.prontuario, entry);
        }
        const isTriploRow = (row.subtabela || '') === 'REAGENDAR_EPO';
        const subReagRow = isTriploRow ? obterSubstatusReagendamentoRow(row) : null;
        entry.ocorrencias.push({
          abaId: f.abaId,
          tabelaTitulo: f.tabelaTitulo,
          badgeClass: f.badgeClass,
          grade_sigla: row.grade_sigla,
          data_consulta: row.data_consulta,
          status: row.status_detalhe || row.status,
          fora_janela_aghu: Boolean(row.fora_janela_aghu),
          subtabela: row.subtabela || 'PRINCIPAL',
          subtabelaLabel: row.classificacao_info?.label || '',
          substatusAcao: isTriploRow
            ? (subReagRow === 'FUTURO' ? ('FUTURO' as const) : (subReagRow === 'SOLICITADO' ? ('SOLICITADAS' as const) : ('PENDENTES' as const)))
            : (row.classificacao_info?.acao_realizada ? ('SOLICITADAS' as const) : ('PENDENTES' as const)),
          substatusLabel: isTriploRow
            ? (subReagRow === 'FUTURO' ? '1. Reagendamento futuro' : (subReagRow === 'SOLICITADO' ? '3. Reagendamento solicitado' : '2. Reagendamento imediato'))
            : (row.classificacao_info?.requer_acao
                ? (row.classificacao_info?.acao_realizada
                    ? obterRotulosSubdivisaoDupla(row.subtabela || '').concluida
                    : obterRotulosSubdivisaoDupla(row.subtabela || '').pendente)
                : '')
        });
      }
    }
  }

  return Array.from(mapPac.values()).slice(0, 30);
});

const listaBaseAbaAtiva = computed(() => {
  switch (abaAtiva.value) {
    case 'T1_1': return tabela11EpoAgendada.value;
    case 'T1_2': return tabela12EpoNaoRealizada.value;
    case 'T2':   return tabela2EpoRealizada.value;
    case 'T3_1': return tabela31ApaAgendada.value;
    case 'T3_2': return tabela32ApaNaoRealizada.value;
    case 'T4':   return tabela4ApaRealizada.value;
    default:     return [];
  }
});

const aplicarFiltrosDaTela = (
  row: any,
  abaId: AbaTabelaId,
  filtroSubtabela?: { subtabela: string; substatusAcao?: SubstatusAcaoTipo }
) => {
  // 0. Filtro de Lista Principal vs Subtabela nas Tabelas 1.2, 2, 3.2 e 4
  if (filtroSubtabela) {
    const subRow = row.subtabela || 'PRINCIPAL';
    if (subRow !== filtroSubtabela.subtabela) return false;
    // 0.1. Subdivisão dentro das subtabelas que possuem ação
    if (filtroSubtabela.substatusAcao) {
      if (filtroSubtabela.subtabela === 'REAGENDAR_EPO') {
        const stReag = obterSubstatusReagendamentoRow(row);
        if (filtroSubtabela.substatusAcao === 'FUTURO' && stReag !== 'FUTURO') return false;
        if (filtroSubtabela.substatusAcao === 'PENDENTES' && stReag !== 'IMEDIATO') return false;
        if (filtroSubtabela.substatusAcao === 'SOLICITADAS' && stReag !== 'SOLICITADO') return false;
      } else {
        const isSolicitada = Boolean(row.classificacao_info?.acao_realizada);
        if (filtroSubtabela.substatusAcao === 'PENDENTES' && isSolicitada) return false;
        if (filtroSubtabela.substatusAcao === 'SOLICITADAS' && !isSolicitada) return false;
      }
    }
  }

  // 1. Prontuário ou Nome
  if (filtroProntuario.value.trim()) {
    const q = filtroProntuario.value.trim().toLowerCase();
    const matchCod = String(row.prontuario).toLowerCase().includes(q);
    const matchNome = (row.nome_paciente || '').toLowerCase().includes(q);
    if (!matchCod && !matchNome) return false;
  }

  // 2. Grade(s) selecionada(s)
  if (gradesSelecionadasFiltro.value.length > 0) {
    if (!gradesSelecionadasFiltro.value.includes(row.grade_sigla)) return false;
  }

  // 3. Intervalo de Data da Consulta
  if (filtroDataDe.value || filtroDataAte.value) {
    const dtOnly = (row.data_consulta || '').split(' ')[0];
    if (!dtOnly) return false;
    if (filtroDataDe.value && dtOnly < filtroDataDe.value) return false;
    if (filtroDataAte.value && dtOnly > filtroDataAte.value) return false;
  }

  // 4. Status da Consulta (T1_2, T2, T3_2 e T4)
  if (filtroStatusConsulta.value) {
    if (abaId === 'T2' || abaId === 'T4') {
      if (filtroStatusConsulta.value === 'Realizado (sem registro no AGHU)') {
        if (!row.promovido_sem_registro) return false;
      } else if (filtroStatusConsulta.value === 'Realizado') {
        if (row.promovido_sem_registro) return false;
      }
    } else {
      if (String(row.status || '').toLowerCase() !== filtroStatusConsulta.value.toLowerCase()) return false;
    }
  }

  // 4.1. Filtro de Observação Vigente (aplicável em qualquer painel/classificação/subclassificação)
  if (filtroApenasComObservacaoVigente.value && !row.observacao_vigente) {
    return false;
  }
  if (filtroApenasSemObservacaoVigente.value && row.observacao_vigente) {
    return false;
  }

  // 5. Filtros de Exames Pré-Op e Consultas Pré-Op (Tabelas 2 e 4)
  if (abaId === 'T2' || abaId === 'T4') {
    const exames: any[] = row.exames_solicitados || [];
    const preops: any[] = row.consultas_preop || [];

    if (filtroGrupoExame22.value) {
      if (filtroGrupoExame22.value.startsWith('EXAME:')) {
        const siglaExAlvo = filtroGrupoExame22.value.replace('EXAME:', '');
        if (!exames.some(e => e.sigla === siglaExAlvo)) return false;
      } else {
        if (!exames.some(e => e.grupo_id === filtroGrupoExame22.value)) return false;
      }
    }

    if (filtroSituacaoExames22.value) {
      if (filtroSituacaoExames22.value === 'COM_EXAMES' && exames.length === 0) return false;
      if (filtroSituacaoExames22.value === 'SEM_EXAMES' && exames.length > 0) return false;
      if (filtroSituacaoExames22.value === 'TODOS_LIBERADOS') {
        if (exames.length === 0 || !exames.every(e => e.status_categoria === 'LIBERADO')) return false;
      }
      if (filtroSituacaoExames22.value === 'COM_PENDENTES') {
        if (!exames.some(e => e.status_categoria !== 'LIBERADO')) return false;
      }
    }

    if (filtroGradeConsultaPreop22.value || filtroSituacaoConsultaPreop22.value) {
      const sigAlvo = filtroGradeConsultaPreop22.value;
      const sitAlvo = filtroSituacaoConsultaPreop22.value;
      const preopsAlvo = sigAlvo ? preops.filter(p => p.sigla === sigAlvo) : preops;

      if (sigAlvo && !sitAlvo) {
        if (preopsAlvo.length === 0) return false;
      }

      if (sitAlvo) {
        if (sitAlvo === 'COM_CONSULTA' && preopsAlvo.length === 0) return false;
        if (sitAlvo === 'SEM_CONSULTA' && preopsAlvo.length > 0) return false;
        if (sitAlvo === 'REALIZADA' && !preopsAlvo.some(p => p.status === 'Realizado')) return false;
        if (sitAlvo === 'AGENDADA' && !preopsAlvo.some(p => p.status === 'Agendado')) return false;
        if (sitAlvo === 'NAO_REALIZADA' && !preopsAlvo.some(p => String(p.status || '').toLowerCase() === 'agendado (data passada)' || p.status.includes('Falta'))) return false;
        if (sitAlvo === 'AGENDADA_PASSADA' && !preopsAlvo.some(p => String(p.status || '').toLowerCase() === 'agendado (data passada)')) return false;
        if (sitAlvo === 'FALTOSA' && !preopsAlvo.some(p => p.status.includes('Falta'))) return false;
      }
    }
  }

  // 6. Filtro exclusivo da Tabela 4 (Cirurgia pós-APA no AGHU)
  if (abaId === 'T4' && filtroCirurgiaPosApa4.value) {
    const cirurgias: any[] = row.cirurgias_pos_apa || [];
    if (filtroCirurgiaPosApa4.value === 'COM_CIRURGIA') {
      if (cirurgias.length === 0) return false;
    } else if (filtroCirurgiaPosApa4.value === 'SEM_CIRURGIA') {
      if (cirurgias.length > 0) return false;
    } else {
      if (!cirurgias.some(c => c.situacao_codigo === filtroCirurgiaPosApa4.value)) return false;
    }
  }

  return true;
};

const ordenarLinhasSubtabela = (rows: any[], subtabela: string, substatusAcao?: SubstatusAcaoTipo) => {
  if (!['REAGENDAR_EPO', 'AGENDAR_APA', 'REAGENDAR_APA'].includes(subtabela) || !substatusAcao) {
    return rows;
  }
  const copia = [...rows];
  if (substatusAcao === 'FUTURO') {
    // 1. Reagendamento futuro: ordenada pela data da consulta EPO/APA (da mais antiga para a mais recente)
    return copia.sort((a, b) => String(a.data_consulta || '9999').localeCompare(String(b.data_consulta || '9999')));
  }
  if (substatusAcao === 'PENDENTES') {
    // Ações pendentes (Reagendamento imediato / Agendamento imediato): ordenada pela data da solicitação imediata (da mais antiga para a mais recente)
    return copia.sort((a, b) => {
      const da = String(a.classificacao_info?.data_reagendamento_pendente || a.classificacao_info?.data_classificacao || '9999');
      const db = String(b.classificacao_info?.data_reagendamento_pendente || b.classificacao_info?.data_classificacao || '9999');
      return da.localeCompare(db);
    });
  }
  // Ações solicitadas (Reagendamento solicitado / Agendamento solicitado): ordenada pela data do check (da mais antiga para a mais recente)
  return copia.sort((a, b) => {
    const da = String(a.classificacao_info?.data_acao || '9999');
    const db = String(b.classificacao_info?.data_acao || '9999');
    return da.localeCompare(db);
  });
};

const ordenacaoAtualTexto = computed(() => {
  if (
    abaPossuiClassificacoes.value &&
    subtabelaPossuiSubdivisao.value &&
    ['REAGENDAR_EPO', 'AGENDAR_APA', 'REAGENDAR_APA'].includes(subtabelaAtiva.value)
  ) {
    if (substatusAcaoAtiva.value === 'PENDENTES') {
      return 'Data da solicitação imediata (mais antiga ➔ mais recente)';
    }
    if (substatusAcaoAtiva.value === 'SOLICITADAS') {
      return 'Data do check / marcação como solicitado (mais antiga ➔ mais recente)';
    }
  }
  return abaAtualInfo.value?.ordenacaoTexto || '';
});

const linhasFiltradas = computed(() => {
  const filtradas = listaBaseAbaAtiva.value.filter(row =>
    aplicarFiltrosDaTela(
      row,
      abaAtiva.value,
      abaPossuiClassificacoes.value
        ? {
            subtabela: subtabelaAtiva.value,
            substatusAcao: subtabelaPossuiSubdivisao.value ? substatusAcaoAtiva.value : undefined
          }
        : undefined
    )
  );
  if (abaPossuiClassificacoes.value && subtabelaPossuiSubdivisao.value) {
    return ordenarLinhasSubtabela(filtradas, subtabelaAtiva.value, substatusAcaoAtiva.value);
  }
  return filtradas;
});

const linhasPaginadas = computed(() => {
  const inicio = (paginaAtual.value - 1) * itensPorPagina.value;
  return linhasFiltradas.value.slice(inicio, inicio + itensPorPagina.value);
});

watch([
  subtabelaAtiva,
  substatusAcaoAtiva,
  filtroProntuario,
  filtroDataDe,
  filtroDataAte,
  filtroStatusConsulta,
  filtroApenasComObservacaoVigente,
  filtroApenasSemObservacaoVigente,
  gradesSelecionadasFiltro,
  filtroGrupoExame22,
  filtroSituacaoExames22,
  filtroSituacaoConsultaPreop22,
  filtroGradeConsultaPreop22,
  filtroCirurgiaPosApa4,
  itensPorPagina
], () => {
  paginaAtual.value = 1;
}, { deep: true });

const contarExamesLiberados = (exames: any[]) => {
  return (exames || []).filter(e => e.status_categoria === 'LIBERADO').length;
};

const toggleRecolherExames = (prontuario: string) => {
  examesRecolhidos.value[prontuario] = !examesRecolhidos.value[prontuario];
};

const obterExamesVisiveis = (row: any) => {
  const list = row.exames_solicitados || [];
  if (examesRecolhidos.value[row.prontuario] && list.length > 6) {
    return list.slice(0, 6);
  }
  return list;
};

const getStatusConsultaBadgeClass = (status: string) => {
  switch (status) {
    case 'Realizado':
      return 'px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200';
    case 'Agendado':
      return 'px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-blue-100 text-blue-800 border border-blue-200';
    case 'Agendado (data passada)':
    case 'Agendado (Data Passada)':
      return 'px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-purple-100 text-purple-900 border border-purple-300';
    case 'Falta do paciente':
      return 'px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-rose-100 text-rose-800 border border-rose-200';
    case 'Falta do profissional':
      return 'px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-orange-100 text-orange-800 border border-orange-200';
    default:
      return 'px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-gray-100 text-gray-800';
  }
};

const getCardExameClass = (cor: string) => {
  switch (cor) {
    case 'verde':
      return 'bg-emerald-50/90 border-emerald-200 text-emerald-950';
    case 'azul':
      return 'bg-blue-50/90 border-blue-200 text-blue-950';
    case 'amarelo':
      return 'bg-amber-50/90 border-amber-200 text-amber-950';
    default:
      return 'bg-gray-50 border-gray-200 text-gray-800';
  }
};

const getCardConsultaPreopClass = (status: string) => {
  switch (status) {
    case 'Realizado':
      return 'bg-emerald-50/90 border-emerald-200 text-emerald-950';
    case 'Agendado':
      return 'bg-blue-50/90 border-blue-200 text-blue-950';
    case 'Agendado (data passada)':
    case 'Agendado (Data Passada)':
      return 'bg-purple-50/90 border-purple-300 text-purple-950';
    case 'Falta do paciente':
    case 'Falta do profissional':
      return 'bg-rose-50/90 border-rose-200 text-rose-950';
    default:
      return 'bg-gray-50 border-gray-200 text-gray-800';
  }
};

const getCardCirurgiaClass = (cor: string) => {
  switch (cor) {
    case 'verde':
      return 'bg-emerald-50/90 border-emerald-300 text-emerald-950';
    case 'azul':
      return 'bg-blue-50/90 border-blue-300 text-blue-950';
    case 'amarelo':
      return 'bg-amber-50/90 border-amber-300 text-amber-950';
    case 'roxo':
      return 'bg-purple-50/90 border-purple-300 text-purple-950';
    case 'teal':
      return 'bg-teal-50/90 border-teal-300 text-teal-950';
    case 'vermelho':
      return 'bg-rose-50/90 border-rose-300 text-rose-950';
    default:
      return 'bg-gray-50 border-gray-200 text-gray-800';
  }
};

const LIMITE_INICIAL_OCORRENCIAS_CARD = 3;
const ocorrenciasVisiveisLimite = ref<Record<string, number>>({});

const chaveCardExame = (row: any, ex: any) => `ex:${row?.prontuario || ''}:${ex?.sigla || ''}`;
const chaveCardConsultaPreop = (row: any, cp: any) => `cp:${row?.prontuario || ''}:${cp?.sigla || ''}`;
const chaveCardCirurgia = (row: any, crg: any) =>
  `crg:${row?.prontuario || ''}:${crg?.procedimento_id ?? crg?.procedimento_nome ?? crg?.crg_seq ?? ''}`;

const obterOcorrenciasCard = (item: any): any[] => {
  if (Array.isArray(item?.ocorrencias) && item.ocorrencias.length > 0) {
    return item.ocorrencias;
  }
  return item ? [item] : [];
};

const obterLimiteOcorrenciasCard = (chave: string): number => {
  return ocorrenciasVisiveisLimite.value[chave] || LIMITE_INICIAL_OCORRENCIAS_CARD;
};

const obterOcorrenciasVisiveisCard = (chave: string, item: any): any[] => {
  const todas = obterOcorrenciasCard(item);
  const limite = obterLimiteOcorrenciasCard(chave);
  if (todas.length <= limite) return todas;
  return todas.slice(todas.length - limite);
};

const obterRestantesOcorrenciasCard = (chave: string, item: any): number => {
  const todas = obterOcorrenciasCard(item);
  const limite = obterLimiteOcorrenciasCard(chave);
  return Math.max(0, todas.length - limite);
};

const verMaisOcorrenciasCard = (chave: string) => {
  const atual = obterLimiteOcorrenciasCard(chave);
  ocorrenciasVisiveisLimite.value = {
    ...ocorrenciasVisiveisLimite.value,
    [chave]: atual + 3,
  };
};

const recolherOcorrenciasCard = (chave: string) => {
  const novo = { ...ocorrenciasVisiveisLimite.value };
  delete novo[chave];
  ocorrenciasVisiveisLimite.value = novo;
};

const formatarTextoVerAnteriores = (restantes: number): string => {
  const lote = Math.min(3, restantes);
  return lote === 1 ? 'Ver +1 anterior' : `Ver +${lote} anteriores`;
};

const temDivergenciaStatusVisivelCard = (chave: string, item: any): boolean => {
  const ocs = obterOcorrenciasVisiveisCard(chave, item);
  if (ocs.length <= 1) return false;
  const distintos = new Set(
    ocs.map((o: any) => String(o?.status || '').trim().toUpperCase())
  );
  return distintos.size > 1;
};

const contarTotalRegistrosCirurgiasPosApa = (cirurgias: any[]): number => {
  if (!Array.isArray(cirurgias)) return 0;
  return cirurgias.reduce((acc, c) => acc + obterOcorrenciasCard(c).length, 0);
};

const formatarData = (dataStr?: string) => {
  if (!dataStr) return '—';
  const s = String(dataStr).trim().split(' ')[0].split('T')[0];
  const parts = s.split('-');
  if (parts.length === 3) {
    return `${parts[2]}/${parts[1]}/${parts[0]}`;
  }
  return dataStr;
};

const formatarHora = (dataStr?: string) => {
  if (!dataStr) return '';
  const parts = String(dataStr).trim().replace('T', ' ').split(' ');
  return parts[1] ? parts[1].substring(0, 5) : '';
};

const formatarDataHora = (dataStr?: string) => {
  if (!dataStr) return '—';
  const parts = String(dataStr).trim().replace('T', ' ').split(' ');
  const d = formatarData(parts[0]);
  const h = parts[1] ? parts[1].substring(0, 5) : '';
  return h ? `${d} ${h}` : d;
};

const carregarPaineis = async (forceRefresh = false) => {
  loading.value = true;
  try {
    const { data } = await api.get('/api/navegacao/paineis', {
      params: {
        janela_meses: janelaMeses.value,
        refresh: forceRefresh
      }
    });
    atualizadoEm.value = data.atualizado_em || '';
    if (data.config) {
      config.value = data.config;
    }
    tabela11EpoAgendada.value = data.tabela_1_1_epo_agendada || [];
    tabela12EpoNaoRealizada.value = data.tabela_1_2_epo_nao_realizada || [];
    tabela2EpoRealizada.value = data.tabela_2_epo_realizada || [];
    tabela31ApaAgendada.value = data.tabela_3_1_apa_agendada || [];
    tabela32ApaNaoRealizada.value = data.tabela_3_2_apa_nao_realizada || [];
    tabela4ApaRealizada.value = data.tabela_4_apa_realizada || [];
    window.dispatchEvent(new CustomEvent('navegacao-alertas-updated'));
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao carregar painéis da Jornada Pré-operatória do AGHU.');
  } finally {
    loading.value = false;
  }
};

// =========================================================================
// Exportação para Excel (.xlsx) com Abas por Subtabela e Mesclagem Multi-linhas
// =========================================================================
const obterIntervaloDataDadosExportacao = () => {
  const agora = new Date();
  const dtInicioJanela = new Date(agora.getFullYear(), agora.getMonth() - janelaMeses.value, agora.getDate());
  const pad2 = (n: number) => String(n).padStart(2, '0');
  const fmtDate = (d: Date) => `${pad2(d.getDate())}/${pad2(d.getMonth() + 1)}/${d.getFullYear()}`;
  const janelaTxt = `Últimos ${janelaMeses.value} meses (a partir de ${fmtDate(dtInicioJanela)})`;

  if (filtroDataDe.value || filtroDataAte.value) {
    const deTxt = filtroDataDe.value ? formatarData(filtroDataDe.value) : 'início da janela';
    const ateTxt = filtroDataAte.value ? formatarData(filtroDataAte.value) : 'data final';
    return `De ${deTxt} até ${ateTxt} [Janela AGHU: ${janelaTxt}]`;
  }
  return janelaTxt;
};

const obterResumoFiltrosAplicadosExportacao = (abaId: AbaTabelaId) => {
  const isApa = abaId === 'T3_1' || abaId === 'T3_2' || abaId === 'T4';
  const labelConsulta = isApa ? 'APA' : 'Consulta EPO';
  const partes: string[] = [];

  if (filtroProntuario.value.trim()) {
    partes.push(`Prontuário/Nome="${filtroProntuario.value.trim()}"`);
  }

  if (filtroDataDe.value || filtroDataAte.value) {
    const deTxt = filtroDataDe.value ? formatarData(filtroDataDe.value) : 'início';
    const ateTxt = filtroDataAte.value ? formatarData(filtroDataAte.value) : 'atual';
    partes.push(`Data da ${labelConsulta}=${deTxt} a ${ateTxt}`);
  }

  if (filtroStatusConsulta.value) {
    partes.push(`Status da ${labelConsulta}="${filtroStatusConsulta.value}"`);
  }

  if (filtroApenasComObservacaoVigente.value) {
    partes.push('Observação vigente="Com observação vigente"');
  } else if (filtroApenasSemObservacaoVigente.value) {
    partes.push('Observação vigente="Sem observação vigente"');
  }

  if (gradesSelecionadasFiltro.value.length > 0) {
    partes.push(`Especialidade(s) ${isApa ? 'APA' : 'EPO'}=[${gradesSelecionadasFiltro.value.join(', ')}]`);
  }

  if (abaId === 'T2' || abaId === 'T4') {
    if (filtroGrupoExame22.value) {
      if (filtroGrupoExame22.value.startsWith('EXAME:')) {
        const sigEx = filtroGrupoExame22.value.replace('EXAME:', '');
        const exObj = examesMonitoradosAtivos.value.find(e => e.sigla === sigEx);
        partes.push(`Exame Solicitado="${exObj ? `${exObj.sigla} — ${exObj.descricao}` : sigEx}"`);
      } else {
        const grpObj = gruposExamesAtivos.value.find((g: any) => g.id === filtroGrupoExame22.value);
        partes.push(`Grupo de Exames="${grpObj ? grpObj.nome : filtroGrupoExame22.value}"`);
      }
    }

    if (filtroSituacaoExames22.value) {
      const mapSitEx: Record<string, string> = {
        COM_EXAMES: 'Com pelo menos 1 exame solicitado',
        TODOS_LIBERADOS: 'Todos os exames solicitados Liberados',
        COM_PENDENTES: 'Com exame pendente / em execução',
        SEM_EXAMES: 'Sem exames pré-op solicitados',
      };
      partes.push(`Situação dos Exames Pré-Op="${mapSitEx[filtroSituacaoExames22.value] || filtroSituacaoExames22.value}"`);
    }

    if (filtroSituacaoConsultaPreop22.value) {
      const mapSitCp: Record<string, string> = {
        COM_CONSULTA: 'Com alguma consulta pré-op agendada/realizada',
        REALIZADA: 'Com consulta pré-op Realizada',
        AGENDADA: 'Com consulta pré-op Agendada (Hoje / Futuro)',
        NAO_REALIZADA: 'Com consulta pré-op Não Realizada (Data passada ou Faltosa)',
        AGENDADA_PASSADA: 'Com consulta pré-op Agendado (data passada)',
        FALTOSA: 'Com consulta pré-op Faltosa (Paciente / Profissional)',
        SEM_CONSULTA: 'Sem consulta pré-op registrada',
      };
      partes.push(`Situação das Consultas Pré-Op="${mapSitCp[filtroSituacaoConsultaPreop22.value] || filtroSituacaoConsultaPreop22.value}"`);
    }

    if (filtroGradeConsultaPreop22.value) {
      const gpObj = gradesPreopAtivas.value.find((g: any) => g.sigla === filtroGradeConsultaPreop22.value);
      partes.push(`Consulta Pré-Op="${gpObj ? `${gpObj.sigla} — ${gpObj.nome}` : filtroGradeConsultaPreop22.value}"`);
    }
  }

  if (abaId === 'T4' && filtroCirurgiaPosApa4.value) {
    const mapCirg: Record<string, string> = {
      COM_CIRURGIA: 'Sim — Com cirurgia registrada (qualquer status)',
      SEM_CIRURGIA: 'Não — Sem cirurgia registrada a partir da APA',
      RZDA: 'Sim — Realizada',
      AGND: 'Sim — Agendada',
      AGND_PASSADA: 'Sim — Agendada (data passada)',
      PREP: 'Sim — Em Preparo',
      CHAM: 'Sim — Chamada',
      TRAN: 'Sim — Em Transoperatório',
      CANC: 'Sim — Cancelada',
    };
    partes.push(`Cirurgia pós-APA (AGHU)="${mapCirg[filtroCirurgiaPosApa4.value] || filtroCirurgiaPosApa4.value}"`);
  }

  return partes.length > 0 ? partes.join(' ; ') : 'Nenhum (Todos os registros)';
};

const criarPlanilhaAbaNavegacao = (
  rows: any[],
  abaId: AbaTabelaId,
  tituloLinha1: string,
  incluirColunaEspecialidadeIndicada = false
) => {
  const isComExamesEPreop = abaId === 'T2' || abaId === 'T4';
  const isComCirurgiasPosApa = abaId === 'T4';
  const isApa = abaId === 'T3_1' || abaId === 'T3_2' || abaId === 'T4';
  const labelConsultaPrincipal = isApa ? 'APA' : 'CONSULTA EPO';

  const headers = isComExamesEPreop
    ? [
        'PRONTUÁRIO',
        'NOME DO PACIENTE',
        `ESPECIALIDADE\n${isApa ? 'APA' : 'EPO'}`,
        `DATA DA\n${labelConsultaPrincipal}`,
        `STATUS DA\n${labelConsultaPrincipal}`,
        'GRUPO DO\nEXAME PRÉ-OP.',
        'SIGLA DO\nEXAME PRÉ-OP.',
        'NOME DO EXAME PRÉ-OP.',
        'DATA DO\nEXAME PRÉ-OP.',
        'STATUS DO\nEXAME PRÉ-OP.',
        'SIGLA DA\nCONSULTA PRÉ-OP.',
        'NOME DA CONSULTA PRÉ-OP.',
        'DATA DA\nCONSULTA PRÉ-OP.',
        'STATUS DA\nCONSULTA PRÉ-OP.',
        ...(isComCirurgiasPosApa
          ? [
              'CIRURGIA\nPÓS-APA?',
              'DATA DA\nCIRURGIA',
              'ID / PROCEDIMENTO\nCIRÚRGICO',
              'ESPECIALIDADE\nDA CIRURGIA',
              'STATUS DA\nCIRURGIA',
            ]
          : []),
        ...(incluirColunaEspecialidadeIndicada ? ['ESPECIALIDADE\nINDICADA'] : []),
      ]
    : [
        'PRONTUÁRIO',
        'NOME DO PACIENTE',
        `ESPECIALIDADE\n${isApa ? 'APA' : 'EPO'}`,
        `DATA DA\n${labelConsultaPrincipal}`,
        `STATUS DA\n${labelConsultaPrincipal}`,
        ...(incluirColunaEspecialidadeIndicada ? ['ESPECIALIDADE\nINDICADA'] : []),
      ];

  const numCols = headers.length;

  // Linha 0 (1ª linha da planilha): Título com Estágio/Tabela (+ Subtabela), Data/Hora da Exportação e Intervalo de Dados
  const rowTitulo = new Array(numCols).fill('');
  rowTitulo[0] = tituloLinha1;

  const aoa: any[][] = [rowTitulo, headers];
  const merges: XLSX.Range[] = [
    // Mescla a 1ª linha (título) de A1 até a última coluna
    { s: { r: 0, c: 0 }, e: { r: 0, c: numCols - 1 } }
  ];

  // Rastreia os blocos de linhas de cada paciente para estilização e mesclagem vertical
  const blocosPacientes: Array<{ startRow: number; endRow: number; indicePaciente: number }> = [];

  if (rows.length === 0) {
    const emptyRow = new Array(numCols).fill('');
    emptyRow[0] = 'Nenhum paciente encontrado neste painel/classificação com os filtros aplicados.';
    aoa.push(emptyRow);
    merges.push({ s: { r: 2, c: 0 }, e: { r: 2, c: numCols - 1 } });
  } else {
    rows.forEach((row, pacIdx) => {
      const prontuarioFmt = `#${row.prontuario || ''}`;
      const nomeFmt = row.possui_nome_social ? `${row.nome_paciente || ''} (Nome Social)` : (row.nome_paciente || '');
      const gradePrincipalFmt = `${row.grade_sigla || ''}${row.grade_nome ? ` — ${row.grade_nome}` : ''}${row.grd_seq ? ` (#${row.grd_seq})` : ''}`;
      const dataPrincipalFmt = formatarDataHora(row.data_consulta);
      const statusPrincipalFmt = row.status_detalhe || row.status || '';

      if (!isComExamesEPreop) {
        const rIdx = aoa.length;
        aoa.push([
          prontuarioFmt,
          nomeFmt,
          gradePrincipalFmt,
          dataPrincipalFmt,
          statusPrincipalFmt,
          ...(incluirColunaEspecialidadeIndicada ? [row.classificacao_info?.especialidade_indicada || '—'] : []),
        ]);
        blocosPacientes.push({ startRow: rIdx, endRow: rIdx, indicePaciente: pacIdx });
      } else {
        const exames: any[] = (row.exames_solicitados || []).flatMap((ex: any) =>
          obterOcorrenciasCard(ex).map((oc: any) => ({
            ...ex,
            data: oc.data,
            status: oc.status,
            sit_codigo: oc.sit_codigo,
          }))
        );
        const preops: any[] = (row.consultas_preop || []).flatMap((cp: any) =>
          obterOcorrenciasCard(cp).map((oc: any) => ({
            ...cp,
            data: oc.data,
            status: oc.status,
            status_detalhe: oc.status_detalhe,
          }))
        );
        const cirurgias: any[] = isComCirurgiasPosApa
          ? (row.cirurgias_pos_apa || []).flatMap((crg: any) =>
              obterOcorrenciasCard(crg).map((oc: any) => ({
                ...crg,
                crg_seq: oc.crg_seq ?? crg.crg_seq,
                data: oc.data,
                status: oc.status,
                situacao_codigo: oc.situacao_codigo,
              }))
            )
          : [];
        const numLinhasPac = Math.max(1, exames.length, preops.length, cirurgias.length);
        const startRow = aoa.length;
        const endRow = startRow + numLinhasPac - 1;
        const haCirurgiaTxt = cirurgias.length > 0 ? 'Sim' : 'Não';

        for (let i = 0; i < numLinhasPac; i++) {
          const ex = i < exames.length ? exames[i] : null;
          const cp = i < preops.length ? preops[i] : null;
          const crg = isComCirurgiasPosApa && i < cirurgias.length ? cirurgias[i] : null;
          const procCrgFmt = crg
            ? `${crg.procedimento_id !== null && crg.procedimento_id !== undefined ? `#${crg.procedimento_id} — ` : ''}${crg.procedimento_nome || ''}`
            : '';
          const espCrgFmt = crg
            ? [crg.especialidade_sigla, crg.especialidade_nome].filter(Boolean).join(' — ')
            : '';

          aoa.push([
            // Colunas comuns do paciente (0..4) preenchidas em todas as N linhas para permitir autofiltro e mescladas visualmente
            prontuarioFmt,
            nomeFmt,
            gradePrincipalFmt,
            dataPrincipalFmt,
            statusPrincipalFmt,
            // Colunas de Exames Pré-Op (5..9)
            ex ? (ex.grupo_nome || '') : '',
            ex ? (ex.sigla || '') : '',
            ex ? (ex.nome || '') : '',
            ex ? formatarData(ex.data) : '',
            ex ? (ex.status || '') : '',
            // Colunas de Consultas Pré-Op (10..13)
            cp ? (cp.sigla || '') : '',
            cp ? (cp.nome || '') : '',
            cp ? formatarDataHora(cp.data) : '',
            cp ? (cp.status_detalhe || cp.status || '') : '',
            // Colunas exclusivas da Tabela 4: Cirurgia pós-APA no AGHU (14..18)
            ...(isComCirurgiasPosApa
              ? [
                  haCirurgiaTxt,
                  crg ? formatarDataHora(crg.data) : '',
                  procCrgFmt,
                  espCrgFmt,
                  crg ? (crg.status || '') : '',
                ]
              : []),
            ...(incluirColunaEspecialidadeIndicada ? [row.classificacao_info?.especialidade_indicada || '—'] : []),
          ]);
        }

        if (numLinhasPac > 1) {
          // Mescla verticalmente as 5 colunas comuns do paciente (Prontuário, Nome, Grade, Data, Status) nas N linhas
          for (let colIdx = 0; colIdx <= 4; colIdx++) {
            merges.push({
              s: { r: startRow, c: colIdx },
              e: { r: endRow, c: colIdx }
            });
          }
          // Na Tabela 4, mescla verticalmente também a coluna indicativa "CIRURGIA PÓS-APA?" (Sim/Não)
          if (isComCirurgiasPosApa) {
            merges.push({
              s: { r: startRow, c: 14 },
              e: { r: endRow, c: 14 }
            });
          }
          if (incluirColunaEspecialidadeIndicada) {
            merges.push({
              s: { r: startRow, c: numCols - 1 },
              e: { r: endRow, c: numCols - 1 }
            });
          }
        }

        blocosPacientes.push({ startRow, endRow, indicePaciente: pacIdx });
      }
    });
  }

  const ws = XLSX.utils.aoa_to_sheet(aoa);
  ws['!merges'] = merges;

  // Habilita Autofiltro do Excel na linha de cabeçalho (Linha 2 -> índice r=1)
  const lastRowIdx = Math.max(1, aoa.length - 1);
  ws['!autofilter'] = {
    ref: XLSX.utils.encode_range({
      s: { r: 1, c: 0 },
      e: { r: lastRowIdx, c: numCols - 1 }
    })
  };

  // Larguras das colunas (com quebra de linha nos cabeçalhos para manter colunas mais compactas)
  ws['!cols'] = isComExamesEPreop
    ? [
        { wch: 13 }, // Prontuário
        { wch: 32 }, // Nome do Paciente
        { wch: 22 }, // Grade da Consulta EPO/APA (reduzida + quebra de linha)
        { wch: 15 }, // Data da Consulta EPO/APA
        { wch: 15 }, // Status da Consulta EPO/APA (reduzida + quebra de linha)
        { wch: 16 }, // Grupo do Exame Pré-Op. (reduzida + quebra de linha)
        { wch: 11 }, // Sigla do Exame Pré-Op. (reduzida + quebra de linha)
        { wch: 32 }, // Nome do Exame Pré-Op.
        { wch: 13 }, // Data do Exame Pré-Op.
        { wch: 13 }, // Status do Exame Pré-Op. (reduzida + quebra de linha)
        { wch: 12 }, // Sigla da Consulta Pré-Op. (reduzida + quebra de linha)
        { wch: 28 }, // Nome da Grade Pré-Op.
        { wch: 15 }, // Data da Consulta Pré-Op.
        { wch: 14 }, // Status da Consulta Pré-Op. (reduzida + quebra de linha)
        ...(isComCirurgiasPosApa
          ? [
              { wch: 12 }, // Cirurgia pós-APA? (Sim/Não)
              { wch: 15 }, // Data da Cirurgia
              { wch: 36 }, // ID / Procedimento Cirúrgico
              { wch: 24 }, // Especialidade da Cirurgia
              { wch: 15 }, // Status da Cirurgia
            ]
          : []),
        ...(incluirColunaEspecialidadeIndicada ? [{ wch: 26 }] : []),
      ]
    : [
        { wch: 14 }, // Prontuário
        { wch: 36 }, // Nome do Paciente
        { wch: 24 }, // Grade da Consulta EPO/APA (reduzida + quebra de linha)
        { wch: 16 }, // Data da Consulta EPO/APA
        { wch: 16 }, // Status da Consulta EPO/APA (reduzida + quebra de linha)
        ...(incluirColunaEspecialidadeIndicada ? [{ wch: 26 }] : []),
      ];

  // Altura da Linha 1 (Título / Metadados / Filtros) e da Linha 2 (Cabeçalhos com quebra de linha)
  ws['!rows'] = [
    { hpt: 32 },
    { hpt: 30 },
  ];

  // Estilização da Linha 1 (Título / Metadados)
  for (let c = 0; c < numCols; c++) {
    const addrTitle = XLSX.utils.encode_cell({ r: 0, c });
    if (ws[addrTitle]) {
      ws[addrTitle].s = {
        font: { bold: true, sz: 11, color: { rgb: '0F172A' } },
        fill: { fgColor: { rgb: 'E2E8F0' } },
        alignment: { vertical: 'center', horizontal: 'left', wrapText: true },
        border: {
          top: { style: 'thin', color: { rgb: '94A3B8' } },
          bottom: { style: 'medium', color: { rgb: '475569' } },
          left: { style: 'thin', color: { rgb: '94A3B8' } },
          right: { style: 'thin', color: { rgb: '94A3B8' } },
        }
      };
    }

    // Estilização da Linha 2 (Cabeçalhos das Colunas)
    const addrHeader = XLSX.utils.encode_cell({ r: 1, c });
    if (ws[addrHeader]) {
      const isColExame = isComExamesEPreop && c >= 5 && c <= 9;
      const isColPreop = isComExamesEPreop && c >= 10 && c <= 13;
      const isColCirurgia = isComCirurgiasPosApa && c >= 14;
      const headerBg = isColCirurgia ? '065F46' : (isColExame ? '0F766E' : (isColPreop ? '3730A3' : '1E3A8A'));
      ws[addrHeader].s = {
        font: { bold: true, sz: 10, color: { rgb: 'FFFFFF' } },
        fill: { fgColor: { rgb: headerBg } },
        alignment: { vertical: 'center', horizontal: 'center', wrapText: true },
        border: {
          top: { style: 'thin', color: { rgb: 'CBD5E1' } },
          bottom: { style: 'medium', color: { rgb: '0F172A' } },
          left: { style: 'thin', color: { rgb: 'CBD5E1' } },
          right: { style: 'thin', color: { rgb: 'CBD5E1' } },
        }
      };
    }
  }

  // Estilização das Linhas de Dados agrupadas por bloco de paciente
  for (const bloco of blocosPacientes) {
    const bgPac = bloco.indicePaciente % 2 === 1 ? 'F8FAFC' : 'FFFFFF';
    for (let r = bloco.startRow; r <= bloco.endRow; r++) {
      const isBottomOfPac = r === bloco.endRow;
      for (let c = 0; c < numCols; c++) {
        const addr = XLSX.utils.encode_cell({ r, c });
        if (!ws[addr]) continue;
        const isCenterCol = c === 0 || c === 3 || c === 4 || c === 6 || c === 8 || c === 9 || c === 10 || c === 12 || c === 13 || c === 14 || c === 15 || c === 18;
        ws[addr].s = {
          font: {
            sz: 10,
            bold: c === 0 || c === 1 || c === 6 || c === 9 || c === 10 || c === 13 || c === 14 || c === 18,
            color: { rgb: '1E293B' }
          },
          fill: { fgColor: { rgb: bgPac } },
          alignment: {
            vertical: 'center',
            horizontal: isCenterCol ? 'center' : 'left',
            wrapText: true
          },
          border: {
            top: { style: 'thin', color: { rgb: 'E2E8F0' } },
            bottom: {
              style: isBottomOfPac ? 'medium' : 'thin',
              color: { rgb: isBottomOfPac ? '94A3B8' : 'E2E8F0' }
            },
            left: { style: 'thin', color: { rgb: 'CBD5E1' } },
            right: { style: 'thin', color: { rgb: 'CBD5E1' } },
          }
        };
      }
    }
  }

  return ws;
};

const exportarTabelaExcel = () => {
  const infoAba = abaAtualInfo.value;
  if (!infoAba) return;

  const agora = new Date();
  const pad2 = (n: number) => String(n).padStart(2, '0');
  const dataHoraExportacao = `${pad2(agora.getDate())}/${pad2(agora.getMonth() + 1)}/${agora.getFullYear()} ${pad2(agora.getHours())}:${pad2(agora.getMinutes())}`;
  const intervaloDados = obterIntervaloDataDadosExportacao();
  const resumoFiltros = obterResumoFiltrosAplicadosExportacao(abaAtiva.value);

  const wb = XLSX.utils.book_new();
  const baseRows = listaBaseAbaAtiva.value;

  if (!abaPossuiClassificacoes.value) {
    // Painéis sem classificações (Consulta EPO agendada e APA agendada): 1 aba única
    const rowsFiltradas = baseRows.filter(r => aplicarFiltrosDaTela(r, abaAtiva.value));
    const tituloLinha1 = `${infoAba.estagioLabel} | ${infoAba.titulo} | Exportado em: ${dataHoraExportacao} | Intervalo de dados: ${intervaloDados} | Filtro(s) aplicado(s): ${resumoFiltros}`;
    const ws = criarPlanilhaAbaNavegacao(rowsFiltradas, abaAtiva.value, tituloLinha1);
    const sheetName = infoAba.titulo.substring(0, 31);
    XLSX.utils.book_append_sheet(wb, ws, sheetName);
  } else {
    // Painéis com classificações: 1 aba para Lista Principal e 1 aba para cada Classificação/Subclassificação mantendo os filtros aplicados
    const definicoesAbasPorTabela: Record<string, Array<{
      nomeAba: string;
      nomeSubtabelaTitulo: string;
      filtroSub: { subtabela: string; substatusAcao?: SubstatusAcaoTipo };
      incluirEspIndicada?: boolean;
    }>> = {
      T1_2: [
        {
          nomeAba: 'Lista Principal',
          nomeSubtabelaTitulo: 'Lista Principal',
          filtroSub: { subtabela: 'PRINCIPAL' }
        },
        {
          nomeAba: 'Reag. EPO - 1. Futuro',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta EPO — 1. Reagendamento futuro',
          filtroSub: { subtabela: 'REAGENDAR_EPO', substatusAcao: 'FUTURO' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Reag. EPO - 2. Imediato',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta EPO — 2. Reagendamento imediato',
          filtroSub: { subtabela: 'REAGENDAR_EPO', substatusAcao: 'PENDENTES' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Reag. EPO - 3. Solicitado',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta EPO — 3. Reagendamento solicitado',
          filtroSub: { subtabela: 'REAGENDAR_EPO', substatusAcao: 'SOLICITADAS' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Sem seguimento cirúrgico',
          nomeSubtabelaTitulo: 'Classificação: Sem seguimento cirúrgico',
          filtroSub: { subtabela: 'SEM_SEGUIMENTO' }
        },
      ],
      T2: [
        {
          nomeAba: 'Lista Principal',
          nomeSubtabelaTitulo: 'Lista Principal',
          filtroSub: { subtabela: 'PRINCIPAL' }
        },
        {
          nomeAba: 'Reag. EPO - 1. Futuro',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta EPO — 1. Reagendamento futuro',
          filtroSub: { subtabela: 'REAGENDAR_EPO', substatusAcao: 'FUTURO' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Reag. EPO - 2. Imediato',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta EPO — 2. Reagendamento imediato',
          filtroSub: { subtabela: 'REAGENDAR_EPO', substatusAcao: 'PENDENTES' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Reag. EPO - 3. Solicitado',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta EPO — 3. Reagendamento solicitado',
          filtroSub: { subtabela: 'REAGENDAR_EPO', substatusAcao: 'SOLICITADAS' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Agendar APA - 1. Imediato',
          nomeSubtabelaTitulo: 'Classificação: Agendar consulta APA — 1. Agendamento imediato',
          filtroSub: { subtabela: 'AGENDAR_APA', substatusAcao: 'PENDENTES' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Agendar APA - 2. Solicitado',
          nomeSubtabelaTitulo: 'Classificação: Agendar consulta APA — 2. Agendamento solicitado',
          filtroSub: { subtabela: 'AGENDAR_APA', substatusAcao: 'SOLICITADAS' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Sem seguimento cirúrgico',
          nomeSubtabelaTitulo: 'Classificação: Sem seguimento cirúrgico',
          filtroSub: { subtabela: 'SEM_SEGUIMENTO' }
        },
      ],
      T3_2: [
        {
          nomeAba: 'Lista Principal',
          nomeSubtabelaTitulo: 'Lista Principal',
          filtroSub: { subtabela: 'PRINCIPAL' }
        },
        {
          nomeAba: 'Reag. APA - 1. Imediato',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta APA — 1. Reagendamento imediato',
          filtroSub: { subtabela: 'REAGENDAR_APA', substatusAcao: 'PENDENTES' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Reag. APA - 2. Solicitado',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta APA — 2. Reagendamento solicitado',
          filtroSub: { subtabela: 'REAGENDAR_APA', substatusAcao: 'SOLICITADAS' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Sem seguimento cirúrgico',
          nomeSubtabelaTitulo: 'Classificação: Sem seguimento cirúrgico',
          filtroSub: { subtabela: 'SEM_SEGUIMENTO' }
        },
      ],
      T4: [
        {
          nomeAba: 'Lista Principal',
          nomeSubtabelaTitulo: 'Lista Principal',
          filtroSub: { subtabela: 'PRINCIPAL' }
        },
        {
          nomeAba: 'Reag. APA - 1. Imediato',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta APA — 1. Reagendamento imediato',
          filtroSub: { subtabela: 'REAGENDAR_APA', substatusAcao: 'PENDENTES' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Reag. APA - 2. Solicitado',
          nomeSubtabelaTitulo: 'Classificação: Reagendar consulta APA — 2. Reagendamento solicitado',
          filtroSub: { subtabela: 'REAGENDAR_APA', substatusAcao: 'SOLICITADAS' },
          incluirEspIndicada: true,
        },
        {
          nomeAba: 'Liberado p cirurgia no LEC',
          nomeSubtabelaTitulo: 'Classificação: Paciente "liberado para cirurgia" no Sistema LEC',
          filtroSub: { subtabela: 'PACIENTE_PRONTO_LEC' }
        },
        {
          nomeAba: 'Procedimento já realizado',
          nomeSubtabelaTitulo: 'Classificação: Procedimento já realizado',
          filtroSub: { subtabela: 'PROCEDIMENTO_JA_REALIZADO' }
        },
        {
          nomeAba: 'Sem seguimento cirúrgico',
          nomeSubtabelaTitulo: 'Classificação: Sem seguimento cirúrgico',
          filtroSub: { subtabela: 'SEM_SEGUIMENTO' }
        },
      ],
    };

    const abasParaExportar = definicoesAbasPorTabela[abaAtiva.value] || [];
    for (const defAba of abasParaExportar) {
      const rowsSubFiltradasRaw = baseRows.filter(r =>
        aplicarFiltrosDaTela(r, abaAtiva.value, defAba.filtroSub)
      );
      const rowsSubFiltradas = ordenarLinhasSubtabela(
        rowsSubFiltradasRaw,
        defAba.filtroSub.subtabela,
        defAba.filtroSub.substatusAcao
      );
      const tituloLinha1 = `${infoAba.estagioLabel} | ${infoAba.titulo} | ${defAba.nomeSubtabelaTitulo} | Exportado em: ${dataHoraExportacao} | Intervalo de dados: ${intervaloDados} | Filtro(s) aplicado(s): ${resumoFiltros}`;
      const ws = criarPlanilhaAbaNavegacao(rowsSubFiltradas, abaAtiva.value, tituloLinha1, Boolean(defAba.incluirEspIndicada));
      XLSX.utils.book_append_sheet(wb, ws, defAba.nomeAba.substring(0, 31));
    }
  }

  const codigoArq = infoAba.slugArquivo;
  const stampArq = `${agora.getFullYear()}-${pad2(agora.getMonth() + 1)}-${pad2(agora.getDate())}_${pad2(agora.getHours())}h${pad2(agora.getMinutes())}`;
  XLSX.writeFile(wb, `jornada_pre_operatoria_${codigoArq}_${stampArq}.xlsx`);
  toast.success(`Planilha Excel de "${infoAba.titulo}" exportada com sucesso!`);
};

// =========================================================================
// Modal de Configuração de Grades e Exames (com Busca no AGHU)
// =========================================================================
const modalConfigAberto = ref(false);
const salvandoConfig = ref(false);
const abaModalConfig = ref<'EPO' | 'EXAMES' | 'PREOP' | 'APA'>('EPO');
const abasModalConfig = [
  {
    id: 'EPO' as const,
    titulo: '1. Especialidades EPO (Enfermagem Pré-operatória)',
    subtitulo: 'Consultas EPO — Alimenta o Estágio 1 (Consulta EPO agendada, não realizada e realizada)'
  },
  {
    id: 'EXAMES' as const,
    titulo: '2. Grupos e Exames Pré-Operatórios',
    subtitulo: 'Exames pré-operatórios — Alimenta Consulta EPO realizada e APA realizada'
  },
  {
    id: 'PREOP' as const,
    titulo: '3. Especialidades de Consultas Pré-Operatórias',
    subtitulo: 'Consultas pré-operatórias — Alimenta Consulta EPO realizada e APA realizada'
  },
  {
    id: 'APA' as const,
    titulo: '4. Especialidades APA (Avaliação Pré-Anestésica)',
    subtitulo: 'Consultas APA — Alimenta o Estágio 2 (APA agendada, não realizada e realizada)'
  },
];

const configEdicao = ref<any>({
  janela_meses: 12,
  grades_epo: [],
  grades_preop: [],
  grades_apa: [],
  grupos_exames: []
});

const termoBuscaGradeAghu = ref('');
const buscandoGradesAghu = ref(false);
const resultadosGradesAghu = ref<any[]>([]);

const grupoExameSelecionadoIdx = ref(0);
const termoBuscaExameAghu = ref('');
const buscandoExamesAghu = ref(false);
const resultadosExamesAghu = ref<any[]>([]);

const abrirModalConfig = () => {
  const clone = JSON.parse(JSON.stringify(config.value));
  delete clone.grades_pos_apa;
  configEdicao.value = clone;
  termoBuscaGradeAghu.value = '';
  resultadosGradesAghu.value = [];
  termoBuscaExameAghu.value = '';
  resultadosExamesAghu.value = [];
  grupoExameSelecionadoIdx.value = 0;
  modalConfigAberto.value = true;
};

const listaGradesCategoriaModal = computed(() => {
  if (abaModalConfig.value === 'EPO') return configEdicao.value.grades_epo || [];
  if (abaModalConfig.value === 'PREOP') return configEdicao.value.grades_preop || [];
  if (abaModalConfig.value === 'APA') return configEdicao.value.grades_apa || [];
  return [];
});

const grupoExameAtualModal = computed(() => {
  const list = configEdicao.value.grupos_exames || [];
  return list[grupoExameSelecionadoIdx.value] || list[0] || null;
});

const pesquisarGradesNoAghu = async () => {
  buscandoGradesAghu.value = true;
  try {
    const { data } = await api.get('/api/navegacao/aghu/grades', {
      params: { q: termoBuscaGradeAghu.value }
    });
    resultadosGradesAghu.value = data || [];
  } catch {
    toast.error('Erro ao pesquisar especialidades no AGHU.');
  } finally {
    buscandoGradesAghu.value = false;
  }
};

const adicionarGradeNaCategoriaAtual = (gradeAghu: any) => {
  const lista = listaGradesCategoriaModal.value;
  if (lista.some((g: any) => g.sigla === gradeAghu.sigla)) {
    toast.info(`A sigla ${gradeAghu.sigla} já está na lista desta etapa.`);
    return;
  }
  lista.push({
    sigla: gradeAghu.sigla,
    nome: gradeAghu.nome,
    ativo: true
  });
  toast.success(`Especialidade ${gradeAghu.sigla} adicionada!`);
};

const removerGradeDaCategoriaAtual = (idx: number) => {
  listaGradesCategoriaModal.value.splice(idx, 1);
};

const pesquisarExamesNoAghu = async () => {
  buscandoExamesAghu.value = true;
  try {
    const { data } = await api.get('/api/navegacao/aghu/exames', {
      params: { q: termoBuscaExameAghu.value }
    });
    resultadosExamesAghu.value = data || [];
  } catch {
    toast.error('Erro ao pesquisar exames no AGHU.');
  } finally {
    buscandoExamesAghu.value = false;
  }
};

const adicionarExameNoGrupoAtual = (exAghu: any) => {
  const grp = grupoExameAtualModal.value;
  if (!grp) return;
  if (!grp.exames) grp.exames = [];
  if (grp.exames.some((e: any) => e.sigla === exAghu.sigla)) {
    toast.info(`O exame ${exAghu.sigla} já está vinculado ao grupo "${grp.nome}".`);
    return;
  }
  grp.exames.push({
    sigla: exAghu.sigla,
    descricao: exAghu.descricao
  });
  toast.success(`Exame ${exAghu.sigla} adicionado ao grupo "${grp.nome}"!`);
};

const salvarConfiguracao = async () => {
  salvandoConfig.value = true;
  try {
    configEdicao.value.janela_meses = janelaMeses.value;
    const { data } = await api.put('/api/navegacao/config', configEdicao.value);
    config.value = data;
    // Higieniza filtros selecionados caso alguma grade ou exame/grupo tenha sido removido ou desativado
    const siglasDisponiveisAba = new Set(gradesDisponiveisAbaAtual.value.map((g: any) => g.sigla));
    gradesSelecionadasFiltro.value = gradesSelecionadasFiltro.value.filter(s => siglasDisponiveisAba.has(s));
    if (filtroGradeConsultaPreop22.value && !gradesPreopAtivas.value.some((g: any) => g.sigla === filtroGradeConsultaPreop22.value)) {
      filtroGradeConsultaPreop22.value = '';
    }
    if (filtroGrupoExame22.value) {
      if (filtroGrupoExame22.value.startsWith('EXAME:')) {
        const sigEx = filtroGrupoExame22.value.replace('EXAME:', '');
        if (!examesMonitoradosAtivos.value.some(e => e.sigla === sigEx)) {
          filtroGrupoExame22.value = '';
        }
      } else if (!gruposExamesAtivos.value.some((grp: any) => grp.id === filtroGrupoExame22.value)) {
        filtroGrupoExame22.value = '';
      }
    }
    modalConfigAberto.value = false;
    toast.success('Configuração de consultas e exames atualizada com sucesso!');
    await carregarPaineis(true);
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao salvar configuração.');
  } finally {
    salvandoConfig.value = false;
  }
};

onMounted(() => {
  if (perfisStore.perfis.length === 0) {
    perfisStore.fetchPerfis();
  }
  carregarPaineis(false);
});
</script>
