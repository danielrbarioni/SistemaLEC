<template>
  <div class="space-y-6">
    <!-- Cabeçalho -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 bg-white p-4 rounded-xl border border-gray-200 shadow-xs">
      <div>
        <div class="flex items-center space-x-2.5 flex-wrap">
          <h1 class="text-xl font-bold text-gray-800">Suporte</h1>
          <span class="px-2.5 py-0.5 bg-indigo-50 text-indigo-800 text-xs font-bold rounded-full border border-indigo-200">
            Perfil ativo: {{ perfilAtivoNome }}
          </span>
        </div>
        <p class="text-xs text-gray-500 mt-1">
          <template v-if="isAdmin">
            Atendimento das solicitações destinadas ao perfil Admin e acompanhamento das solicitações destinadas à Gestão LEC.
          </template>
          <template v-else-if="isGestaoLec">
            Atendimento das solicitações destinadas à Gestão LEC e envio de solicitações de suporte ao perfil Admin.
          </template>
          <template v-else>
            Envie solicitações de suporte para os perfis Admin ou Gestão LEC e acompanhe o retorno das demandas enviadas pelo seu perfil.
          </template>
        </p>
      </div>

      <button
        type="button"
        @click="carregarDados"
        :disabled="loading"
        class="inline-flex items-center space-x-1.5 px-3.5 py-2 bg-slate-100 hover:bg-slate-200 disabled:opacity-50 text-slate-700 font-semibold text-xs rounded-lg border border-slate-200 transition cursor-pointer self-start sm:self-auto"
      >
        <span>{{ loading ? '⏳' : '🔄' }}</span>
        <span>{{ loading ? 'Atualizando...' : 'Atualizar' }}</span>
      </button>
    </div>

    <!-- Navegação por Abas para ADMIN e GESTAO_LEC -->
    <div v-if="isAdmin || isGestaoLec" class="bg-white p-2 rounded-xl border border-gray-200 shadow-xs flex flex-wrap gap-2">
      <!-- Aba 1: Recebidas para o próprio perfil -->
      <button
        type="button"
        @click="abaPrincipal = 'RECEBIDAS'"
        class="flex-1 min-w-[220px] px-4 py-2.5 rounded-lg text-xs font-bold transition cursor-pointer flex items-center justify-center space-x-2 border"
        :class="abaPrincipal === 'RECEBIDAS'
          ? 'bg-slate-900 text-white border-slate-900 shadow-xs'
          : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'"
      >
        <span>📥</span>
        <span>{{ isAdmin ? 'Recebidas — Admin' : 'Recebidas — Gestão LEC' }}</span>
        <span
          v-if="recebidasPendentes.length > 0"
          class="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-red-600 text-white tabular-nums"
          title="Solicitações pendentes aguardando resposta deste perfil"
        >
          {{ recebidasPendentes.length }}
        </span>
      </button>

      <!-- Aba 2 (Admin): Acompanhamento das enviadas para Gestão LEC (SEM alerta vermelho para Admin) -->
      <button
        v-if="isAdmin"
        type="button"
        @click="abaPrincipal = 'ACOMPANHAMENTO_GESTAO_LEC'"
        class="flex-1 min-w-[220px] px-4 py-2.5 rounded-lg text-xs font-bold transition cursor-pointer flex items-center justify-center space-x-2 border"
        :class="abaPrincipal === 'ACOMPANHAMENTO_GESTAO_LEC'
          ? 'bg-slate-900 text-white border-slate-900 shadow-xs'
          : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'"
      >
        <span>👁️</span>
        <span>Acompanhamento — Gestão LEC</span>
        <span
          class="px-2 py-0.5 rounded-full text-[10px] font-bold tabular-nums"
          :class="abaPrincipal === 'ACOMPANHAMENTO_GESTAO_LEC'
            ? 'bg-slate-700 text-slate-200'
            : 'bg-slate-200 text-slate-700'"
          title="Pendentes destinadas à Gestão LEC (apenas acompanhamento — não gera alerta para o Admin)"
        >
          {{ acompanhamentoGestaoLecPendentes.length }} pendente(s)
        </span>
      </button>

      <!-- Aba 2 (Gestão LEC): Enviar ao Admin / Enviadas pela Gestão LEC -->
      <button
        v-if="isGestaoLec"
        type="button"
        @click="abaPrincipal = 'ENVIAR_E_ENVIADAS'"
        class="flex-1 min-w-[220px] px-4 py-2.5 rounded-lg text-xs font-bold transition cursor-pointer flex items-center justify-center space-x-2 border"
        :class="abaPrincipal === 'ENVIAR_E_ENVIADAS'
          ? 'bg-slate-900 text-white border-slate-900 shadow-xs'
          : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'"
      >
        <span>✉️</span>
        <span>Enviar ao Admin / Minhas Enviadas</span>
        <span
          class="px-2 py-0.5 rounded-full text-[10px] font-bold tabular-nums"
          :class="abaPrincipal === 'ENVIAR_E_ENVIADAS'
            ? 'bg-slate-700 text-slate-200'
            : 'bg-slate-200 text-slate-700'"
        >
          {{ enviadasMeuPerfil.length }}
        </span>
      </button>
    </div>

    <!-- ========================================================================= -->
    <!-- SEÇÃO A: FORMULÁRIO DE ENVIO + ENVIADAS PELO PRÓPRIO PERFIL               -->
    <!-- Exibido para perfis comuns (sempre) e para GESTAO_LEC na aba ENVIAR       -->
    <!-- Nunca exibido para ADMIN                                                  -->
    <!-- ========================================================================= -->
    <template v-if="!isAdmin && (!isGestaoLec || abaPrincipal === 'ENVIAR_E_ENVIADAS')">
      <!-- Formulário Nova Solicitação -->
      <Card>
        <div class="space-y-4">
          <div class="border-b border-gray-100 pb-2">
            <h2 class="text-sm font-bold text-gray-800 flex items-center space-x-2">
              <span>✉️</span>
              <span>Nova Solicitação de Suporte</span>
            </h2>
            <p class="text-xs text-gray-500 mt-0.5">
              <template v-if="isGestaoLec">
                Solicitações abertas pelo perfil Gestão LEC são encaminhadas diretamente para o perfil <strong>Admin</strong>.
              </template>
              <template v-else>
                Escolha o perfil destinatário e descreva sua dúvida, demanda ou ocorrência abaixo.
              </template>
            </p>
          </div>

          <form @submit.prevent="enviarSolicitacao" class="space-y-4">
            <!-- Destinatário -->
            <div>
              <label class="block text-xs font-bold text-gray-700 mb-1.5">
                Perfil Destinatário <span class="text-red-500">*</span>
              </label>

              <div v-if="isGestaoLec" class="inline-flex items-center space-x-2 px-3.5 py-2 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-900 text-xs font-bold">
                <span>🛡️</span>
                <span>Admin</span>
                <span class="text-[10px] font-medium text-indigo-600">(destinatário fixo para o perfil Gestão LEC)</span>
              </div>

              <div v-else class="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-xl">
                <button
                  type="button"
                  @click="formDestino = 'ADMIN'"
                  class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center space-x-3"
                  :class="formDestino === 'ADMIN'
                    ? 'bg-indigo-50 border-indigo-600 text-indigo-950 shadow-2xs'
                    : 'bg-white border-gray-200 hover:bg-slate-50 text-gray-700'"
                >
                  <span
                    class="w-4 h-4 rounded-full border-2 flex items-center justify-center shrink-0"
                    :class="formDestino === 'ADMIN' ? 'border-indigo-600' : 'border-gray-300'"
                  >
                    <span v-if="formDestino === 'ADMIN'" class="w-2 h-2 rounded-full bg-indigo-600"></span>
                  </span>
                  <div>
                    <div class="text-xs font-extrabold">🛡️ Admin</div>
                    <div class="text-[10.5px] text-gray-500">Suporte técnico, perfis, sistema e ajustes gerais</div>
                  </div>
                </button>

                <button
                  type="button"
                  @click="formDestino = 'GESTAO_LEC'"
                  class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center space-x-3"
                  :class="formDestino === 'GESTAO_LEC'
                    ? 'bg-emerald-50 border-emerald-600 text-emerald-950 shadow-2xs'
                    : 'bg-white border-gray-200 hover:bg-slate-50 text-gray-700'"
                >
                  <span
                    class="w-4 h-4 rounded-full border-2 flex items-center justify-center shrink-0"
                    :class="formDestino === 'GESTAO_LEC' ? 'border-emerald-600' : 'border-gray-300'"
                  >
                    <span v-if="formDestino === 'GESTAO_LEC'" class="w-2 h-2 rounded-full bg-emerald-600"></span>
                  </span>
                  <div>
                    <div class="text-xs font-extrabold">🏥 Gestão LEC</div>
                    <div class="text-[10.5px] text-gray-500">Demandas operacionais da LEC e fluxos cirúrgicos</div>
                  </div>
                </button>
              </div>
            </div>

            <!-- Mensagem -->
            <div>
              <div class="flex items-center justify-between mb-1">
                <label for="suporteMensagem" class="block text-xs font-bold text-gray-700">
                  Mensagem <span class="text-red-500">*</span>
                </label>
                <span class="text-[10px] text-gray-400 font-mono">{{ formMensagem.length }}/4000</span>
              </div>
              <textarea
                id="suporteMensagem"
                v-model="formMensagem"
                rows="4"
                maxlength="4000"
                placeholder="Descreva sua solicitação de suporte com o máximo de detalhes possível..."
                class="form-control text-xs leading-relaxed"
              ></textarea>
            </div>

            <div class="flex justify-end">
              <Button
                type="submit"
                variant="primary"
                :loading="enviando"
                :disabled="enviando || !formMensagem.trim() || (!isGestaoLec && !formDestino)"
              >
                {{ enviando ? 'Enviando...' : 'Enviar Solicitação' }}
              </Button>
            </div>
          </form>
        </div>
      </Card>

      <!-- Lista de Solicitações Enviadas pelo Próprio Perfil -->
      <Card>
        <div class="space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-100 pb-3">
            <div>
              <h2 class="text-sm font-bold text-gray-800">
                Solicitações enviadas pelo perfil {{ perfilAtivoNome }}
              </h2>
              <p class="text-[11px] text-gray-500">
                Exibindo {{ enviadasFiltradas.length }} registro(s) · Ordenação: mais recente ➔ mais antiga
              </p>
            </div>

            <div class="flex flex-wrap items-center gap-2">
              <select v-model="filtroStatusEnviadas" class="form-control text-xs py-1.5 w-auto">
                <option value="">Todos os status</option>
                <option value="PENDENTE">Pendentes</option>
                <option value="ATENDIDA">Atendidas</option>
                <option value="NAO_ATENDIDA">Não atendidas</option>
              </select>
              <input
                v-model="buscaEnviadas"
                type="text"
                placeholder="Buscar na mensagem ou usuário..."
                class="form-control text-xs py-1.5 w-52"
              />
            </div>
          </div>

          <div v-if="loading" class="flex justify-center py-10">
            <LoadingIndicator />
          </div>
          <div v-else-if="enviadasFiltradas.length === 0" class="text-center py-10 text-gray-500 text-xs">
            Nenhuma solicitação de suporte enviada por este perfil.
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="item in enviadasFiltradas"
              :key="item.id"
              class="p-4 rounded-xl border transition space-y-2.5"
              :class="item.status === 'PENDENTE'
                ? 'bg-amber-50/40 border-amber-200'
                : (item.status === 'ATENDIDA'
                    ? 'bg-emerald-50/40 border-emerald-200'
                    : 'bg-rose-50/40 border-rose-200')"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex items-center flex-wrap gap-2 text-xs">
                  <span class="font-mono font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">
                    #{{ item.id }}
                  </span>
                  <span class="px-2 py-0.5 rounded-full text-[10.5px] font-bold bg-indigo-100 text-indigo-800 border border-indigo-200">
                    Destino atual: {{ item.perfil_destino_label }}
                  </span>
                  <span class="text-[11px] text-gray-600">
                    Enviado por <strong>{{ item.usuario_solicitante }}</strong> em <span class="font-mono">{{ formatarDataHora(item.data_criacao) }}</span>
                  </span>
                </div>
                <span :class="getStatusBadgeClass(item.status)">
                  {{ getStatusLabel(item.status) }}
                </span>
              </div>

              <div class="p-3 rounded-lg bg-white border border-gray-200 text-xs text-gray-800 whitespace-pre-wrap leading-relaxed">
                {{ item.mensagem }}
              </div>

              <!-- Histórico de transferências (se houver) -->
              <div v-if="item.transferencias && item.transferencias.length > 0" class="space-y-1.5">
                <div
                  v-for="(tr, idx) in item.transferencias"
                  :key="idx"
                  class="p-2.5 rounded-lg bg-blue-50/70 border border-blue-200 text-[11px] text-blue-950 space-y-1"
                >
                  <div class="flex items-center justify-between flex-wrap gap-1 font-bold">
                    <span>🔁 Transferida: {{ tr.de_label }} ➔ {{ tr.para_label }}</span>
                    <span class="font-mono font-normal text-[10px] text-blue-800">
                      {{ tr.usuario }} · {{ formatarDataHora(tr.data) }}
                    </span>
                  </div>
                  <div v-if="tr.comentario" class="text-blue-900 whitespace-pre-wrap">
                    {{ tr.comentario }}
                  </div>
                </div>
              </div>

              <!-- Bloco de resposta (quando já respondida) -->
              <div
                v-if="item.status !== 'PENDENTE'"
                class="p-3 rounded-lg border text-xs space-y-1"
                :class="item.status === 'ATENDIDA'
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-950'
                  : 'bg-rose-50 border-rose-200 text-rose-950'"
              >
                <div class="flex items-center justify-between flex-wrap gap-1 font-bold">
                  <span>
                    {{ item.status === 'ATENDIDA' ? '✅ Atendida' : '❌ Não atendida' }} por {{ item.perfil_resposta || item.perfil_destino_label }}
                    <span class="font-normal">({{ item.usuario_resposta }})</span>
                  </span>
                  <span class="font-mono text-[10.5px] font-normal opacity-80">
                    {{ formatarDataHora(item.data_resposta) }}
                  </span>
                </div>
                <div v-if="item.comentario_resposta" class="pt-1 border-t border-black/10 whitespace-pre-wrap leading-relaxed">
                  {{ item.comentario_resposta }}
                </div>
                <div v-else class="italic opacity-75 text-[11px]">
                  Sem comentário adicional.
                </div>
              </div>
            </div>
          </div>
        </div>
      </Card>
    </template>

    <!-- ========================================================================= -->
    <!-- SEÇÃO B: FILAS DE RECEBIDAS (ADMIN / GESTAO_LEC) OU ACOMPANHAMENTO (ADMIN)-->
    <!-- ========================================================================= -->
    <Card v-if="(isAdmin || isGestaoLec) && abaPrincipal !== 'ENVIAR_E_ENVIADAS'">
      <div class="space-y-4">
        <!-- Aviso informativo para modo acompanhamento do Admin sobre Gestão LEC -->
        <div
          v-if="isModoAcompanhamentoGestaoLec"
          class="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-700 flex items-center space-x-2"
        >
          <span>👁️</span>
          <span>
            <strong>Modo acompanhamento (Gestão LEC):</strong> as pendências abaixo pertencem à fila da <strong>Gestão LEC</strong> e <strong>não geram alerta</strong> para o perfil Admin. Para responder ou transferir, alterne para o perfil Gestão LEC no seletor superior.
          </span>
        </div>

        <!-- Sub-abas Pendentes (ASC) vs Respondidas (DESC) -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <button
            type="button"
            @click="subAbaFila = 'PENDENTES'"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="subAbaFila === 'PENDENTES'
              ? (isModoAcompanhamentoGestaoLec
                  ? 'bg-slate-800 border-slate-800 text-white shadow-xs'
                  : 'bg-red-700 border-red-700 text-white shadow-xs')
              : (isModoAcompanhamentoGestaoLec
                  ? 'bg-slate-50 border-slate-200 hover:bg-slate-100 text-slate-800'
                  : 'bg-red-50/60 border-red-200 hover:bg-red-100/60 text-red-950')"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>{{ isModoAcompanhamentoGestaoLec ? '🕒' : '🔴' }}</span>
                <span>Solicitações Pendentes</span>
              </div>
              <div
                class="text-[10.5px] mt-0.5"
                :class="subAbaFila === 'PENDENTES'
                  ? (isModoAcompanhamentoGestaoLec ? 'text-slate-200' : 'text-red-100')
                  : (isModoAcompanhamentoGestaoLec ? 'text-slate-500' : 'text-red-800/80')"
              >
                Ordenação: mais antiga ➔ mais recente
              </div>
            </div>
            <span
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0"
              :class="isModoAcompanhamentoGestaoLec
                ? (subAbaFila === 'PENDENTES' ? 'bg-slate-600 text-white' : 'bg-slate-200 text-slate-800')
                : (filaPendentesAtual.length > 0 ? 'bg-red-600 text-white border border-red-700 ring-1 ring-white/50' : 'bg-red-100 text-red-800')"
            >
              {{ filaPendentesAtual.length }}
            </span>
          </button>

          <button
            type="button"
            @click="subAbaFila = 'RESPONDIDAS'"
            class="p-3 rounded-xl border-2 text-left transition cursor-pointer flex items-center justify-between gap-2"
            :class="subAbaFila === 'RESPONDIDAS'
              ? 'bg-emerald-700 border-emerald-700 text-white shadow-xs'
              : 'bg-emerald-50/50 border-emerald-200 hover:bg-emerald-100/60 text-emerald-950'"
          >
            <div>
              <div class="text-xs font-extrabold flex items-center space-x-1.5">
                <span>✅</span>
                <span>Solicitações Respondidas</span>
              </div>
              <div
                class="text-[10.5px] mt-0.5"
                :class="subAbaFila === 'RESPONDIDAS' ? 'text-emerald-100' : 'text-emerald-800/80'"
              >
                Ordenação: mais recente ➔ mais antiga
              </div>
            </div>
            <span
              class="px-2.5 py-0.5 rounded-md text-sm font-extrabold font-mono shrink-0 bg-emerald-100 text-emerald-900 border border-emerald-300"
            >
              {{ filaRespondidasAtual.length }}
            </span>
          </button>
        </div>

        <!-- Barra de busca rápida na fila -->
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-1 border-t border-gray-100">
          <div class="text-xs text-gray-600">
            Exibindo <strong class="text-gray-900">{{ listaFilaVisivel.length }}</strong> registro(s)
          </div>
          <input
            v-model="buscaFila"
            type="text"
            placeholder="Filtrar por perfil, usuário, #ID ou mensagem..."
            class="form-control text-xs py-1.5 sm:w-72"
          />
        </div>

        <div v-if="loading" class="flex justify-center py-10">
          <LoadingIndicator />
        </div>
        <div v-else-if="listaFilaVisivel.length === 0" class="text-center py-10 text-gray-500 text-xs">
          {{ subAbaFila === 'PENDENTES' ? 'Nenhuma solicitação pendente nesta fila.' : 'Nenhuma solicitação respondida nesta fila.' }}
        </div>
        <div v-else class="space-y-3">
          <div
            v-for="item in listaFilaVisivel"
            :key="item.id"
            class="p-4 rounded-xl border transition space-y-2.5"
            :class="item.status === 'PENDENTE'
              ? (isModoAcompanhamentoGestaoLec ? 'bg-slate-50/70 border-slate-200' : 'bg-red-50/40 border-red-200')
              : (item.status === 'ATENDIDA'
                  ? 'bg-emerald-50/40 border-emerald-200'
                  : 'bg-rose-50/40 border-rose-200')"
          >
            <!-- Cabeçalho do card -->
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center flex-wrap gap-2 text-xs">
                <span class="font-mono font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">
                  #{{ item.id }}
                </span>
                <span class="px-2 py-0.5 rounded-full text-[10.5px] font-bold bg-indigo-100 text-indigo-900 border border-indigo-200">
                  Origem: {{ item.perfil_origem_nome }}
                </span>
                <span class="text-[11px] text-gray-600">
                  Usuário: <strong>{{ item.usuario_solicitante }}</strong> ·
                  <span class="font-mono">{{ formatarDataHora(item.data_criacao) }}</span>
                </span>
              </div>
              <span :class="getStatusBadgeClass(item.status)">
                {{ getStatusLabel(item.status) }}
              </span>
            </div>

            <!-- Mensagem -->
            <div class="p-3 rounded-lg bg-white border border-gray-200 text-xs text-gray-800 whitespace-pre-wrap leading-relaxed">
              {{ item.mensagem }}
            </div>

            <!-- Histórico de transferências -->
            <div v-if="item.transferencias && item.transferencias.length > 0" class="space-y-1.5">
              <div
                v-for="(tr, idx) in item.transferencias"
                :key="idx"
                class="p-2.5 rounded-lg bg-blue-50/70 border border-blue-200 text-[11px] text-blue-950 space-y-1"
              >
                <div class="flex items-center justify-between flex-wrap gap-1 font-bold">
                  <span>🔁 Transferida: {{ tr.de_label }} ➔ {{ tr.para_label }}</span>
                  <span class="font-mono font-normal text-[10px] text-blue-800">
                    {{ tr.usuario }} · {{ formatarDataHora(tr.data) }}
                  </span>
                </div>
                <div v-if="tr.comentario" class="text-blue-900 whitespace-pre-wrap">
                  {{ tr.comentario }}
                </div>
              </div>
            </div>

            <!-- Ações para solicitações PENDENTES da própria fila (nunca em modo acompanhamento) -->
            <div
              v-if="item.status === 'PENDENTE' && !isModoAcompanhamentoGestaoLec"
              class="pt-2 border-t border-black/10 flex flex-wrap items-center justify-end gap-2"
            >
              <button
                v-if="podeTransferirItem(item)"
                type="button"
                @click="abrirModalTransferir(item)"
                class="px-3 py-1.5 rounded-lg text-xs font-bold bg-blue-50 hover:bg-blue-100 text-blue-800 border border-blue-300 transition cursor-pointer"
              >
                🔁 Transferir para {{ isGestaoLec ? 'Admin' : 'Gestão LEC' }}
              </button>
              <button
                type="button"
                @click="abrirModalResponder(item, 'NAO_ATENDIDA')"
                class="px-3 py-1.5 rounded-lg text-xs font-bold bg-rose-50 hover:bg-rose-100 text-rose-800 border border-rose-300 transition cursor-pointer"
              >
                ❌ Não atender
              </button>
              <button
                type="button"
                @click="abrirModalResponder(item, 'ATENDIDA')"
                class="px-3 py-1.5 rounded-lg text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white border border-emerald-700 transition cursor-pointer shadow-2xs"
              >
                ✅ Atender
              </button>
            </div>

            <!-- Bloco de resposta (quando já respondida) -->
            <div
              v-if="item.status !== 'PENDENTE'"
              class="p-3 rounded-lg border text-xs space-y-1"
              :class="item.status === 'ATENDIDA'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-950'
                : 'bg-rose-50 border-rose-200 text-rose-950'"
            >
              <div class="flex items-center justify-between flex-wrap gap-1 font-bold">
                <span>
                  {{ item.status === 'ATENDIDA' ? '✅ Atendida' : '❌ Não atendida' }} por {{ item.perfil_resposta || item.perfil_destino_label }}
                  <span class="font-normal">({{ item.usuario_resposta }})</span>
                </span>
                <span class="font-mono text-[10.5px] font-normal opacity-80">
                  {{ formatarDataHora(item.data_resposta) }}
                </span>
              </div>
              <div v-if="item.comentario_resposta" class="pt-1 border-t border-black/10 whitespace-pre-wrap leading-relaxed">
                {{ item.comentario_resposta }}
              </div>
              <div v-else class="italic opacity-75 text-[11px]">
                Sem comentário adicional.
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>

    <!-- ========================================================================= -->
    <!-- MODAL: RESPONDER SOLICITAÇÃO (ATENDIDA / NÃO ATENDIDA)                    -->
    <!-- ========================================================================= -->
    <div
      v-if="modalResponder.aberto && modalResponder.item"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      @click.self="fecharModalResponder"
    >
      <div class="bg-white rounded-2xl shadow-xl border border-gray-200 max-w-lg w-full p-5 space-y-4">
        <div class="flex items-start justify-between gap-2 border-b border-gray-100 pb-3">
          <div>
            <span class="text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded bg-indigo-100 text-indigo-800">
              Responder Solicitação #{{ modalResponder.item.id }}
            </span>
            <h3 class="text-base font-bold text-gray-900 mt-1">
              Registrar Atendimento
            </h3>
          </div>
          <button
            type="button"
            @click="fecharModalResponder"
            class="text-gray-400 hover:text-gray-600 font-bold text-lg px-1 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <div class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1 text-xs">
          <div class="text-[11px] text-gray-600">
            Origem: <strong>{{ modalResponder.item.perfil_origem_nome }}</strong> ({{ modalResponder.item.usuario_solicitante }}) ·
            <span class="font-mono">{{ formatarDataHora(modalResponder.item.data_criacao) }}</span>
          </div>
          <div class="text-gray-800 whitespace-pre-wrap leading-snug max-h-36 overflow-y-auto pt-1">
            {{ modalResponder.item.mensagem }}
          </div>
        </div>

        <!-- Decisão -->
        <div class="grid grid-cols-2 gap-2.5">
          <button
            type="button"
            @click="modalResponder.decisao = 'ATENDIDA'"
            class="p-2.5 rounded-xl border-2 text-xs font-extrabold transition cursor-pointer flex items-center justify-center space-x-1.5"
            :class="modalResponder.decisao === 'ATENDIDA'
              ? 'bg-emerald-50 border-emerald-600 text-emerald-900'
              : 'bg-white border-gray-200 text-gray-600 hover:bg-slate-50'"
          >
            <span>✅</span>
            <span>Atendida</span>
          </button>
          <button
            type="button"
            @click="modalResponder.decisao = 'NAO_ATENDIDA'"
            class="p-2.5 rounded-xl border-2 text-xs font-extrabold transition cursor-pointer flex items-center justify-center space-x-1.5"
            :class="modalResponder.decisao === 'NAO_ATENDIDA'
              ? 'bg-rose-50 border-rose-600 text-rose-900'
              : 'bg-white border-gray-200 text-gray-600 hover:bg-slate-50'"
          >
            <span>❌</span>
            <span>Não atendida</span>
          </button>
        </div>

        <!-- Comentário de resposta -->
        <div>
          <label class="block text-xs font-bold text-gray-700 mb-1">
            Comentário de resposta
            <span v-if="modalResponder.decisao === 'NAO_ATENDIDA'" class="text-red-600">(obrigatório) *</span>
            <span v-else class="text-gray-400 font-normal">(opcional)</span>
          </label>
          <textarea
            v-model="modalResponder.comentario"
            rows="4"
            maxlength="4000"
            :placeholder="modalResponder.decisao === 'NAO_ATENDIDA'
              ? 'Informe obrigatoriamente o motivo do não atendimento...'
              : 'Adicione observações sobre o atendimento realizado (opcional)...'"
            class="form-control text-xs leading-relaxed"
          ></textarea>
        </div>

        <div class="flex justify-end space-x-2 pt-2 border-t border-gray-100">
          <button
            type="button"
            @click="fecharModalResponder"
            :disabled="modalResponder.enviando"
            class="px-4 py-2 rounded-lg text-xs font-bold bg-gray-100 hover:bg-gray-200 text-gray-700 cursor-pointer"
          >
            Cancelar
          </button>
          <Button
            type="button"
            :variant="modalResponder.decisao === 'ATENDIDA' ? 'success' : 'danger'"
            :loading="modalResponder.enviando"
            :disabled="modalResponder.enviando || (modalResponder.decisao === 'NAO_ATENDIDA' && !modalResponder.comentario.trim())"
            @click="confirmarResposta"
          >
            {{ modalResponder.decisao === 'ATENDIDA' ? 'Confirmar Atendimento' : 'Confirmar Não Atendimento' }}
          </Button>
        </div>
      </div>
    </div>

    <!-- ========================================================================= -->
    <!-- MODAL: TRANSFERIR SOLICITAÇÃO (GESTÃO LEC ⇄ ADMIN)                        -->
    <!-- ========================================================================= -->
    <div
      v-if="modalTransferir.aberto && modalTransferir.item"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      @click.self="fecharModalTransferir"
    >
      <div class="bg-white rounded-2xl shadow-xl border border-gray-200 max-w-lg w-full p-5 space-y-4">
        <div class="flex items-start justify-between gap-2 border-b border-gray-100 pb-3">
          <div>
            <span class="text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded bg-blue-100 text-blue-800">
              Transferir Solicitação #{{ modalTransferir.item.id }}
            </span>
            <h3 class="text-base font-bold text-gray-900 mt-1">
              {{ isGestaoLec ? 'Transferir para Admin' : 'Transferir para Gestão LEC' }}
            </h3>
          </div>
          <button
            type="button"
            @click="fecharModalTransferir"
            class="text-gray-400 hover:text-gray-600 font-bold text-lg px-1 cursor-pointer"
          >
            ✕
          </button>
        </div>

        <div class="p-3 rounded-xl bg-blue-50 border border-blue-200 text-xs text-blue-950 font-semibold flex items-center justify-center space-x-2">
          <span>{{ isGestaoLec ? '🏥 Gestão LEC' : '🛡️ Admin' }}</span>
          <span>➔</span>
          <span>{{ isGestaoLec ? '🛡️ Admin' : '🏥 Gestão LEC' }}</span>
        </div>

        <div class="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1 text-xs">
          <div class="text-[11px] text-gray-600">
            Origem: <strong>{{ modalTransferir.item.perfil_origem_nome }}</strong> ({{ modalTransferir.item.usuario_solicitante }})
          </div>
          <div class="text-gray-800 whitespace-pre-wrap leading-snug max-h-32 overflow-y-auto pt-1">
            {{ modalTransferir.item.mensagem }}
          </div>
        </div>

        <div>
          <label class="block text-xs font-bold text-gray-700 mb-1">
            Comentário da transferência <span class="text-gray-400 font-normal">(opcional)</span>
          </label>
          <textarea
            v-model="modalTransferir.comentario"
            rows="3"
            maxlength="4000"
            placeholder="Explique o motivo ou adicione orientações para o perfil que receberá esta solicitação..."
            class="form-control text-xs leading-relaxed"
          ></textarea>
        </div>

        <div class="flex justify-end space-x-2 pt-2 border-t border-gray-100">
          <button
            type="button"
            @click="fecharModalTransferir"
            :disabled="modalTransferir.enviando"
            class="px-4 py-2 rounded-lg text-xs font-bold bg-gray-100 hover:bg-gray-200 text-gray-700 cursor-pointer"
          >
            Cancelar
          </button>
          <Button
            type="button"
            variant="info"
            :loading="modalTransferir.enviando"
            :disabled="modalTransferir.enviando"
            @click="confirmarTransferencia"
          >
            Confirmar Transferência
          </Button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue';
import { useToast } from 'vue-toastification';
import Card from '../components/Card.vue';
import Button from '../components/Button.vue';
import LoadingIndicator from '../components/LoadingIndicator.vue';
import api from '../services/api';
import { useAuthStore } from '../stores/auth';
import { usePerfisStore } from '../stores/perfis';

interface TransferenciaSuporte {
  de: string;
  de_label: string;
  para: string;
  para_label: string;
  usuario: string;
  perfil: string;
  data: string;
  comentario?: string | null;
}

interface SuporteItem {
  id: string;
  perfil_origem_id: string;
  perfil_origem_nome: string;
  perfil_origem_tipo: string;
  especialidade_origem?: string | null;
  usuario_solicitante: string;
  perfil_destino: 'ADMIN' | 'GESTAO_LEC';
  perfil_destino_label: string;
  mensagem: string;
  status: 'PENDENTE' | 'ATENDIDA' | 'NAO_ATENDIDA';
  data_criacao: string;
  usuario_resposta?: string | null;
  perfil_resposta?: string | null;
  data_resposta?: string | null;
  comentario_resposta?: string | null;
  transferencias?: TransferenciaSuporte[];
}

const toast = useToast();
const authStore = useAuthStore();
const perfisStore = usePerfisStore();

const loading = ref(false);
const enviando = ref(false);

const perfilServidor = ref<{ id: string; nome: string; tipo: string; especialidade?: string | null } | null>(null);
const enviadasMeuPerfil = ref<SuporteItem[]>([]);
const recebidasPendentes = ref<SuporteItem[]>([]);
const recebidasRespondidas = ref<SuporteItem[]>([]);
const acompanhamentoGestaoLecPendentes = ref<SuporteItem[]>([]);
const acompanhamentoGestaoLecRespondidas = ref<SuporteItem[]>([]);

const abaPrincipal = ref<'RECEBIDAS' | 'ACOMPANHAMENTO_GESTAO_LEC' | 'ENVIAR_E_ENVIADAS'>('RECEBIDAS');
const subAbaFila = ref<'PENDENTES' | 'RESPONDIDAS'>('PENDENTES');

const formDestino = ref<'ADMIN' | 'GESTAO_LEC'>('GESTAO_LEC');
const formMensagem = ref('');
const filtroStatusEnviadas = ref('');
const buscaEnviadas = ref('');
const buscaFila = ref('');

const modalResponder = ref<{
  aberto: boolean;
  item: SuporteItem | null;
  decisao: 'ATENDIDA' | 'NAO_ATENDIDA';
  comentario: string;
  enviando: boolean;
}>({
  aberto: false,
  item: null,
  decisao: 'ATENDIDA',
  comentario: '',
  enviando: false,
});

const modalTransferir = ref<{
  aberto: boolean;
  item: SuporteItem | null;
  comentario: string;
  enviando: boolean;
}>({
  aberto: false,
  item: null,
  comentario: '',
  enviando: false,
});

const perfilAtivoTipo = computed(() => {
  return (perfilServidor.value?.tipo || perfisStore.perfilAtivo?.tipo || 'NENHUM').toUpperCase();
});

const perfilAtivoNome = computed(() => {
  return perfilServidor.value?.nome || perfisStore.perfilAtivo?.nome || 'NENHUM';
});

const isAdmin = computed(() => perfilAtivoTipo.value === 'ADMIN');
const isGestaoLec = computed(() => perfilAtivoTipo.value === 'GESTAO_LEC');
const isModoAcompanhamentoGestaoLec = computed(() => isAdmin.value && abaPrincipal.value === 'ACOMPANHAMENTO_GESTAO_LEC');

const filaPendentesAtual = computed(() => {
  return isModoAcompanhamentoGestaoLec.value
    ? acompanhamentoGestaoLecPendentes.value
    : recebidasPendentes.value;
});

const filaRespondidasAtual = computed(() => {
  return isModoAcompanhamentoGestaoLec.value
    ? acompanhamentoGestaoLecRespondidas.value
    : recebidasRespondidas.value;
});

const listaFilaVisivel = computed(() => {
  const base = subAbaFila.value === 'PENDENTES' ? filaPendentesAtual.value : filaRespondidasAtual.value;
  const q = buscaFila.value.trim().toLowerCase();
  if (!q) return base;
  return base.filter(it =>
    it.id.toLowerCase().includes(q) ||
    (it.perfil_origem_nome || '').toLowerCase().includes(q) ||
    (it.usuario_solicitante || '').toLowerCase().includes(q) ||
    (it.mensagem || '').toLowerCase().includes(q) ||
    (it.comentario_resposta || '').toLowerCase().includes(q)
  );
});

const enviadasFiltradas = computed(() => {
  let list = enviadasMeuPerfil.value;
  if (filtroStatusEnviadas.value) {
    list = list.filter(it => it.status === filtroStatusEnviadas.value);
  }
  const q = buscaEnviadas.value.trim().toLowerCase();
  if (q) {
    list = list.filter(it =>
      it.id.toLowerCase().includes(q) ||
      (it.usuario_solicitante || '').toLowerCase().includes(q) ||
      (it.mensagem || '').toLowerCase().includes(q) ||
      (it.perfil_destino_label || '').toLowerCase().includes(q) ||
      (it.comentario_resposta || '').toLowerCase().includes(q)
    );
  }
  return list;
});

const podeTransferirItem = (item: SuporteItem) => {
  if (item.status !== 'PENDENTE') return false;
  if (isGestaoLec.value && item.perfil_destino === 'GESTAO_LEC') return true;
  if (isAdmin.value && item.perfil_destino === 'ADMIN' && item.perfil_origem_tipo !== 'GESTAO_LEC') return true;
  return false;
};

const formatarDataHora = (dataStr?: string | null) => {
  if (!dataStr) return '—';
  const cleaned = String(dataStr).trim().replace('T', ' ');
  const [datePart, timePart] = cleaned.split(' ');
  let dtFmt = datePart || '';
  if (datePart && datePart.includes('-')) {
    const p = datePart.split('-');
    if (p.length === 3 && p[0].length === 4) {
      dtFmt = `${p[2]}/${p[1]}/${p[0]}`;
    }
  }
  const hm = timePart ? timePart.substring(0, 5) : '';
  return hm ? `${dtFmt} ${hm}` : dtFmt;
};

const getStatusLabel = (st: string) => {
  if (st === 'ATENDIDA') return 'Atendida';
  if (st === 'NAO_ATENDIDA') return 'Não atendida';
  return 'Pendente';
};

const getStatusBadgeClass = (st: string) => {
  if (st === 'ATENDIDA') {
    return 'px-2.5 py-0.5 rounded-full text-[10.5px] font-extrabold bg-emerald-100 text-emerald-800 border border-emerald-300';
  }
  if (st === 'NAO_ATENDIDA') {
    return 'px-2.5 py-0.5 rounded-full text-[10.5px] font-extrabold bg-rose-100 text-rose-800 border border-rose-300';
  }
  return 'px-2.5 py-0.5 rounded-full text-[10.5px] font-extrabold bg-amber-100 text-amber-900 border border-amber-300';
};

const ajustarAbaPadrao = () => {
  if (isAdmin.value) {
    if (abaPrincipal.value === 'ENVIAR_E_ENVIADAS') {
      abaPrincipal.value = 'RECEBIDAS';
    }
  } else if (isGestaoLec.value) {
    if (abaPrincipal.value === 'ACOMPANHAMENTO_GESTAO_LEC') {
      abaPrincipal.value = 'RECEBIDAS';
    }
    formDestino.value = 'ADMIN';
  } else {
    abaPrincipal.value = 'ENVIAR_E_ENVIADAS';
  }
};

const carregarDados = async () => {
  loading.value = true;
  try {
    const perfilIdAtivo = perfisStore.perfilAtivo?.id || perfisStore.perfilAtivoId || undefined;
    const { data } = await api.get('/api/suporte/solicitacoes', {
      params: perfilIdAtivo ? { perfil_id: perfilIdAtivo } : undefined,
    });
    perfilServidor.value = data.perfil_ativo || null;
    enviadasMeuPerfil.value = data.enviadas_meu_perfil || [];
    recebidasPendentes.value = data.recebidas_pendentes || [];
    recebidasRespondidas.value = data.recebidas_respondidas || [];
    acompanhamentoGestaoLecPendentes.value = data.acompanhamento_gestao_lec_pendentes || [];
    acompanhamentoGestaoLecRespondidas.value = data.acompanhamento_gestao_lec_respondidas || [];
    ajustarAbaPadrao();
    window.dispatchEvent(new CustomEvent('suporte-alertas-updated'));
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao carregar solicitações de suporte.');
  } finally {
    loading.value = false;
  }
};

const enviarSolicitacao = async () => {
  const msg = formMensagem.value.trim();
  if (!msg) {
    toast.warning('Preencha a mensagem antes de enviar.');
    return;
  }
  const destino = isGestaoLec.value ? 'ADMIN' : formDestino.value;
  enviando.value = true;
  try {
    const perfilIdAtivo = perfisStore.perfilAtivo?.id || perfisStore.perfilAtivoId || undefined;
    await api.post('/api/suporte/solicitacoes', {
      perfil_destino: destino,
      mensagem: msg,
      perfil_id: perfilIdAtivo,
    });
    formMensagem.value = '';
    toast.success(`Solicitação de suporte enviada para ${destino === 'ADMIN' ? 'Admin' : 'Gestão LEC'}!`);
    await carregarDados();
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao enviar solicitação de suporte.');
  } finally {
    enviando.value = false;
  }
};

const abrirModalResponder = (item: SuporteItem, decisaoInicial: 'ATENDIDA' | 'NAO_ATENDIDA') => {
  modalResponder.value = {
    aberto: true,
    item,
    decisao: decisaoInicial,
    comentario: '',
    enviando: false,
  };
};

const fecharModalResponder = () => {
  if (modalResponder.value.enviando) return;
  modalResponder.value.aberto = false;
  modalResponder.value.item = null;
};

const confirmarResposta = async () => {
  const m = modalResponder.value;
  if (!m.item) return;
  if (m.decisao === 'NAO_ATENDIDA' && !m.comentario.trim()) {
    toast.warning('O comentário de resposta é obrigatório em caso de não atendimento.');
    return;
  }
  m.enviando = true;
  try {
    const perfilIdAtivo = perfisStore.perfilAtivo?.id || perfisStore.perfilAtivoId || undefined;
    await api.post(`/api/suporte/solicitacoes/${m.item.id}/responder`, {
      decisao: m.decisao,
      comentario_resposta: m.comentario.trim() || null,
      perfil_id: perfilIdAtivo,
    });
    toast.success(
      m.decisao === 'ATENDIDA'
        ? `Solicitação #${m.item.id} marcada como atendida!`
        : `Solicitação #${m.item.id} marcada como não atendida!`
    );
    m.aberto = false;
    m.item = null;
    await carregarDados();
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao registrar resposta.');
  } finally {
    m.enviando = false;
  }
};

const abrirModalTransferir = (item: SuporteItem) => {
  modalTransferir.value = {
    aberto: true,
    item,
    comentario: '',
    enviando: false,
  };
};

const fecharModalTransferir = () => {
  if (modalTransferir.value.enviando) return;
  modalTransferir.value.aberto = false;
  modalTransferir.value.item = null;
};

const confirmarTransferencia = async () => {
  const m = modalTransferir.value;
  if (!m.item) return;
  m.enviando = true;
  try {
    const destLabel = isGestaoLec.value ? 'Admin' : 'Gestão LEC';
    const perfilIdAtivo = perfisStore.perfilAtivo?.id || perfisStore.perfilAtivoId || undefined;
    await api.post(`/api/suporte/solicitacoes/${m.item.id}/transferir`, {
      comentario: m.comentario.trim() || null,
      perfil_id: perfilIdAtivo,
    });
    toast.success(`Solicitação #${m.item.id} transferida para ${destLabel}!`);
    m.aberto = false;
    m.item = null;
    await carregarDados();
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Erro ao transferir solicitação.');
  } finally {
    m.enviando = false;
  }
};

watch(abaPrincipal, () => {
  subAbaFila.value = 'PENDENTES';
  buscaFila.value = '';
});

watch([() => authStore.accessToken, () => perfisStore.perfilAtivoId], () => {
  perfilServidor.value = null;
  carregarDados();
});

onMounted(() => {
  carregarDados();
});
</script>
