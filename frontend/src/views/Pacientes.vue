<template>
  <div v-if="perfisStore.acessoMenusLecPermitido" class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-800">Pacientes cadastrados no Sistema LEC</h1>
      <div class="flex items-center space-x-3">
        <button 
          v-if="podeImportarPlanilha"
          @click="modalDiagnosticoLecAberto = true"
          class="flex items-center space-x-2 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs px-3.5 py-2 rounded-lg transition shadow-sm cursor-pointer"
        >
          <ArrowsRightLeftIcon class="h-4 w-4" />
          <span>Diagnóstico Comunicação Cirúrgica x Sistema LEC</span>
        </button>
        <button 
          v-if="podeImportarPlanilha"
          @click="modalImportarAberto = true"
          class="flex items-center space-x-2 bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs px-3.5 py-2 rounded-lg transition shadow-sm cursor-pointer"
        >
          <DocumentArrowUpIcon class="h-4 w-4" />
          <span>Importar Planilha</span>
        </button>
        <span class="px-3 py-1 bg-emerald-100 text-emerald-800 text-xs font-semibold rounded-full border border-emerald-200">
          Gestão de Pacientes
        </span>
      </div>
    </div>

    <!-- Controles de Busca e Filtro -->
    <Card>
      <div class="grid grid-cols-1 gap-4" :class="espSelecionada ? 'md:grid-cols-4' : 'md:grid-cols-2'">
        <!-- Busca por Prontuário -->
        <div class="form-group">
          <label for="buscaProntuario" class="form-label font-semibold">Buscar por Prontuário ou Nome</label>
          <input 
            id="buscaProntuario" 
            v-model="buscaProntuario" 
            type="text" 
            placeholder="Digite o prontuário ou nome do paciente..." 
            class="form-control" 
          />
        </div>

        <!-- Filtro por Especialidade -->
        <div class="form-group">
          <label for="filtroEspecialidade" class="form-label font-semibold">Filtrar por Especialidade</label>
            <select 
              id="filtroEspecialidade" 
              v-model="filtroEspecialidade" 
              class="form-control"
              :disabled="perfisStore.perfilAtivo?.tipo === 'ESPECIALIDADE'"
              :class="{ 'bg-gray-100 cursor-not-allowed': perfisStore.perfilAtivo?.tipo === 'ESPECIALIDADE' }"
            >
              <option value="">Todas</option>
              <option v-for="esp in especialidades" :key="esp" :value="esp">
                {{ esp }}
              </option>
            </select>
        </div>

        <!-- Filtro por Procedimento (Abre quando uma Especialidade for selecionada) -->
        <div v-if="espSelecionada" class="form-group">
          <label for="filtroProcedimento" class="form-label font-semibold">
            Filtrar por Procedimento
            <span v-if="carregandoProcedimentos" class="text-xs text-gray-400 font-normal ml-1">(carregando AGHU...)</span>
          </label>
          <select 
            id="filtroProcedimento" 
            v-model="filtroProcedimento" 
            class="form-control"
          >
            <option value="">Todos os Procedimentos</option>
            <option v-for="proc in procedimentosOpcoes" :key="proc" :value="proc">
              {{ proc }}
            </option>
          </select>
        </div>

        <!-- Filtro por Médico / Dentista Responsável (Abre quando uma Especialidade for selecionada) -->
        <div v-if="espSelecionada" class="form-group">
          <label for="filtroMedico" class="form-label font-semibold">
            Filtrar por {{ isBucoEspecialidade ? 'Dentista Responsável' : 'Médico Responsável' }}
          </label>
          <select 
            id="filtroMedico" 
            v-model="filtroMedico" 
            class="form-control"
          >
            <option value="">{{ isBucoEspecialidade ? 'Todos os Dentistas' : 'Todos os Médicos' }}</option>
            <option v-for="medico in medicosOpcoes" :key="medico" :value="medico">
              {{ medico }}
            </option>
          </select>
        </div>

        <!-- Filtro por Categorização do Profissional (Abre quando uma Especialidade + Médico com categorias forem selecionados) -->
        <div v-if="categoriasDoMedicoFiltro.length > 0" class="form-group bg-indigo-50/60 p-2.5 rounded-xl border border-indigo-200">
          <label for="filtroCategorizacao" class="form-label font-bold text-indigo-950 flex items-center space-x-1">
            <span>🏷️ Categorização do Profissional</span>
          </label>
          <select 
            id="filtroCategorizacao" 
            v-model="filtroCategorizacao" 
            class="form-control bg-white"
          >
            <option value="">Todas as Categorias</option>
            <option v-for="cat in categoriasDoMedicoFiltro" :key="cat" :value="cat">
              {{ cat }}
            </option>
            <option value="SEM_CATEGORIZACAO">Sem categorização</option>
          </select>
        </div>

        <!-- Filtro por Judicialização -->
        <div class="form-group">
          <label for="filtroJudicializado" class="form-label font-semibold">
            Filtrar por Judicialização
          </label>
          <select 
            id="filtroJudicializado" 
            v-model="filtroJudicializado" 
            class="form-control"
          >
            <option value="">Todas</option>
            <option value="Sim">Sim</option>
            <option value="Não">Não</option>
          </select>
        </div>

        <!-- Filtro por Swalis -->
        <div class="form-group">
          <label for="filtroSwalis" class="form-label font-semibold">
            Filtrar por Swalis
          </label>
          <select 
            id="filtroSwalis" 
            v-model="filtroSwalis" 
            class="form-control"
          >
            <option value="">Todas</option>
            <option value="A1">A1 - Prioridade máxima</option>
            <option value="A2">A2 - Prioridade alta</option>
            <option value="B">B - Prioridade média</option>
            <option value="C">C - Prioridade baixa</option>
            <option value="D">D - Prioridade mínima</option>
            <option value="NENHUM">Sem Swalis / Não informado</option>
          </select>
        </div>

        <!-- Filtros para Pacientes com Procedimentos ou Especialidades -->
        <div class="form-group grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 md:col-span-2 lg:col-span-4">
          <!-- Coluna Procedimentos -->
          <div class="flex flex-col gap-2">
            <label class="flex items-center space-x-2 cursor-pointer select-none bg-slate-50 border border-slate-200 px-3.5 py-2 rounded-lg hover:bg-slate-100 transition shadow-sm">
              <input 
                type="checkbox" 
                v-model="filtroApenasUmProcedimento" 
                class="h-4 w-4 text-emerald-600 rounded border-gray-300 focus:ring-emerald-500 cursor-pointer"
              />
              <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes com 1 procedimento cadastrado</span>
            </label>

            <label class="flex items-center space-x-2 cursor-pointer select-none bg-slate-50 border border-slate-200 px-3.5 py-2 rounded-lg hover:bg-slate-100 transition shadow-sm">
              <input 
                type="checkbox" 
                v-model="filtroApenasMultiplos" 
                class="h-4 w-4 text-emerald-600 rounded border-gray-300 focus:ring-emerald-500 cursor-pointer"
              />
              <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes com mais de 1 procedimento cadastrado</span>
            </label>

            <label class="flex items-center space-x-2 cursor-pointer select-none bg-slate-50 border border-slate-200 px-3.5 py-2 rounded-lg hover:bg-slate-100 transition shadow-sm">
              <input 
                type="checkbox" 
                v-model="filtroApenasProcedimentoDuplicado" 
                class="h-4 w-4 text-emerald-600 rounded border-gray-300 focus:ring-emerald-500 cursor-pointer"
              />
              <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes com procedimento duplicado</span>
            </label>
          </div>

          <!-- Coluna Especialidades -->
          <div class="flex flex-col gap-2">
            <label class="flex items-center space-x-2 cursor-pointer select-none bg-slate-50 border border-slate-200 px-3.5 py-2 rounded-lg hover:bg-slate-100 transition shadow-sm">
              <input 
                type="checkbox" 
                v-model="filtroApenasUmaEspecialidade" 
                class="h-4 w-4 text-indigo-600 rounded border-gray-300 focus:ring-indigo-500 cursor-pointer"
              />
              <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes com 1 especialidade vinculada</span>
            </label>

            <label class="flex items-center space-x-2 cursor-pointer select-none bg-slate-50 border border-slate-200 px-3.5 py-2 rounded-lg hover:bg-slate-100 transition shadow-sm">
              <input 
                type="checkbox" 
                v-model="filtroApenasMultiplasEspecialidades" 
                class="h-4 w-4 text-indigo-600 rounded border-gray-300 focus:ring-indigo-500 cursor-pointer"
              />
              <span class="text-xs font-bold text-slate-700">Exibir apenas pacientes com mais de 1 especialidade vinculada</span>
            </label>
          </div>
        </div>
      </div>
    </Card>

    <!-- Cards de Totais (Filtros Selecionados) -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
      <div class="bg-white border border-gray-200 rounded-lg p-4 shadow-sm flex items-center justify-between">
        <div>
          <span class="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Total de Pacientes</span>
          <span class="text-2xl font-bold text-slate-800 mt-1 block">{{ totalPacientes }}</span>
        </div>
        <div class="p-3 bg-emerald-50 text-emerald-600 rounded-lg border border-emerald-100">
          <UserGroupIcon class="h-6 w-6" />
        </div>
      </div>

      <div class="bg-white border border-gray-200 rounded-lg p-4 shadow-sm flex items-center justify-between">
        <div>
          <span class="text-xs font-semibold text-gray-500 uppercase tracking-wider block">Total de Procedimentos</span>
          <span class="text-2xl font-bold text-slate-800 mt-1 block">{{ totalProcedimentos }}</span>
        </div>
        <div class="p-3 bg-blue-50 text-blue-600 rounded-lg border border-blue-100">
          <ClipboardDocumentListIcon class="h-6 w-6" />
        </div>
      </div>
    </div>

    <!-- Lista de Pacientes no formato de Tabela Compacta (Uma linha por procedimento) -->
    <Card>
      <div v-if="loading" class="flex justify-center items-center py-12">
        <LoadingIndicator />
      </div>
      <div v-else-if="procedimentosFlat.length === 0" class="text-center py-12 text-gray-500">
        <p class="text-base font-semibold text-gray-700">Nenhum paciente ou procedimento encontrado.</p>
        <p class="text-xs text-gray-400 mt-1">Tente ajustar os filtros de busca acima para encontrar os registros desejados.</p>
      </div>
      <div v-else class="overflow-x-auto max-h-[calc(100vh-260px)] overflow-y-auto border border-gray-100 rounded-lg">
        <table class="min-w-full divide-y divide-gray-200 text-sm border-separate border-spacing-0">
          <thead class="bg-gray-50 sticky top-0 z-10 shadow-sm">
            <tr>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Prontuário</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Nome Completo</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-center text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Data de Nascimento</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Especialidade</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Procedimento</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-center text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Judicialização</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-center text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Swalis</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-center text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">Data de Inserção</th>
              <th class="sticky top-0 bg-gray-50 z-10 px-4 py-3 text-left text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-200">
                {{ isBucoEspecialidade ? 'Dentista Responsável' : 'Médico Responsável' }}
              </th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            <tr 
              v-for="(row, idx) in procedimentosPaginados" 
              :key="idx"
              class="hover:bg-slate-50 transition duration-150"
            >
              <!-- Prontuário Clicável -->
              <td class="px-4 py-3 whitespace-nowrap">
                <button 
                  @click="abrirModalPaciente(row.pacienteCompleto)"
                  class="font-mono font-bold text-indigo-600 hover:text-indigo-900 hover:underline cursor-pointer focus:outline-none"
                  title="Clique para ver todos os detalhes e procedimentos deste paciente"
                >
                  {{ row.codigo }}
                </button>
              </td>

              <!-- Nome Completo Clicável -->
              <td class="px-4 py-3 font-semibold text-gray-900">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <button 
                    @click="abrirModalPaciente(row.pacienteCompleto)"
                    class="text-left font-bold text-gray-800 hover:text-indigo-600 hover:underline cursor-pointer focus:outline-none"
                    title="Clique para ver todos os detalhes e procedimentos deste paciente"
                  >
                    {{ row.nome }}
                  </button>
                  <span
                    v-if="isNomeSocial(row.nome, row.possui_nome_social)"
                    class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-purple-100 text-purple-800 border border-purple-200 uppercase tracking-tight"
                    title="Nome Social cadastrado no AGHU"
                  >
                    Nome Social
                  </span>
                </div>
              </td>

              <!-- Data de Nascimento -->
              <td class="px-4 py-3 text-center whitespace-nowrap font-mono text-xs text-gray-700">
                {{ formatarData(row.dt_nascimento) }}
              </td>

              <!-- Especialidade -->
              <td class="px-4 py-3 whitespace-nowrap">
                <span class="px-2.5 py-1 bg-slate-100 text-slate-700 text-xs font-semibold rounded-md border border-slate-200">
                  {{ row.especialidade }}
                </span>
              </td>

              <!-- Procedimento Padronizado (Exibição Completa com Quebra de Linha Automática) -->
              <td class="px-4 py-3 text-gray-800 font-medium max-w-sm" :title="formatarNomeProcedimento(row.procedimento)">
                <div 
                  class="break-words whitespace-normal leading-snug"
                  :class="formatarNomeProcedimento(row.procedimento).length > 60 ? 'text-xs' : 'text-sm'"
                >
                  {{ formatarNomeProcedimento(row.procedimento) || '—' }}
                </div>
                <div class="flex flex-wrap items-center gap-1.5 mt-1">
                  <span class="text-[11px] font-medium text-slate-600 bg-slate-100 px-1.5 py-0.5 rounded border border-slate-200">
                    Lat: {{ row.lateralidade || 'Indefinida' }}
                  </span>
                </div>
              </td>

              <!-- Judicialização -->
              <td class="px-4 py-3 text-center whitespace-nowrap">
                <span 
                  :class="row.judicializado === 'Sim' ? 'bg-amber-100 text-amber-800 font-bold px-2 py-0.5 rounded border border-amber-300' : 'text-gray-600 font-medium'"
                >
                  {{ row.judicializado }}
                </span>
              </td>

              <!-- Swalis -->
              <td class="px-4 py-3 text-center whitespace-nowrap font-mono text-xs">
                <span :class="getSwalisClass(row.Swalis)" :title="getSwalisLabel(row.Swalis)">
                  {{ row.Swalis }}
                </span>
              </td>

              <!-- Data de Inserção -->
              <td class="px-4 py-3 text-center whitespace-nowrap font-mono text-xs text-gray-700">
                {{ formatarDataHora(row.data_insercao) }}
              </td>

              <!-- Médico Responsável -->
              <td class="px-4 py-3 text-gray-700 font-medium whitespace-nowrap">
                <div>{{ row.medico_responsavel || 'Não informado' }}</div>
                <div v-if="row.categorizacao" class="mt-1">
                  <span class="text-[11px] font-semibold text-indigo-700 bg-indigo-50 px-1.5 py-0.5 rounded border border-indigo-200 inline-flex items-center gap-1">
                    🏷️ {{ row.categorizacao }}
                  </span>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Paginação (50 itens por página padrão) -->
      <div v-if="procedimentosFlat.length > 0" class="mt-2 border border-gray-100 rounded-lg overflow-hidden">
        <Pagination
          :total-items="procedimentosFlat.length"
          v-model:current-page="paginaAtual"
          v-model:items-per-page="itensPorPagina"
          item-name="procedimentos"
        />
      </div>
    </Card>

    <!-- Modal Maior com Informações Cadastrais e Janelas por Procedimento -->
    <div 
      v-if="modalDetalhesAberto && pacienteSelecionadoModal" 
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto"
      @click.self="fecharModalPaciente"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-4xl w-full border border-gray-100 overflow-hidden flex flex-col max-h-[90vh] my-auto">
        <!-- Cabeçalho do Modal (Fundo Claro com Destaque no Nome) -->
        <div class="px-6 py-4 bg-slate-50 border-b border-gray-200 flex justify-between items-center shrink-0">
          <div>
            <span class="text-xs font-mono text-indigo-600 font-bold uppercase tracking-wider block mb-1">Detalhes do Paciente Cadastrado</span>
            <h2 class="text-2xl font-black text-slate-900 mt-0.5 flex items-center flex-wrap gap-2">
              <span class="text-indigo-950">{{ pacienteSelecionadoModal.nome }}</span>
              <span
                v-if="isNomeSocial(pacienteSelecionadoModal.nome, pacienteSelecionadoModal.possui_nome_social)"
                class="px-2 py-0.5 rounded-full text-xs font-bold bg-purple-100 text-purple-800 border border-purple-200 uppercase tracking-wider"
              >
                Nome Social (AGHU)
              </span>
              <span class="text-sm font-mono text-slate-500 font-semibold bg-slate-200/80 px-2 py-0.5 rounded">({{ pacienteSelecionadoModal.codigo }})</span>
            </h2>
          </div>
          <button 
            @click="fecharModalPaciente"
            class="text-gray-400 hover:text-gray-700 p-1.5 rounded-lg transition hover:bg-gray-200/60"
          >
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <!-- Corpo do Modal com Rolagem -->
        <div class="p-6 overflow-y-auto space-y-6 flex-1 bg-slate-50/50">
          
          <!-- Bloco 1: Informações Cadastrais Principais -->
          <div class="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
            <h3 class="text-xs font-bold uppercase tracking-wider text-gray-500 mb-3 border-b pb-2">Informações Cadastrais</h3>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <span class="text-xs text-gray-500 font-medium block">Nº Prontuário</span>
                <span class="font-mono font-bold text-gray-900 text-base">{{ pacienteSelecionadoModal.codigo }}</span>
              </div>
              <div>
                <span class="text-xs text-gray-500 font-medium block">Data de Nascimento</span>
                <span class="font-medium text-gray-900 text-sm">{{ formatarData(pacienteSelecionadoModal.dt_nascimento) }}</span>
              </div>
              <div>
                <span class="text-xs text-gray-500 font-medium block">Nome da Mãe</span>
                <span class="font-medium text-gray-900 text-sm">{{ pacienteSelecionadoModal.nome_mae || '—' }}</span>
              </div>
            </div>
          </div>

          <!-- Bloco 2: Janelas/Quadros por Procedimento -->
          <div class="space-y-4">
            <div class="space-y-1.5 border-b border-slate-200 pb-2">
              <h3 class="text-sm font-bold uppercase tracking-wider text-slate-700">
                Especialidades Vinculadas ({{ totalEspecialidadesModal }})
              </h3>
              <h3 class="text-sm font-bold uppercase tracking-wider text-slate-700">
                Procedimentos Vinculados ({{ pacienteSelecionadoModal.procedimentos.length }})
              </h3>
            </div>

            <div class="grid grid-cols-1 gap-4">
              <div 
                v-for="(proc, index) in pacienteSelecionadoModal.procedimentos" 
                :key="index"
                class="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4 hover:border-slate-300 transition"
              >
                <!-- Cabeçalho da Janela de Procedimento -->
                <div class="flex justify-between items-start border-b border-gray-100 pb-3">
                  <div>
                    <span class="text-[11px] font-bold text-indigo-600 uppercase tracking-wider block mb-1">
                      procedimento {{ index + 1 }} - {{ proc.especialidade }}
                    </span>
                    <h4 class="text-base font-bold text-gray-900 leading-snug">
                      {{ formatarNomeProcedimento(proc.procedimento) || 'Procedimento não informado' }}
                    </h4>
                  </div>
                  <span :class="getStatusBadgeClass(proc.status, proc.tempo_standby)">
                    {{ getStatusLabel(proc.status, proc.tempo_standby) }}
                  </span>
                </div>

                <!-- Detalhes Específicos do Procedimento -->
                <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3.5 text-xs bg-slate-50 p-3.5 rounded-lg border border-slate-100">
                  <div>
                    <span class="text-gray-400 font-semibold block uppercase text-[10px]">Data de Inserção</span>
                    <span class="text-gray-900 font-mono font-medium mt-0.5 block">
                      {{ formatarDataHora(proc.data_insercao) }}
                    </span>
                  </div>

                  <div>
                    <span class="text-gray-400 font-semibold block uppercase text-[10px]">Judicialização</span>
                    <span :class="proc.judicializado === 'Sim' ? 'text-amber-800 font-bold bg-amber-100 px-1.5 py-0.5 rounded inline-block mt-0.5' : 'text-gray-800 font-medium'">
                      {{ proc.judicializado }}
                    </span>
                  </div>

                  <div>
                    <span class="text-gray-400 font-semibold block uppercase text-[10px]">Swalis</span>
                    <span :class="getSwalisClass(proc.Swalis)" :title="getSwalisLabel(proc.Swalis)" class="mt-0.5 inline-block">
                      {{ proc.Swalis }}
                    </span>
                  </div>

                  <div>
                    <span class="text-gray-400 font-semibold block uppercase text-[10px]">Lateralidade</span>
                    <span class="text-slate-800 font-semibold mt-0.5 block">
                      {{ proc.lateralidade || 'Indefinida' }}
                    </span>
                  </div>

                  <div>
                    <span class="text-gray-400 font-semibold block uppercase text-[10px]">
                      {{ isBucoMaxiloEsp(proc.especialidade) ? 'Dentista Responsável' : 'Médico Responsável' }}
                    </span>
                    <span class="text-gray-900 font-semibold mt-0.5 block truncate" :title="proc.medico_responsavel">
                      {{ proc.medico_responsavel || 'Não informado' }}
                    </span>
                    <div v-if="proc.categorizacao" class="mt-1">
                      <span class="text-indigo-700 font-bold bg-indigo-50 px-1.5 py-0.5 rounded border border-indigo-200 text-[11px] inline-flex items-center gap-1">
                        🏷️ {{ proc.categorizacao }}
                      </span>
                    </div>
                  </div>
                </div>

                <!-- Linha do Tempo de Ações do Procedimento -->
                <div class="mt-4 pt-3.5 border-t border-slate-100">
                  <div class="flex items-center justify-between mb-3">
                    <div class="flex items-center space-x-2">
                      <ClockIcon class="h-4 w-4 text-indigo-600" />
                      <h5 class="text-xs font-bold uppercase tracking-wider text-slate-700">
                        Linha do Tempo de Ações
                      </h5>
                      <span class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-indigo-50 text-indigo-700 border border-indigo-200">
                        {{ (proc.timeline || []).length }} {{ (proc.timeline || []).length === 1 ? 'evento' : 'eventos' }}
                      </span>
                    </div>

                    <button
                      @click="toggleTimelineProc(index, proc)"
                      type="button"
                      class="text-xs font-semibold text-indigo-600 hover:text-indigo-800 flex items-center space-x-1 px-2.5 py-1 rounded-md hover:bg-indigo-50 transition cursor-pointer"
                    >
                      <span>{{ isTimelineExpanded(index, proc) ? 'Ocultar Linha do Tempo' : 'Exibir Linha do Tempo' }}</span>
                      <ChevronUpIcon v-if="isTimelineExpanded(index, proc)" class="h-3.5 w-3.5 ml-0.5" />
                      <ChevronDownIcon v-else class="h-3.5 w-3.5 ml-0.5" />
                    </button>
                  </div>

                  <!-- Container da Timeline -->
                  <div v-show="isTimelineExpanded(index, proc)" class="mt-2.5">
                    <div v-if="!proc.timeline || proc.timeline.length === 0" class="text-xs text-slate-400 italic py-2">
                      Nenhuma ação histórica registrada para este procedimento.
                    </div>

                    <div v-else class="relative pl-6 space-y-4 before:content-[''] before:absolute before:top-2 before:bottom-2 before:left-[11px] before:w-0.5 before:bg-slate-200">
                      <div 
                        v-for="(item, tIdx) in proc.timeline" 
                        :key="tIdx"
                        class="relative flex flex-col space-y-1.5"
                      >
                        <!-- Marcador circular da Timeline -->
                        <div 
                          class="absolute -left-[23px] top-0.5 h-5 w-5 rounded-full ring-4 flex items-center justify-center text-white text-[10px] font-black shadow-sm"
                          :class="getTimelineDotColor(item.cor)"
                        >
                          {{ tIdx + 1 }}
                        </div>

                        <!-- Cabeçalho do Evento: Título, Status e Data -->
                        <div class="flex flex-wrap items-center justify-between gap-2">
                          <div class="flex items-center space-x-2">
                            <span class="text-xs font-bold text-slate-900">
                              {{ item.titulo }}
                            </span>
                            <span 
                              class="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider border shadow-2xs"
                              :class="getTimelineBadgeColor(item.cor)"
                            >
                              {{ item.status || 'REGISTRADO' }}
                            </span>
                          </div>

                          <div class="flex items-center space-x-1 text-[11px] font-mono text-slate-600 font-semibold bg-slate-100 px-2 py-0.5 rounded border border-slate-200">
                            <ClockIcon class="h-3 w-3 text-slate-400" />
                            <span>{{ formatarDataHora(item.data) }}</span>
                          </div>
                        </div>

                        <!-- Usuário e Perfil -->
                        <div v-if="item.usuario || item.perfil" class="text-[11px] text-slate-500 flex items-center space-x-1.5">
                          <span>Responsável:</span>
                          <span class="font-semibold text-slate-700">{{ item.usuario || 'Sistema' }}</span>
                          <span v-if="item.perfil" class="text-[10px] font-medium bg-slate-200/70 px-1.5 py-0.2 rounded text-slate-600">
                            {{ item.perfil }}
                          </span>
                        </div>

                        <!-- Balão com Justificativa e Detalhes da Ação -->
                        <div 
                          v-if="item.justificativa || item.detalhes_extras || (item.mudancas && item.mudancas.length > 0)"
                          class="bg-slate-50/80 border border-slate-200 rounded-lg p-2.5 text-xs text-slate-700 space-y-1.5 shadow-2xs"
                        >
                          <!-- Bloco de Alterações Realizadas (o que era e o que passou a ser) -->
                          <div v-if="item.mudancas && item.mudancas.length > 0" class="space-y-1">
                            <div class="text-[11px] font-bold text-slate-700 flex items-center space-x-1">
                              <span>✏️</span>
                              <span>Alterações no procedimento:</span>
                            </div>
                            <div class="space-y-1 pl-1">
                              <div 
                                v-for="(m, mIdx) in item.mudancas" 
                                :key="mIdx"
                                class="bg-white rounded border border-slate-200 px-2.5 py-1 text-xs flex flex-wrap items-center gap-1.5 shadow-2xs"
                              >
                                <span class="font-bold text-slate-700 shrink-0">{{ m.campo }}:</span>
                                <span class="text-slate-500 line-through bg-slate-100 px-1.5 py-0.5 rounded text-[11px] border border-slate-200">
                                  {{ m.anterior || '—' }}
                                </span>
                                <span class="text-indigo-600 font-bold text-xs">➔</span>
                                <span class="text-indigo-900 font-bold bg-indigo-50 px-2 py-0.5 rounded text-xs border border-indigo-200">
                                  {{ m.novo || '—' }}
                                </span>
                              </div>
                            </div>
                          </div>

                          <!-- Detalhes Extras (quando não houver lista de mudanças estruturadas) -->
                          <div v-if="item.detalhes_extras && (!item.mudancas || item.mudancas.length === 0)" class="text-[11px] font-medium text-slate-600 pb-0.5">
                            {{ item.detalhes_extras }}
                          </div>

                          <!-- Justificativa clínica escrita -->
                          <div v-if="item.justificativa" class="flex items-start space-x-1.5 text-slate-800">
                            <span class="font-bold text-slate-600 text-[11px] shrink-0">💬 Justificativa:</span>
                            <span class="italic leading-relaxed break-words font-medium">{{ item.justificativa }}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

        </div>

        <!-- Rodapé do Modal -->
        <div class="px-6 py-3 bg-gray-100 border-t border-gray-200 flex justify-end shrink-0">
          <Button @click="fecharModalPaciente" variant="secondary">
            Fechar
          </Button>
        </div>
      </div>
    </div>

    <!-- Modal de Importação de Planilha Excel -->
    <ImportarPlanilhaPacientesModal
      :show="modalImportarAberto"
      @close="modalImportarAberto = false"
      @sucesso="onImportacaoSucesso"
    />

    <!-- Modal de Diagnóstico Comunicação Cirúrgica x Sistema LEC -->
    <DiagnosticoSincroniaLecModal
      :show="modalDiagnosticoLecAberto"
      @close="modalDiagnosticoLecAberto = false"
      @sincronizado="carregarDados"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { useRouter } from 'vue-router';
import { useToast } from 'vue-toastification';
import { 
  UserGroupIcon, 
  ClipboardDocumentListIcon, 
  DocumentArrowUpIcon,
  ArrowsRightLeftIcon,
  ClockIcon,
  ChevronDownIcon,
  ChevronUpIcon
} from '@heroicons/vue/24/outline';
import api from '../services/api';
import Card from '../components/Card.vue';
import LoadingIndicator from '../components/LoadingIndicator.vue';
import { usePerfisStore } from '../stores/perfis';
import ImportarPlanilhaPacientesModal from '../components/ImportarPlanilhaPacientesModal.vue';
import DiagnosticoSincroniaLecModal from '../components/DiagnosticoSincroniaLecModal.vue';
import Pagination from '../components/Pagination.vue';
import { formatarNomeProcedimento, extrairNomeBaseProcedimento, desduplicarProcedimentos } from '../utils/procedimentoHelper';
import { fetchProcedimentosAghuPorEspecialidade } from '../utils/especialidadeAghuMap';

const router = useRouter();
const toast = useToast();
const perfisStore = usePerfisStore();

watch(
  [() => perfisStore.perfis.length, () => perfisStore.perfilAtivo, () => perfisStore.acessoMenusLecPermitido],
  ([qtd, perfil, permitido]) => {
    if (qtd > 0 && perfil?.tipo === 'ESPECIALIDADE' && !permitido) {
      router.replace('/historico');
    }
  },
  { immediate: true }
);

const paginaAtual = ref(1);
const itensPorPagina = ref(50);

const podeImportarPlanilha = computed(() => {
  const p = perfisStore.perfilAtivo;
  if (!p) return false;
  // Apenas perfis ADMIN ou GESTÃO LEC podem importar planilhas ou acessar o diagnóstico (nenhuma especialidade pode)
  if (p.tipo === 'ESPECIALIDADE') return false;
  return p.tipo === 'ADMIN' || p.tipo === 'GESTAO_LEC' || p.nome === 'Gestão LEC' || p.nome === 'GESTAO_LEC' || p.id === 'GESTAO_LEC';
});

const modalImportarAberto = ref(false);
const modalDiagnosticoLecAberto = ref(false);

function onImportacaoSucesso(resultado: any) {
  toast.success(`Planilha importada com sucesso! ${resultado.solicitacoes_criadas} solicitações criadas.`);
  carregarDados();
}

const basePacientes = ref<any[]>([]);
const solicitacoes = ref<any[]>([]);
const loading = ref(false);

const buscaProntuario = ref('');
const filtroEspecialidade = ref('');
const filtroProcedimento = ref('');
const filtroMedico = ref('');
const filtroCategorizacao = ref('');
const filtroJudicializado = ref('');
const filtroSwalis = ref('');
const filtroApenasUmProcedimento = ref(false);
const filtroApenasMultiplos = ref(false);
const filtroApenasProcedimentoDuplicado = ref(false);
const filtroApenasUmaEspecialidade = ref(false);
const filtroApenasMultiplasEspecialidades = ref(false);
const usuarios = ref<any[]>([]);
const categorizacoes = ref<any[]>([]);

const normalizeEsp = (e?: string) => {
  if (!e) return '';
  const n = e.normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim().toUpperCase();
  if (['CIRURGIA GERAL', 'CIRURGIA_GERAL', 'APARELHO DIGESTIVO', 'APARELHO_DIGESTIVO', 'CIRURGIA DO APARELHO DIGESTIVO', 'PROCTOLOGIA'].includes(n)) return 'GERAL';
  return n;
};

const isSameSpecialty = (e1?: string, e2?: string) => {
  if (!e1 || !e2) return false;
  return normalizeEsp(e1) === normalizeEsp(e2);
};

const isBucoMaxiloEsp = (esp?: string) => {
  if (!esp) return false;
  return normalizeEsp(esp).includes('BUCOMAXILO');
};

const espSelecionada = computed(() => {
  if (perfisStore.perfilAtivo?.tipo === 'ESPECIALIDADE' && (perfisStore.perfilAtivo.especialidade || perfisStore.perfilAtivo.nome)) {
    return normalizeEsp(perfisStore.perfilAtivo.especialidade || perfisStore.perfilAtivo.nome);
  }
  return normalizeEsp(filtroEspecialidade.value);
});

const isBucoEspecialidade = computed(() => {
  return isBucoMaxiloEsp(espSelecionada.value);
});

const especialidades = computed(() => {
  const listaSet = new Set<string>();

  // 1. Perfis cadastrados
  for (const p of perfisStore.perfis) {
    if (p.tipo === 'ESPECIALIDADE' || (p.especialidade && p.tipo !== 'ADMIN' && p.tipo !== 'GESTAO_LEC')) {
      const norm = normalizeEsp(p.especialidade || p.nome);
      if (norm) listaSet.add(norm);
    }
  }

  // 2. Perfil ativo se for especialidade (garante que a opção do perfil selecionado sempre exista no dropdown)
  if (perfisStore.perfilAtivo?.tipo === 'ESPECIALIDADE') {
    const normAtivo = normalizeEsp(perfisStore.perfilAtivo.especialidade || perfisStore.perfilAtivo.nome);
    if (normAtivo) listaSet.add(normAtivo);
  }

  // 3. Especialidades presentes nos procedimentos ativos dos pacientes
  for (const pac of todosPacientesMap.value.values()) {
    for (const proc of pac.procedimentos || []) {
      if (proc.especialidade && proc.especialidade !== '—' && proc.especialidade !== 'Não informado') {
        const norm = normalizeEsp(proc.especialidade);
        if (norm) listaSet.add(norm);
      }
    }
  }

  return Array.from(listaSet).sort((a, b) => a.localeCompare(b, 'pt-BR'));
});

const medicosOpcoes = computed(() => {
  const esp = espSelecionada.value;
  if (!esp) return [];

  const norm = (str: string) => str.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

  // Encontra perfis da especialidade cirúrgica selecionada
  const perfisEspIds = new Set(
    perfisStore.perfis
      .filter(p => p.tipo === 'ESPECIALIDADE' && isSameSpecialty(p.especialidade || p.nome, esp))
      .map(p => p.id)
  );

  const medicosSet = new Set<string>();

  // 1. Médicos / Dentistas da tabela de usuários associados ao perfil da especialidade
  const isBuco = isBucoMaxiloEsp(esp);
  for (const u of usuarios.value) {
    const perfMatch = perfisEspIds.has(u.perfil_id);
    const espMatch = isSameSpecialty(u.especialidade, esp);
    const isProfissional = isBuco
      ? (u.funcao === 'Dentista' || u.funcao === 'Médico' || (u.funcao && (u.funcao.toLowerCase().includes('dentista') || u.funcao.toLowerCase().includes('médico'))))
      : (u.funcao === 'Médico' || (u.funcao && u.funcao.toLowerCase().includes('médico')));

    if ((perfMatch || espMatch) && isProfissional && u.nome) {
      medicosSet.add(u.nome.trim().toUpperCase());
    }
  }

  // 2. Médicos presentes em solicitações/pacientes para essa especialidade (resolvendo username para nome completo se necessário)
  for (const s of solicitacoes.value) {
    if (isSameSpecialty(s.especialidade, esp) && s.medico_responsavel) {
      const val = s.medico_responsavel.trim();
      if (val !== 'Não informado' && val !== '—') {
        const valNorm = norm(val);
        const userMatch = usuarios.value.find(u => {
          if (!u) return false;
          const uNameNorm = u.nome ? norm(u.nome) : '';
          const uUserNorm = u.username ? norm(u.username) : '';
          return uUserNorm === valNorm || uNameNorm === valNorm || (valNorm.length > 5 && uNameNorm.includes(valNorm)) || (uNameNorm.length > 5 && valNorm.includes(uNameNorm));
        });

        if (userMatch && userMatch.nome) {
          medicosSet.add(userMatch.nome.trim().toUpperCase());
        } else if (!val.includes('.')) {
          // Se não tiver ponto (padrão de username ebserh como nome.sobrenome), considera como nome
          medicosSet.add(val.toUpperCase());
        }
      }
    }
  }

  return Array.from(medicosSet).sort((a, b) => a.localeCompare(b, 'pt-BR'));
});

// Categorias do médico selecionado no filtro
const categoriasDoMedicoFiltro = computed(() => {
  const med = (filtroMedico.value || '').trim().toUpperCase();
  const esp = (espSelecionada.value || '').trim().toUpperCase();
  if (!med || !esp) return [];

  const found = categorizacoes.value.find(c =>
    isSameSpecialty(c.especialidade, esp) && (c.medico === med || med.includes(c.medico) || c.medico.includes(med))
  );
  return found ? (found.categorias || []) : [];
});

watch([espSelecionada, filtroMedico], () => {
  filtroCategorizacao.value = '';
});

const procedimentosAghuMap = ref<Record<string, string[]>>({});
const carregandoProcedimentos = ref(false);

watch(espSelecionada, async (newEsp) => {
  filtroProcedimento.value = '';
  filtroMedico.value = '';
  if (!newEsp) return;

  const espTrim = newEsp.trim();
  if (!procedimentosAghuMap.value[espTrim]) {
    carregandoProcedimentos.value = true;
    try {
      const procs = await fetchProcedimentosAghuPorEspecialidade(espTrim);
      if (procs.length > 0) {
        procedimentosAghuMap.value[espTrim] = procs;
      }
    } catch (err) {
      console.error(`Erro ao buscar procedimentos do AGHU para ${espTrim}:`, err);
    } finally {
      carregandoProcedimentos.value = false;
    }
  }
}, { immediate: true });

watch(filtroApenasUmProcedimento, (val) => {
  if (val) {
    filtroApenasMultiplos.value = false;
    filtroApenasProcedimentoDuplicado.value = false;
  }
});

watch(filtroApenasMultiplos, (val) => {
  if (val) {
    filtroApenasUmProcedimento.value = false;
    filtroApenasProcedimentoDuplicado.value = false;
  }
});

watch(filtroApenasProcedimentoDuplicado, (val) => {
  if (val) {
    filtroApenasUmProcedimento.value = false;
    filtroApenasMultiplos.value = false;
  }
});

watch(filtroApenasUmaEspecialidade, (val) => {
  if (val) filtroApenasMultiplasEspecialidades.value = false;
});

watch(filtroApenasMultiplasEspecialidades, (val) => {
  if (val) filtroApenasUmaEspecialidade.value = false;
});

const isGenericPlaceholderProc = (procName?: string) => {
  if (!procName) return true;
  return /^PROCEDIMENTO\s+\d+(\s*\(ID\s*\d+\))?$/i.test(procName.trim());
};

const procedimentosOpcoes = computed(() => {
  const esp = espSelecionada.value;
  if (!esp) return [];

  let listFromAghu: string[] = [];
  for (const [key, list] of Object.entries(procedimentosAghuMap.value)) {
    if (isSameSpecialty(key, esp)) {
      listFromAghu = list;
      break;
    }
  }

  const extraProcs: string[] = [];

  for (const pac of todosPacientesMap.value.values()) {
    for (const proc of pac.procedimentos || []) {
      if (isSameSpecialty(proc.especialidade, esp) && proc.procedimento && !isGenericPlaceholderProc(proc.procedimento)) {
        extraProcs.push(proc.procedimento);
      }
    }
  }

  const raw = [...listFromAghu.filter(p => !isGenericPlaceholderProc(p)), ...extraProcs];
  return desduplicarProcedimentos(raw);
});

watch(
  [
    () => perfisStore.perfilAtivo?.id,
    () => perfisStore.perfilAtivo?.tipo,
    () => perfisStore.perfilAtivo?.especialidade,
    () => perfisStore.perfilAtivo?.nome
  ],
  ([id, tipo, especialidade, nome], oldVals) => {
    if (oldVals && oldVals[0] === id && oldVals[1] === tipo && oldVals[2] === especialidade && oldVals[3] === nome) {
      return;
    }
    if (tipo === 'ESPECIALIDADE' && (especialidade || nome)) {
      filtroEspecialidade.value = normalizeEsp(especialidade || nome);
    } else {
      filtroEspecialidade.value = '';
    }
  },
  { immediate: true }
);

const carregarDados = async () => {
  loading.value = true;
  try {
    const [pacRes, solRes, usrRes, catRes] = await Promise.all([
      api.get('/api/pacientes'),
      api.get('/api/solicitacoes'),
      api.get('/api/usuarios'),
      api.get('/api/categorizacoes-profissionais'),
      perfisStore.fetchPerfis()
    ]);
    basePacientes.value = pacRes.data;
    solicitacoes.value = (solRes.data || []).filter((s: any) => {
      const rawCod = s.codigo_paciente ?? s.codigo ?? s.prontuario ?? '';
      const codStr = String(rawCod).trim();
      const procStr = String(s.procedimento || '').toLowerCase().trim();
      const origStr = String(s.origem_menu || '').toLowerCase().trim();
      const tipoStr = String(s.tipo || '').toUpperCase().trim();
      if (
        codStr === '0' ||
        codStr === '' ||
        procStr.startsWith('perfil:') ||
        origStr === 'perfis' ||
        origStr === 'usuários' ||
        origStr === 'usuarios' ||
        tipoStr.includes('PERFIL') ||
        tipoStr.includes('USUARIO')
      ) {
        return false;
      }
      return true;
    });
    usuarios.value = usrRes.data;
    categorizacoes.value = catRes.data || [];
  } catch (error) {
    toast.error('Erro ao obter os dados dos pacientes.');
  } finally {
    loading.value = false;
  }
};

const norm = (str?: string) => str ? str.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim() : '';

const formatarData = (dataStr: string) => {
  if (!dataStr || dataStr === '—') return '—';
  try {
    const apenasData = dataStr.includes('T') ? dataStr.split('T')[0] : dataStr.split(' ')[0];
    const partes = apenasData.split('-');
    if (partes.length === 3) {
      const [ano, mes, dia] = partes;
      return `${dia}/${mes}/${ano}`;
    }
    return dataStr;
  } catch (e) {
    return dataStr;
  }
};

const formatarDataHora = (dataStr?: string) => {
  if (!dataStr || dataStr === '—' || dataStr === 'Não informado') return '—';
  try {
    const cleaned = String(dataStr).trim().replace('T', ' ');
    const parts = cleaned.split(' ');
    const dataPart = parts[0];
    const horaPart = parts[1] || '';

    let dia = '', mes = '', ano = '';
    if (dataPart.includes('-')) {
      const p = dataPart.split('-');
      if (p[0].length === 4) {
        [ano, mes, dia] = p;
      } else {
        [dia, mes, ano] = p;
      }
    } else if (dataPart.includes('/')) {
      const p = dataPart.split('/');
      if (p[0].length === 4) {
        [ano, mes, dia] = p;
      } else {
        [dia, mes, ano] = p;
      }
    } else {
      return dataStr;
    }

    let horaFormatada = '';
    if (horaPart) {
      const hParts = horaPart.split(':');
      if (hParts.length >= 2) {
        horaFormatada = `${hParts[0].padStart(2, '0')}:${hParts[1].padStart(2, '0')}`;
      }
    }

    const dataFormatada = `${dia.padStart(2, '0')}/${mes.padStart(2, '0')}/${ano}`;
    return horaFormatada ? `${dataFormatada} ${horaFormatada}` : dataFormatada;
  } catch (e) {
    return dataStr;
  }
};

const getSwalisPriorityRank = (swalisVal?: string): number => {
  if (!swalisVal) return 99;
  const clean = String(swalisVal).trim().toUpperCase();
  switch (clean) {
    case 'A1': return 1;
    case 'A2': return 2;
    case 'B':  return 3;
    case 'C':  return 4;
    case 'D':  return 5;
    default:   return 99;
  }
};

const parseDataHoraSort = (dStr?: string): number => {
  if (!dStr || dStr === '—' || dStr === 'Não informado') return Infinity;
  try {
    const cleaned = String(dStr).trim().replace('T', ' ');
    const parts = cleaned.split(' ');
    const dataPart = parts[0];
    const horaPart = parts[1] || '00:00:00';

    let ano = 9999, mes = 12, dia = 31;
    if (dataPart.includes('-')) {
      const p = dataPart.split('-');
      if (p[0].length === 4) {
        ano = parseInt(p[0], 10);
        mes = parseInt(p[1], 10);
        dia = parseInt(p[2], 10);
      } else {
        dia = parseInt(p[0], 10);
        mes = parseInt(p[1], 10);
        ano = parseInt(p[2], 10);
      }
    } else if (dataPart.includes('/')) {
      const p = dataPart.split('/');
      if (p[0].length === 4) {
        ano = parseInt(p[0], 10);
        mes = parseInt(p[1], 10);
        dia = parseInt(p[2], 10);
      } else {
        dia = parseInt(p[0], 10);
        mes = parseInt(p[1], 10);
        ano = parseInt(p[2], 10);
      }
    } else {
      const dt = new Date(cleaned);
      if (!isNaN(dt.getTime())) return dt.getTime();
      return Infinity;
    }

    const hParts = horaPart.split(':');
    const hh = parseInt(hParts[0], 10) || 0;
    const mm = parseInt(hParts[1], 10) || 0;
    const ss = parseInt(hParts[2], 10) || 0;

    const dt = new Date(ano, mes - 1, dia, hh, mm, ss);
    return isNaN(dt.getTime()) ? Infinity : dt.getTime();
  } catch (e) {
    return Infinity;
  }
};

const calcularTempoStandbyRestante = (tempoOriginal: number | null, dataStr?: string) => {
  if (!tempoOriginal || tempoOriginal <= 0) return null;
  if (!dataStr) return tempoOriginal;
  try {
    const dataInicio = new Date(dataStr.includes('T') ? dataStr : dataStr.replace(' ', 'T'));
    if (isNaN(dataInicio.getTime())) return tempoOriginal;
    const agora = new Date();
    const diffMs = agora.getTime() - dataInicio.getTime();
    const diffDias = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    if (diffDias <= 0) return tempoOriginal;
    return Math.max(0, tempoOriginal - diffDias);
  } catch (e) {
    return tempoOriginal;
  }
};

const getStatusBadgeClass = (status: string, _tempo?: number | null) => {
  if (status === 'STANDBY') {
    return 'px-2 py-0.5 rounded text-[10px] font-bold bg-purple-100 text-purple-800 border border-purple-200';
  }
  return 'px-2 py-0.5 rounded text-[10px] font-bold bg-green-100 text-green-800 border border-green-200';
};

const getStatusLabel = (status: string, tempo: number | null) => {
  if (status === 'STANDBY') {
    return `Standby (${tempo !== null && tempo !== undefined ? tempo : '—'}d)`;
  }
  return 'Ativo na fila';
};

const getSwalisLabel = (code: string) => {
  switch (code) {
    case 'A1': return 'A1 - Prioridade máxima';
    case 'A2': return 'A2 - Prioridade alta';
    case 'B':  return 'B - Prioridade média';
    case 'C':  return 'C - Prioridade baixa';
    case 'D':  return 'D - Prioridade mínima';
    default:   return code || '—';
  }
};

const getSwalisClass = (Swalis: string) => {
  switch (Swalis) {
    case 'A1': return 'text-red-700 font-bold bg-red-50 px-1.5 py-0.5 rounded';
    case 'A2': return 'text-orange-700 font-bold bg-orange-50 px-1.5 py-0.5 rounded';
    case 'B':  return 'text-yellow-700 font-bold bg-yellow-50 px-1.5 py-0.5 rounded';
    case 'C':  return 'text-blue-700 font-bold bg-blue-50 px-1.5 py-0.5 rounded';
    case 'D':  return 'text-gray-700 font-medium';
    default:   return 'text-gray-700 font-medium';
  }
};

const resolverMedicoNome = (med: string) => {
  if (!med || med === 'Não informado' || med === '—') return med || 'Não informado';
  const clean = med.trim();
  if (!clean) return 'Não informado';

  const cleanNorm = norm(clean);
  const userMatch = usuarios.value.find(u => {
    if (!u) return false;
    const uNameNorm = u.nome ? norm(u.nome) : '';
    const uUserNorm = u.username ? norm(u.username) : '';
    return uUserNorm === cleanNorm || uNameNorm === cleanNorm || (cleanNorm.length > 5 && uNameNorm.includes(cleanNorm)) || (uNameNorm.length > 5 && cleanNorm.includes(uNameNorm));
  });

  const finalName = userMatch?.nome?.trim() || clean;
  return finalName && finalName !== 'Não informado' && finalName !== '—' ? finalName.toUpperCase() : finalName;
};

const isNomeSocial = (nome?: string, flag?: boolean) => {
  return Boolean(flag || (nome && String(nome).toLowerCase().includes('(nome social)')));
};

// 1. Mapa mestre com todos os pacientes e TODOS os seus procedimentos (sem filtros)
const todosPacientesMap = computed(() => {
  const pacMap = new Map<string, any>();
  
  for (const p of basePacientes.value) {
    const cod = String(p.codigo);
    pacMap.set(cod, {
      codigo: cod,
      nome: p.nome,
      possui_nome_social: Boolean(p.possui_nome_social || isNomeSocial(p.nome)),
      dt_nascimento: p.dt_nascimento,
      nome_mae: p.nome_mae,
      procedimentos: []
    });
  }

  const approvedSolics = solicitacoes.value
    .filter(s => s.status === 'APROVADO' && s.evento_tipo !== 'RESPOSTA' && !s.is_resposta)
    .sort((a, b) => a.data_criacao.localeCompare(b.data_criacao));

  for (const s of approvedSolics) {
    const cod = String(s.codigo_paciente);
    let pac = pacMap.get(cod);
    if (!pac) {
      const baseMatch = basePacientes.value.find((bp: any) => String(bp.codigo) === cod || bp.nome?.toLowerCase().trim() === s.nome_paciente?.toLowerCase().trim());
      const nomeFinal = (baseMatch?.nome && !String(baseMatch.nome).startsWith('Paciente #')) ? baseMatch.nome : s.nome_paciente;
      pac = {
        codigo: cod,
        nome: nomeFinal,
        possui_nome_social: Boolean(baseMatch?.possui_nome_social || s.possui_nome_social || isNomeSocial(nomeFinal)),
        dt_nascimento: s.dt_nascimento || s.data_nascimento || baseMatch?.dt_nascimento || '—',
        nome_mae: s.nome_mae || baseMatch?.nome_mae || '—',
        procedimentos: []
      };
      pacMap.set(cod, pac);
    } else {
      if ((!pac.dt_nascimento || pac.dt_nascimento === '—') && (s.dt_nascimento || s.data_nascimento)) {
        pac.dt_nascimento = s.dt_nascimento || s.data_nascimento;
      }
      if ((!pac.nome_mae || pac.nome_mae === '—') && s.nome_mae) {
        pac.nome_mae = s.nome_mae;
      }
      if (s.nome_paciente && (pac.nome.startsWith('Paciente #') || (!pac.possui_nome_social && (s.possui_nome_social || isNomeSocial(s.nome_paciente))))) {
        pac.nome = s.nome_paciente;
        pac.possui_nome_social = Boolean(s.possui_nome_social || isNomeSocial(s.nome_paciente));
      }
    }

    if (s.tipo === 'INSERIR') {
      pac.procedimentos.push({
        id: s.id,
        especialidade: normalizeEsp(s.especialidade),
        procedimento: s.procedimento,
        judicializado: s.judicializado || 'Não',
        Swalis: s.swalis || s.swallis || s.Swalis || s.Swallis || '—',
        data_insercao: s.data_criacao || '—',
        medico_responsavel: resolverMedicoNome(s.medico_responsavel),
        status: 'ATIVO',
        tempo_standby: null,
        categorizacao: s.categorizacao || '',
        lateralidade: s.lateralidade || 'Indefinida'
      });
    } else if (s.tipo === 'EDITAR') {
      const targetProcName = s.procedimento_anterior || s.procedimento;
      const targetEspName = s.especialidade_anterior || s.especialidade;
      const sAlvoId = s.procedimento_alvo_id ? String(s.procedimento_alvo_id).trim() : '';
      let proc = sAlvoId ? pac.procedimentos.find((p: any) => String(p.id) === sAlvoId) : null;
      if (!proc) {
        proc = pac.procedimentos.find((p: any) => (s.id && p.id === s.id) || (isSameSpecialty(p.especialidade, targetEspName) && p.procedimento === targetProcName));
      }
      if (proc) {
        proc.procedimento = s.procedimento;
        proc.especialidade = normalizeEsp(s.especialidade) || proc.especialidade;
        proc.judicializado = s.judicializado || 'Não';
        const novoSwalis = s.swalis || s.swallis || s.Swalis || s.Swallis || '';
        proc.Swalis = novoSwalis || proc.Swalis || '—';
        proc.medico_responsavel = resolverMedicoNome(s.medico_responsavel);
        proc.categorizacao = s.categorizacao !== undefined ? (s.categorizacao || '') : (proc.categorizacao || '');
        proc.lateralidade = s.lateralidade !== undefined ? (s.lateralidade || 'Indefinida') : (proc.lateralidade || 'Indefinida');
        if (!proc.data_insercao || proc.data_insercao === '—') {
          proc.data_insercao = s.data_criacao || '—';
        }
      }
    } else if (s.tipo === 'EXCLUIR') {
      const targetEspName = s.especialidade_anterior || s.especialidade;
      const sAlvoId = s.procedimento_alvo_id ? String(s.procedimento_alvo_id).trim() : '';
      let idx = sAlvoId ? pac.procedimentos.findIndex((p: any) => String(p.id) === sAlvoId) : -1;
      if (idx === -1) {
        idx = pac.procedimentos.findIndex((p: any) => (s.id && p.id === s.id) || (isSameSpecialty(p.especialidade, targetEspName) && p.procedimento === s.procedimento));
      }
      if (idx !== -1) {
        pac.procedimentos.splice(idx, 1);
      }
    } else if (s.tipo === 'STANDBY') {
      const targetEspName = s.especialidade_anterior || s.especialidade;
      const sAlvoId = s.procedimento_alvo_id ? String(s.procedimento_alvo_id).trim() : '';
      let proc = sAlvoId ? pac.procedimentos.find((p: any) => String(p.id) === sAlvoId) : null;
      if (!proc) {
        proc = pac.procedimentos.find((p: any) => (s.id && p.id === s.id) || (isSameSpecialty(p.especialidade, targetEspName) && p.procedimento === s.procedimento));
      }
      if (proc) {
        proc.status = 'STANDBY';
        proc.tempo_standby = calcularTempoStandbyRestante(s.tempo_standby || null, s.data_acao || s.data_criacao);
      }
    } else if (s.tipo === 'CANCELAR_STANDBY') {
      const targetEspName = s.especialidade_anterior || s.especialidade;
      const sAlvoId = s.procedimento_alvo_id ? String(s.procedimento_alvo_id).trim() : '';
      let proc = sAlvoId ? pac.procedimentos.find((p: any) => String(p.id) === sAlvoId) : null;
      if (!proc) {
        proc = pac.procedimentos.find((p: any) => (s.id && p.id === s.id) || (isSameSpecialty(p.especialidade, targetEspName) && p.procedimento === s.procedimento));
      }
      if (proc) {
        proc.status = 'ATIVO';
        proc.tempo_standby = null;
      }
    }
  }

  // Fallback para pacientes sem solicitações mas com procedimento na base
  for (const pac of pacMap.values()) {
    if (pac.procedimentos.length === 0) {
      const baseMatch = basePacientes.value.find((bp: any) => String(bp.codigo) === pac.codigo);
      if (baseMatch && baseMatch.procedimento) {
        pac.procedimentos.push({
          especialidade: normalizeEsp(baseMatch.especialidade),
          procedimento: baseMatch.procedimento,
          judicializado: 'Não',
          Swalis: baseMatch.swalis || baseMatch.swallis || '—',
          data_insercao: baseMatch.data_hora_inicio || '—',
          medico_responsavel: resolverMedicoNome(baseMatch.medico_responsavel),
          status: 'ATIVO',
          tempo_standby: null,
          categorizacao: baseMatch.categorizacao || '',
          lateralidade: baseMatch.lateralidade || 'Indefinida'
        });
      }
    }

    // Ordena os procedimentos de cada paciente também pelos critérios clínicos
    pac.procedimentos.sort((a: any, b: any) => {
      const rankA = getSwalisPriorityRank(a.Swalis || a.swalis || a.swallis);
      const rankB = getSwalisPriorityRank(b.Swalis || b.swalis || b.swallis);
      if (rankA !== rankB) return rankA - rankB;

      const timeA = parseDataHoraSort(a.data_insercao);
      const timeB = parseDataHoraSort(b.data_insercao);
      if (timeA !== timeB) return timeA - timeB;

      const procA = (a.procedimento || '').trim();
      const procB = (b.procedimento || '').trim();
      return procA.localeCompare(procB, 'pt-BR');
    });
  }

  return pacMap;
});

// 2. Lista de pacientes filtrados para a tabela principal
const pacientesProcessados = computed(() => {
  const pacMap = todosPacientesMap.value;

  // Se o perfil ativo for ESPECIALIDADE, filtra obrigatoriamente essa especialidade tanto para o paciente quanto para os procedimentos
  const espAtiva = (perfisStore.perfilAtivo?.tipo === 'ESPECIALIDADE' && (perfisStore.perfilAtivo?.especialidade || perfisStore.perfilAtivo?.nome))
    ? normalizeEsp(perfisStore.perfilAtivo.especialidade || perfisStore.perfilAtivo.nome)
    : (filtroEspecialidade.value ? normalizeEsp(filtroEspecialidade.value) : null);

  return Array.from(pacMap.values())
    .map(pac => {
      // Clona o array de procedimentos para não alterar o objeto mestre
      let procs = [...pac.procedimentos];

      if (espAtiva) {
        procs = procs.filter((p: any) => isSameSpecialty(p.especialidade, espAtiva));
      }

      if (filtroProcedimento.value) {
        const procFiltroNorm = formatarNomeProcedimento(filtroProcedimento.value);
        procs = procs.filter((p: any) => p.procedimento && formatarNomeProcedimento(p.procedimento) === procFiltroNorm);
      }

      if (filtroMedico.value) {
        const medicoSelecionado = filtroMedico.value.toUpperCase().trim();
        const medicoNorm = norm(medicoSelecionado);

        procs = procs.filter((p: any) => {
          if (!p.medico_responsavel) return false;
          const mUpper = p.medico_responsavel.toUpperCase().trim();
          const mNorm = norm(mUpper);
          return mUpper === medicoSelecionado || mNorm === medicoNorm;
        });
      }

      if (filtroCategorizacao.value) {
        if (filtroCategorizacao.value === 'SEM_CATEGORIZACAO') {
          procs = procs.filter((p: any) => !p.categorizacao || p.categorizacao.trim() === '');
        } else {
          procs = procs.filter((p: any) => p.categorizacao && p.categorizacao.trim() === filtroCategorizacao.value.trim());
        }
      }

      if (filtroJudicializado.value) {
        procs = procs.filter((p: any) => (p.judicializado || 'Não') === filtroJudicializado.value);
      }

      if (filtroSwalis.value) {
        procs = procs.filter((p: any) => {
          const sw = (p.Swalis || p.swalis || p.swallis || '—').trim();
          if (filtroSwalis.value === 'NENHUM') {
            return sw === '—' || sw === '' || sw === 'Não informado';
          }
          return sw === filtroSwalis.value;
        });
      }

      // Total de especialidades únicas e procedimentos totais do paciente no sistema completo
      const todasEspecialidades = new Set(pac.procedimentos.map((p: any) => (p.especialidade || '').trim()).filter(Boolean));

      // Identifica chaves de procedimentos que ocorrem 2 ou mais vezes no paciente
      const contagemProcedimentos = new Map<string, number>();
      for (const p of pac.procedimentos) {
        const nomeNorm = extrairNomeBaseProcedimento(formatarNomeProcedimento(p.procedimento || ''));
        if (nomeNorm) {
          contagemProcedimentos.set(nomeNorm, (contagemProcedimentos.get(nomeNorm) || 0) + 1);
        }
      }
      const chavesDuplicadas = new Set<string>();
      for (const [chave, cont] of contagemProcedimentos.entries()) {
        if (cont >= 2) {
          chavesDuplicadas.add(chave);
        }
      }

      // Se houver especialidade ativa, verifica se a lista de procedimentos filtrados contém o procedimento duplicado
      let temProcedimentoDuplicado = false;
      if (chavesDuplicadas.size > 0) {
        if (espAtiva) {
          temProcedimentoDuplicado = procs.some((p: any) => {
            const k = extrairNomeBaseProcedimento(formatarNomeProcedimento(p.procedimento || ''));
            return chavesDuplicadas.has(k);
          });
        } else {
          temProcedimentoDuplicado = true;
        }
      }

      return {
        ...pac,
        procedimentos: procs,
        totalProcedimentosGerais: pac.procedimentos.length,
        totalEspecialidadesGerais: todasEspecialidades.size,
        temProcedimentoDuplicado
      };
    })
    .filter(pac => {
      if (pac.procedimentos.length === 0) return false;
      
      // Filtro para procedimentos (1, múltiplos ou duplicados)
      if (filtroApenasUmProcedimento.value && pac.totalProcedimentosGerais !== 1) return false;
      if (filtroApenasMultiplos.value && pac.totalProcedimentosGerais <= 1) return false;
      if (filtroApenasProcedimentoDuplicado.value && !pac.temProcedimentoDuplicado) return false;

      // Filtro para especialidades (1 ou múltiplas)
      if (filtroApenasUmaEspecialidade.value && pac.totalEspecialidadesGerais !== 1) return false;
      if (filtroApenasMultiplasEspecialidades.value && pac.totalEspecialidadesGerais <= 1) return false;

      let matchBusca = true;
      if (buscaProntuario.value) {
        const query = buscaProntuario.value.toLowerCase();
        matchBusca = pac.codigo.includes(query) || pac.nome.toLowerCase().includes(query);
      }

      return matchBusca;
    });
});

const modalDetalhesAberto = ref(false);
const pacienteSelecionadoModal = ref<any | null>(null);

function obterMudancasEdicao(
  s: any,
  proc: any,
  pac: any,
  matchingSolics: any[]
): Array<{ campo: string; anterior: string; novo: string }> {
  const mudancas: Array<{ campo: string; anterior: string; novo: string }> = [];
  const jaAdicionados = new Set<string>();

  // 1. Tenta extrair primeiro de s.detalhes se contiver "->" ou "➔" (comum em ALTERACAO ou logs gravados)
  if (s.detalhes && (s.detalhes.includes('->') || s.detalhes.includes('➔'))) {
    let str = s.detalhes.replace(/Editou a solicitação #[a-zA-Z0-9_-]+\s*\(.*?\)\s*-\s*/, '');
    if (str.includes('Justificativa:')) {
      str = str.split('Justificativa:')[0].trim();
    }
    if (str.endsWith('.')) str = str.slice(0, -1).trim();

    const partes = str.split(';');
    for (const parte of partes) {
      const pTrim = parte.trim();
      if (!pTrim) continue;
      const match = pTrim.match(/^([^:]+):\s*(.*?)\s*(?:->|➔)\s*(.+)$/);
      if (match) {
        let campo = match[1].trim();
        const campoLower = campo.toLowerCase();
        if (campoLower === 'médico' && isBucoMaxiloEsp(s.especialidade || proc.especialidade)) {
          campo = 'Dentista Responsável';
        } else if (campoLower === 'médico') {
          campo = 'Médico Responsável';
        } else if (campoLower === 'swalis' || campoLower === 'prioridade') {
          campo = 'Swalis (Prioridade)';
        } else if (campoLower === 'categorização') {
          campo = 'Categorização Profissional';
        }

        const anterior = match[2].trim();
        const novo = match[3].trim();
        mudancas.push({ campo, anterior, novo });
        jaAdicionados.add(campo.toLowerCase());
        jaAdicionados.add(campoLower);
      }
    }
  }

  // 2. Compara campos estruturais da solicitação contra o estado imediatamente anterior
  const targetProc = (s.procedimento_anterior || s.procedimento || proc.procedimento || '').trim().toLowerCase();
  const espTarget = (s.especialidade || proc.especialidade || '').trim();
  const codStr = String(pac.codigo);

  // Busca o paciente correspondente na base inicial
  const pacienteBase = basePacientes.value.find((p: any) => 
    String(p.prontuario || p.codigo) === codStr &&
    (espTarget ? isSameSpecialty(p.especialidade, espTarget) : true) &&
    (targetProc ? (p.procedimento || '').toLowerCase().trim() === targetProc : true)
  ) || basePacientes.value.find((p: any) => String(p.prontuario || p.codigo) === codStr);

  const estadoAnt = {
    especialidade: pacienteBase ? pacienteBase.especialidade : (proc.especialidade || ''),
    procedimento: pacienteBase ? pacienteBase.procedimento : (proc.procedimento || ''),
    judicializado: pacienteBase ? (pacienteBase.judicializado || 'Não') : 'Não',
    swalis: pacienteBase ? (pacienteBase.swalis || pacienteBase.swallis || pacienteBase.Swalis || '') : '',
    medico_responsavel: pacienteBase ? (pacienteBase.medico_responsavel || '') : '',
    categorizacao: pacienteBase ? (pacienteBase.categorizacao || '') : '',
    lateralidade: pacienteBase ? (pacienteBase.lateralidade || 'Indefinida') : 'Indefinida'
  };

  // Aplica eventos aprovados anteriores em ordem cronológica
  const aprovadasAnteriores = (matchingSolics || [])
    .filter((prev: any) => 
      prev.status === 'APROVADO' && 
      prev.id !== s.id &&
      prev.data_criacao && s.data_criacao &&
      prev.data_criacao < s.data_criacao
    )
    .sort((a: any, b: any) => (a.data_criacao || '').localeCompare(b.data_criacao || ''));

  for (const prev of aprovadasAnteriores) {
    if (prev.tipo === 'INSERIR') {
      if (prev.especialidade) estadoAnt.especialidade = prev.especialidade;
      if (prev.procedimento) estadoAnt.procedimento = prev.procedimento;
      if (prev.judicializado) estadoAnt.judicializado = prev.judicializado || 'Não';
      if (prev.swalis || prev.swallis || prev.Swalis) estadoAnt.swalis = prev.swalis || prev.swallis || prev.Swalis || '';
      if (prev.medico_responsavel) estadoAnt.medico_responsavel = prev.medico_responsavel || '';
      if (prev.categorizacao !== undefined) estadoAnt.categorizacao = prev.categorizacao || '';
      if (prev.lateralidade !== undefined) estadoAnt.lateralidade = prev.lateralidade || 'Indefinida';
    } else if (prev.tipo === 'EDITAR') {
      if (prev.especialidade) estadoAnt.especialidade = prev.especialidade;
      if (prev.procedimento) estadoAnt.procedimento = prev.procedimento;
      if (prev.judicializado) estadoAnt.judicializado = prev.judicializado;
      const sw = prev.swalis || prev.swallis || prev.Swalis;
      if (sw) estadoAnt.swalis = sw;
      if (prev.medico_responsavel) estadoAnt.medico_responsavel = prev.medico_responsavel;
      if (prev.categorizacao !== undefined) estadoAnt.categorizacao = prev.categorizacao || '';
      if (prev.lateralidade !== undefined) estadoAnt.lateralidade = prev.lateralidade || 'Indefinida';
    }
  }

  if (s.procedimento_anterior) {
    estadoAnt.procedimento = s.procedimento_anterior;
  }
  if (s.especialidade_anterior) {
    estadoAnt.especialidade = s.especialidade_anterior;
  }

  // Procedimento
  if (!jaAdicionados.has('procedimento')) {
    const pAnt = (s.procedimento_anterior || estadoAnt.procedimento || '').trim();
    const pNovo = (s.procedimento || '').trim();
    if (pAnt && pNovo && pAnt.toLowerCase() !== pNovo.toLowerCase()) {
      mudancas.push({ campo: 'Procedimento', anterior: pAnt, novo: pNovo });
      jaAdicionados.add('procedimento');
    }
  }

  // Especialidade
  if (!jaAdicionados.has('especialidade')) {
    const eAnt = (estadoAnt.especialidade || '').trim();
    const eNovo = (s.especialidade || '').trim();
    if (eAnt && eNovo && !isSameSpecialty(eAnt, eNovo)) {
      mudancas.push({ campo: 'Especialidade', anterior: eAnt, novo: eNovo });
      jaAdicionados.add('especialidade');
    }
  }

  // Médico / Dentista Responsável
  const isBuco = isBucoMaxiloEsp(s.especialidade || proc.especialidade);
  const rotuloMedico = isBuco ? 'Dentista Responsável' : 'Médico Responsável';
  if (!jaAdicionados.has('médico responsável') && !jaAdicionados.has('dentista responsável') && !jaAdicionados.has('médico')) {
    const mAnt = (estadoAnt.medico_responsavel || '').trim();
    const mNovo = (s.medico_responsavel || '').trim();
    if (mAnt && mNovo && norm(mAnt) !== norm(mNovo)) {
      mudancas.push({ 
        campo: rotuloMedico, 
        anterior: resolverMedicoNome(mAnt) || mAnt, 
        novo: resolverMedicoNome(mNovo) || mNovo 
      });
      jaAdicionados.add('médico responsável');
    }
  }

  // Swalis
  if (!jaAdicionados.has('swalis') && !jaAdicionados.has('swalis (prioridade)') && !jaAdicionados.has('prioridade')) {
    const swAnt = (estadoAnt.swalis || '').trim();
    const swNovo = (s.swalis || s.swallis || s.Swalis || '').trim();
    if (swAnt && swNovo && swAnt.toUpperCase() !== swNovo.toUpperCase()) {
      mudancas.push({ campo: 'Swalis (Prioridade)', anterior: swAnt, novo: swNovo });
      jaAdicionados.add('swalis');
      jaAdicionados.add('swalis (prioridade)');
    }
  }

  // Lateralidade
  if (!jaAdicionados.has('lateralidade')) {
    const lAnt = (estadoAnt.lateralidade || 'Indefinida').trim();
    const lNovo = (s.lateralidade || 'Indefinida').trim();
    if (lAnt.toLowerCase() !== lNovo.toLowerCase()) {
      mudancas.push({ campo: 'Lateralidade', anterior: lAnt, novo: lNovo });
      jaAdicionados.add('lateralidade');
    }
  }

  // Judicializado
  if (!jaAdicionados.has('judicializado') && !jaAdicionados.has('judicialização')) {
    const jAnt = (estadoAnt.judicializado || 'Não').trim();
    const jNovo = (s.judicializado || 'Não').trim();
    if (jAnt.toLowerCase() !== jNovo.toLowerCase()) {
      mudancas.push({ campo: 'Judicializado', anterior: jAnt, novo: jNovo });
      jaAdicionados.add('judicializado');
    }
  }

  // Categorização Profissional
  if (!jaAdicionados.has('categorização') && !jaAdicionados.has('categorização profissional')) {
    const cAnt = (estadoAnt.categorizacao || '').trim();
    const cNovo = (s.categorizacao || '').trim();
    if (cNovo !== cAnt && (cNovo || cAnt)) {
      mudancas.push({ 
        campo: 'Categorização Profissional', 
        anterior: cAnt || 'Sem categorização', 
        novo: cNovo || 'Sem categorização' 
      });
      jaAdicionados.add('categorização');
      jaAdicionados.add('categorização profissional');
    }
  }

  return mudancas;
}

function gerarTimelineProcedimentosPaciente(pac: any) {
  if (!pac || !pac.procedimentos) return;

  const codStr = String(pac.codigo);
  const pacNomeNorm = norm(pac.nome);
  const solicsDoPaciente = solicitacoes.value.filter((s: any) => {
    const sCod = String(s.codigo_paciente || s.codigo || s.prontuario || '').trim();
    if (sCod && sCod === codStr) return true;
    const sNomeNorm = norm(s.nome_paciente);
    if (sNomeNorm && pacNomeNorm && (sNomeNorm === pacNomeNorm || (pacNomeNorm.length > 5 && sNomeNorm.includes(pacNomeNorm)))) {
      return true;
    }
    return false;
  });

  for (const proc of pac.procedimentos) {
    // Coleta histórico de nomes/aliases deste procedimento
    const procAliases = new Set<string>();
    if (proc.procedimento) procAliases.add(proc.procedimento.trim().toUpperCase());
    if (proc.id) {
      const originSolic = solicsDoPaciente.find((s: any) => s.id === proc.id);
      if (originSolic?.procedimento) procAliases.add(originSolic.procedimento.trim().toUpperCase());
      if (originSolic?.procedimento_anterior) procAliases.add(originSolic.procedimento_anterior.trim().toUpperCase());
    }

    // Expande aliases transitivamente por solicitações de EDITAR na mesma especialidade
    let changed = true;
    let maxLoops = 5;
    while (changed && maxLoops > 0) {
      changed = false;
      maxLoops--;
      for (const s of solicsDoPaciente) {
        if (!isSameSpecialty(s.especialidade, proc.especialidade)) continue;
        const pCurrent = s.procedimento ? s.procedimento.trim().toUpperCase() : '';
        const pAnterior = s.procedimento_anterior ? s.procedimento_anterior.trim().toUpperCase() : '';
        if (pCurrent && procAliases.has(pCurrent) && pAnterior && !procAliases.has(pAnterior)) {
          procAliases.add(pAnterior);
          changed = true;
        }
        if (pAnterior && procAliases.has(pAnterior) && pCurrent && !procAliases.has(pCurrent)) {
          procAliases.add(pCurrent);
          changed = true;
        }
      }
    }

    // IDs de outros procedimentos deste mesmo paciente para evitar vazamento em duplicidades
    const otherProcIds = new Set(
      pac.procedimentos
        .filter((p: any) => p !== proc && p.id)
        .map((p: any) => String(p.id))
    );

    const matchingSolics = solicsDoPaciente.filter((s: any) => {
      if (!isSameSpecialty(s.especialidade, proc.especialidade)) return false;
      
      // Se a solicitação pertence explicitamente a outro procedimento diferente deste
      if (s.id && otherProcIds.has(String(s.id))) return false;
      for (const oId of otherProcIds) {
        if (s.detalhes && s.detalhes.includes(`#${oId}`)) return false;
      }

      if (proc.id && s.id === proc.id) return true;
      if (proc.id && s.detalhes && s.detalhes.includes(`#${proc.id}`)) return true;

      const sProc = s.procedimento ? s.procedimento.trim().toUpperCase() : '';
      const sProcAnt = s.procedimento_anterior ? s.procedimento_anterior.trim().toUpperCase() : '';

      if (sProc && procAliases.has(sProc)) return true;
      if (sProcAnt && procAliases.has(sProcAnt)) return true;

      return false;
    });

    const timelineItems: any[] = [];

    for (const s of matchingSolics) {
      const dataEvento = s.data_criacao || s.data_acao || '—';
      const usuarioExecutor = s.usuario || s.perfil_executor || 'Sistema';
      const perfilExecutor = s.perfil_executor || '';

      const isImportacao = s.evento_tipo === 'EXECUCAO' || 
        (s.id && String(s.id).startsWith('SOL-FILA-')) || 
        (s.detalhes && String(s.detalhes).toLowerCase().includes('importação de fila via planilha'));

      if (isImportacao) {
        let detalhesLimpos = s.detalhes || 'Importação de fila via planilha Excel.';
        let just = 'Procedimento importado da planilha oficial da especialidade.';
        let extras = '';
        if (detalhesLimpos.includes('ID Fila:')) {
          extras = detalhesLimpos;
        } else {
          just = detalhesLimpos;
        }

        timelineItems.push({
          id: s.id || `imp-${Math.random()}`,
          data: dataEvento,
          tipo_acao: 'INCLUSAO',
          titulo: 'Inclusão na Fila (Importação de Planilha)',
          justificativa: just,
          detalhes_extras: extras.toLowerCase().includes('lateralidade') ? '' : extras,
          usuario: usuarioExecutor,
          perfil: perfilExecutor || 'Gestão LEC',
          status: s.status || 'APROVADO',
          cor: 'verde'
        });
      } else if (s.evento_tipo === 'RESPOSTA') {
        let detalhesLimpos = s.detalhes || '';
        let just = '';
        let extras = '';
        if (detalhesLimpos.includes('Justificativa:')) {
          const parts = detalhesLimpos.split('Justificativa:');
          extras = parts[0].replace(/^(Aprovou|Rejeitou)\s+a\s+solicitação\s+#[a-zA-Z0-9_-]+\s*\(.*?\)\s*-?\s*/, '').trim();
          just = parts[1].trim();
        } else {
          just = detalhesLimpos;
        }

        const isAprovado = s.status === 'APROVADO';
        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'RESPOSTA',
          titulo: isAprovado ? 'Aprovação pela Gestão LEC' : 'Rejeição pela Gestão LEC',
          justificativa: just || (isAprovado ? 'Solicitação analisada e aprovada pela Gestão LEC.' : 'Solicitação indeferida pela Gestão LEC.'),
          detalhes_extras: extras,
          usuario: usuarioExecutor || 'Gestão LEC',
          perfil: perfilExecutor || 'GESTAO_LEC',
          status: s.status,
          cor: isAprovado ? 'verde' : 'vermelho'
        });
      } else if (s.evento_tipo === 'CANCELAMENTO') {
        let detalhesLimpos = s.detalhes || '';
        let just = '';
        if (detalhesLimpos.includes('Justificativa:')) {
          const parts = detalhesLimpos.split('Justificativa:');
          just = parts[1].trim();
        } else {
          just = detalhesLimpos;
        }

        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'CANCELAMENTO',
          titulo: 'Cancelamento de Solicitação',
          justificativa: just || 'Solicitação cancelada pelo usuário.',
          detalhes_extras: '',
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: 'CANCELADO',
          cor: 'vermelho'
        });
      } else if (s.evento_tipo === 'ALTERACAO') {
        let detalhesLimpos = s.detalhes || '';
        let just = '';
        if (detalhesLimpos.includes('Justificativa:')) {
          const parts = detalhesLimpos.split('Justificativa:');
          just = parts[1].trim();
        } else {
          just = detalhesLimpos;
        }

        const mudancas = obterMudancasEdicao(s, proc, pac, matchingSolics);

        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'EDICAO',
          titulo: s.tipo === 'STANDBY' ? 'Alteração em Solicitação de Standby' : (s.tipo === 'INSERIR' ? 'Alteração em Solicitação de Inclusão' : 'Alteração em Solicitação de Edição'),
          justificativa: just || 'Alteração realizada nos dados da solicitação.',
          mudancas,
          detalhes_extras: '',
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: s.status || 'PENDENTE',
          cor: 'azul'
        });
      } else if (s.tipo === 'INSERIR') {
        let titulo = 'Solicitação de Inclusão';
        let cor = 'amarelo';
        if (s.status === 'APROVADO') {
          titulo = 'Inclusão de Procedimento Aprovada';
          cor = 'verde';
        } else if (s.status === 'REJEITADO') {
          titulo = 'Solicitação de Inclusão Rejeitada';
          cor = 'vermelho';
        } else if (s.status === 'CANCELADO') {
          titulo = 'Solicitação de Inclusão Cancelada';
          cor = 'vermelho';
        }

        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'INCLUSAO',
          titulo,
          justificativa: s.detalhes || 'Procedimento solicitado para inclusão na fila cirúrgica.',
          detalhes_extras: '',
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: s.status,
          cor
        });
      } else if (s.tipo === 'EDITAR') {
        let titulo = 'Solicitação de Edição';
        let cor = 'azul';
        if (s.status === 'APROVADO') {
          titulo = 'Edição de Procedimento Aprovada';
          cor = 'verde';
        } else if (s.status === 'REJEITADO') {
          titulo = 'Edição de Procedimento Rejeitada';
          cor = 'vermelho';
        } else if (s.status === 'CANCELADO') {
          titulo = 'Solicitação de Edição Cancelada';
          cor = 'vermelho';
        }

        let detalhesLimpos = s.detalhes || '';
        let just = '';
        if (detalhesLimpos.includes('Justificativa:')) {
          const parts = detalhesLimpos.split('Justificativa:');
          just = parts[1].trim();
        } else {
          just = detalhesLimpos;
        }

        const mudancas = obterMudancasEdicao(s, proc, pac, matchingSolics);

        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'EDICAO',
          titulo,
          justificativa: just || 'Edição de dados do procedimento.',
          mudancas,
          detalhes_extras: '',
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: s.status,
          cor
        });
      } else if (s.tipo === 'STANDBY') {
        const prazo = s.tempo_standby ? `${s.tempo_standby} dias` : 'Prazo indefinido';
        let titulo = `Solicitação de Standby (${prazo})`;
        let cor = 'amarelo';
        if (s.status === 'APROVADO') {
          titulo = `Colocado em Standby (${prazo})`;
          cor = 'roxo';
        } else if (s.status === 'REJEITADO') {
          titulo = `Standby Rejeitado (${prazo})`;
          cor = 'vermelho';
        }

        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'STANDBY',
          titulo,
          justificativa: s.detalhes || 'Procedimento colocado temporariamente em standby.',
          detalhes_extras: `Período previsto: ${prazo}`,
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: s.status,
          cor
        });
      } else if (s.tipo === 'CANCELAR_STANDBY') {
        let titulo = 'Solicitação de Retirada de Standby';
        let cor = 'amarelo';
        if (s.status === 'APROVADO') {
          titulo = 'Reativação na Fila (Saída de Standby)';
          cor = 'verde';
        } else if (s.status === 'REJEITADO') {
          titulo = 'Retirada de Standby Rejeitada';
          cor = 'vermelho';
        }

        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'RETIRADA_STANDBY',
          titulo,
          justificativa: s.detalhes || 'Procedimento reativado para atendimento na fila cirúrgica ativa.',
          detalhes_extras: '',
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: s.status,
          cor
        });
      } else if (s.tipo === 'EXCLUIR') {
        timelineItems.push({
          id: s.id,
          data: dataEvento,
          tipo_acao: 'EXCLUSAO',
          titulo: s.status === 'APROVADO' ? 'Exclusão de Procedimento Aprovada' : 'Solicitação de Exclusão da Fila',
          justificativa: s.detalhes || 'Solicitação de exclusão do procedimento.',
          detalhes_extras: '',
          usuario: usuarioExecutor,
          perfil: perfilExecutor,
          status: s.status,
          cor: 'vermelho'
        });
      }
    }

    // Se não houver nenhum evento de inclusão, cria o evento inicial a partir dos dados do cadastro
    const temInclusao = timelineItems.some(item => item.tipo_acao === 'INCLUSAO');
    if (!temInclusao) {
      timelineItems.unshift({
        id: `cad-inicial-${codStr}-${proc.especialidade}-${proc.procedimento}`,
        data: proc.data_insercao || pac.dt_nascimento || '—',
        tipo_acao: 'INCLUSAO',
        titulo: 'Cadastro Inicial no Sistema LEC',
        justificativa: 'Procedimento inserido no cadastro inicial da fila cirúrgica.',
        detalhes_extras: '',
        usuario: proc.medico_responsavel || 'Sistema',
        perfil: proc.especialidade,
        status: 'ATIVO',
        cor: 'cinza'
      });
    }

    // Ordenação temporal (do evento mais antigo para o mais recente)
    timelineItems.sort((a, b) => {
      const timeA = parseDataHoraSort(a.data);
      const timeB = parseDataHoraSort(b.data);
      if (timeA !== timeB) return timeA - timeB;

      const prioridadeTipo = (tipo: string) => {
        switch (tipo) {
          case 'INCLUSAO': return 1;
          case 'EDICAO': return 2;
          case 'STANDBY': return 3;
          case 'RETIRADA_STANDBY': return 4;
          case 'EXCLUSAO': return 5;
          case 'RESPOSTA': return 6;
          case 'CANCELAMENTO': return 7;
          default: return 9;
        }
      };
      return prioridadeTipo(a.tipo_acao) - prioridadeTipo(b.tipo_acao);
    });

    proc.timeline = timelineItems;
  }
}

function abrirModalPaciente(paciente: any) {
  const cod = String(paciente?.codigo || paciente);
  // Sempre busca o registro completo e não-filtrado do paciente para exibir todas as especialidades e procedimentos no modal
  const pacienteCompleto = todosPacientesMap.value.get(cod) || paciente;
  if (pacienteCompleto) {
    gerarTimelineProcedimentosPaciente(pacienteCompleto);
  }
  pacienteSelecionadoModal.value = pacienteCompleto;
  modalDetalhesAberto.value = true;
}

function fecharModalPaciente() {
  modalDetalhesAberto.value = false;
  pacienteSelecionadoModal.value = null;
}

const timelineExpandida = ref<Record<string, boolean>>({});

function getProcKey(index: number, proc: any): string {
  return `${proc.id || index}-${proc.especialidade}-${proc.procedimento}`;
}

function isTimelineExpanded(index: number, proc: any): boolean {
  const key = getProcKey(index, proc);
  if (timelineExpandida.value[key] !== undefined) {
    return timelineExpandida.value[key];
  }
  return true; // Aberto por padrão
}

function toggleTimelineProc(index: number, proc: any) {
  const key = getProcKey(index, proc);
  const current = isTimelineExpanded(index, proc);
  timelineExpandida.value[key] = !current;
}

function getTimelineBadgeColor(cor: string): string {
  switch (cor) {
    case 'verde':
      return 'bg-emerald-50 text-emerald-700 border-emerald-200';
    case 'azul':
      return 'bg-blue-50 text-blue-700 border-blue-200';
    case 'roxo':
      return 'bg-purple-50 text-purple-700 border-purple-200';
    case 'amarelo':
      return 'bg-amber-50 text-amber-700 border-amber-200';
    case 'vermelho':
      return 'bg-rose-50 text-rose-700 border-rose-200';
    case 'cinza':
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200';
  }
}

function getTimelineDotColor(cor: string): string {
  switch (cor) {
    case 'verde':
      return 'bg-emerald-600 ring-emerald-100';
    case 'azul':
      return 'bg-blue-600 ring-blue-100';
    case 'roxo':
      return 'bg-purple-600 ring-purple-100';
    case 'amarelo':
      return 'bg-amber-500 ring-amber-100';
    case 'vermelho':
      return 'bg-rose-600 ring-rose-100';
    case 'cinza':
    default:
      return 'bg-slate-500 ring-slate-100';
  }
}

// Mapeia os pacientes filtrados em linhas individuais de procedimento (Flat Table)
// com ordenação hierárquica multi-critério:
// 1º Critério: Swalis (do mais crítico para o menos crítico)
// 2º Critério: Data/Hora de Inserção na LEC (do mais antigo para o mais recente)
// 3º Critério: Ordem Alfabética (Nome do Paciente e Procedimento)
const procedimentosFlat = computed(() => {
  const list: any[] = [];

  for (const pac of pacientesProcessados.value) {
    const pacMestre = todosPacientesMap.value.get(String(pac.codigo)) || pac;
    for (const proc of pac.procedimentos) {
      list.push({
        codigo: pac.codigo,
        nome: pac.nome,
        possui_nome_social: pac.possui_nome_social,
        dt_nascimento: pac.dt_nascimento,
        nome_mae: pac.nome_mae,
        especialidade: proc.especialidade,
        procedimento: proc.procedimento,
        judicializado: proc.judicializado || 'Não',
        Swalis: proc.Swalis || proc.swalis || proc.swallis || '—',
        data_insercao: proc.data_insercao || '—',
        medico_responsavel: proc.medico_responsavel || 'Não informado',
        status: proc.status,
        tempo_standby: proc.tempo_standby,
        categorizacao: proc.categorizacao || '',
        lateralidade: proc.lateralidade || 'Indefinida',
        pacienteCompleto: pacMestre
      });
    }
  }

  return list.sort((a, b) => {
    // 1º Critério: Swalis (do mais crítico para o menos crítico: A1 > A2 > B > C > D > Sem Swalis)
    const rankA = getSwalisPriorityRank(a.Swalis);
    const rankB = getSwalisPriorityRank(b.Swalis);
    if (rankA !== rankB) {
      return rankA - rankB;
    }

    // 2º Critério: Data/Hora de Inserção na LEC (do mais antigo para o mais recente / ASC)
    const timeA = parseDataHoraSort(a.data_insercao);
    const timeB = parseDataHoraSort(b.data_insercao);
    if (timeA !== timeB) {
      return timeA - timeB;
    }

    // 3º Critério: Ordem Alfabética (Nome do Paciente em pt-BR)
    const nomeA = (a.nome || '').trim();
    const nomeB = (b.nome || '').trim();
    const diffNome = nomeA.localeCompare(nomeB, 'pt-BR');

    if (diffNome !== 0) {
      return diffNome;
    }

    // Fallback de desempate alfabético por nome do procedimento
    const procA = (a.procedimento || '').trim();
    const procB = (b.procedimento || '').trim();
    const diffProc = procA.localeCompare(procB, 'pt-BR');
    if (diffProc !== 0) {
      return diffProc;
    }

    // Fallback final: Data de Nascimento (da mais antiga para a mais recente)
    const parseDataNasc = (dStr: string) => {
      if (!dStr || dStr === '—') return '9999-99-99';
      if (dStr.includes('/')) {
        const parts = dStr.split('/');
        if (parts.length === 3) return `${parts[2]}-${parts[1]}-${parts[0]}`;
      }
      return dStr;
    };

    const dataA = parseDataNasc(a.dt_nascimento);
    const dataB = parseDataNasc(b.dt_nascimento);
    return dataA.localeCompare(dataB);
  });
});

const totalPacientes = computed(() => pacientesProcessados.value.length);
const totalProcedimentos = computed(() => procedimentosFlat.value.length);

const procedimentosPaginados = computed(() => {
  const inicio = (paginaAtual.value - 1) * itensPorPagina.value;
  return procedimentosFlat.value.slice(inicio, inicio + itensPorPagina.value);
});

// Reseta para a primeira página sempre que qualquer filtro de busca for alterado
watch([
  buscaProntuario,
  filtroEspecialidade,
  filtroProcedimento,
  filtroMedico,
  filtroCategorizacao,
  filtroJudicializado,
  filtroSwalis,
  filtroApenasUmProcedimento,
  filtroApenasMultiplos,
  filtroApenasUmaEspecialidade,
  filtroApenasMultiplasEspecialidades,
  espSelecionada,
  itensPorPagina
], () => {
  paginaAtual.value = 1;
});

const totalEspecialidadesModal = computed(() => {
  if (!pacienteSelecionadoModal.value || !pacienteSelecionadoModal.value.procedimentos) return 0;
  const espSet = new Set(
    pacienteSelecionadoModal.value.procedimentos
      .map((p: any) => (p.especialidade || '').trim())
      .filter(Boolean)
  );
  return espSet.size;
});

onMounted(() => {
  carregarDados();
});
</script>
