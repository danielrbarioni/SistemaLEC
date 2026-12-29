<template>
  <div class="relative h-screen overflow-hidden md:flex">
    <!-- Mobile Menu -->
    <div class="bg-paper-sidebar text-gray-100 flex justify-between md:hidden shrink-0">
      <router-link to="/" class="block p-4 text-white font-bold">Comunicação Cirúrgica HC-UFPE</router-link>
      <button @click="sidebarOpen = !sidebarOpen" class="p-4 focus:outline-none focus:bg-paper-active-link">
        <Bars3Icon class="h-6 w-6" />
      </button>
    </div>

    <!-- Sidebar -->
    <aside :class="{ '-translate-x-full': !sidebarOpen }" class="bg-paper-sidebar text-gray-100 w-64 space-y-6 py-7 px-2 absolute inset-y-0 left-0 transform md:relative md:translate-x-0 transition duration-200 ease-in-out z-20 h-full shrink-0">
      <div @click="() => router.push(perfisStore.acessoMenusLecPermitido ? '/interacoes' : '/historico')" class="cursor-pointer text-white flex flex-col items-center justify-center text-center px-2 space-y-2">
        <div class="h-14 w-14 shrink-0 flex items-center justify-center">
          <HospitalIcon />
        </div>
        <div class="flex flex-col items-center justify-center text-center leading-tight">
          <span class="text-2xl font-extrabold text-white">Comunicação Cirúrgica</span>
          <span class="text-2xl font-extrabold text-blue-200">HC-UFPE</span>
        </div>
      </div>
      <div class="px-4 my-6">
        <div class="border-t border-white border-opacity-20"></div>
      </div>

      <nav class="space-y-1">
        <router-link v-if="authStore.isAuthenticated && perfisStore.acessoMenusLecPermitido" to="/interacoes" class="flex items-center space-x-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white w-full">
          <ComputerDesktopIcon class="h-6 w-6" />
          <span>Solicitações LEC</span>
          <span v-if="mostrarBadgeSistemaLec" class="ml-auto bg-red-500 text-white text-[10px] font-bold px-2 py-0.5 rounded-full">
            {{ countPendentes }}
          </span>
        </router-link>

        <router-link v-if="authStore.isAuthenticated && perfisStore.acessoMenusLecPermitido" to="/pacientes" class="flex items-center space-x-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white">
          <UsersIcon class="h-6 w-6" />
          <span>Pacientes LEC</span>
        </router-link>

        <!-- Menu Expansível: Outras Solicitações (Disponível para ADMIN e GESTAO_LEC) -->
        <div v-if="authStore.isAuthenticated && (perfisStore.perfilAtivo?.tipo === 'ADMIN' || perfisStore.perfilAtivo?.tipo === 'GESTAO_LEC')" class="space-y-1">
          <button
            type="button"
            @click="outrasSolicitacoesAberto = !outrasSolicitacoesAberto"
            class="flex items-center gap-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white w-full text-left cursor-pointer"
            :class="{ 'bg-paper-active-link/60 text-white': route.path.startsWith('/outras-solicitacoes') }"
          >
            <ClipboardDocumentListIcon class="h-6 w-6 shrink-0" />
            <span class="flex-1 min-w-0 leading-tight">Outras Solicitações</span>
            <span
              v-if="alertasOutrasSolicitacoes.total > 0"
              class="bg-red-500 text-white text-[10px] font-bold px-2 py-0.5 rounded-full shrink-0 tabular-nums"
              title="Total de solicitações pendentes em Outras Solicitações"
            >
              {{ alertasOutrasSolicitacoes.total }}
            </span>
            <ChevronDownIcon
              class="h-4 w-4 shrink-0 transition-transform duration-200"
              :class="{ 'rotate-180': outrasSolicitacoesAberto }"
            />
          </button>

          <div v-if="outrasSolicitacoesAberto" class="pl-5 pr-1 space-y-0.5 border-l-2 border-white/20 ml-5">
            <router-link
              to="/outras-solicitacoes/urgencia"
              class="flex items-center gap-2 py-2 px-3 rounded text-sm transition duration-200 hover:bg-paper-active-link hover:text-white w-full"
            >
              <span class="flex-1 min-w-0 leading-tight">Urgência</span>
              <span
                v-if="alertasOutrasSolicitacoes.URGENCIA > 0"
                class="bg-red-500 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0 tabular-nums"
              >
                {{ alertasOutrasSolicitacoes.URGENCIA }}
              </span>
            </router-link>

            <router-link
              to="/outras-solicitacoes/internado"
              class="flex items-center gap-2 py-2 px-3 rounded text-sm transition duration-200 hover:bg-paper-active-link hover:text-white w-full"
            >
              <span class="flex-1 min-w-0 leading-tight">Internado</span>
              <span
                v-if="alertasOutrasSolicitacoes.INTERNADO > 0"
                class="bg-red-500 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0 tabular-nums"
              >
                {{ alertasOutrasSolicitacoes.INTERNADO }}
              </span>
            </router-link>

            <router-link
              to="/outras-solicitacoes/substituicao-lec"
              class="flex items-center gap-2 py-2 px-3 rounded text-sm transition duration-200 hover:bg-paper-active-link hover:text-white w-full"
            >
              <span class="flex-1 min-w-0 leading-tight">Substituição LEC</span>
              <span
                v-if="alertasOutrasSolicitacoes.SUBSTITUICAO_LEC > 0"
                class="bg-red-500 text-white text-[10px] font-bold px-1.5 py-0.5 rounded-full shrink-0 tabular-nums"
              >
                {{ alertasOutrasSolicitacoes.SUBSTITUICAO_LEC }}
              </span>
            </router-link>
          </div>
        </div>

        <router-link v-if="authStore.isAuthenticated && (perfisStore.perfilAtivo?.tipo === 'ADMIN' || perfisStore.perfilAtivo?.tipo === 'GESTAO_LEC')" to="/navegacao" class="flex items-center gap-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white w-full">
          <MapIcon class="h-6 w-6 shrink-0" />
          <span class="flex-1 min-w-0 leading-tight">Jornada Pré-operatória</span>
          <span v-if="mostrarBadgeNavegacao" class="bg-red-500 text-white text-[10px] font-bold px-2 py-0.5 rounded-full shrink-0 tabular-nums">
            {{ countAlertasNavegacao }}
          </span>
        </router-link>

        <router-link v-if="authStore.isAuthenticated && perfisStore.perfilAtivo.tipo !== 'NENHUM' && perfisStore.perfilAtivo.tipo !== 'OBSERVADOR' && perfisStore.perfilAtivo.tipo !== 'BLOCO_CIRURGICO'" to="/historico" class="flex items-center space-x-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white">
          <ClockIcon class="h-6 w-6" />
          <span>Histórico</span>
        </router-link>

        <router-link v-if="authStore.isAuthenticated" to="/perfis" class="flex items-center space-x-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white w-full">
          <UserGroupIcon class="h-6 w-6" />
          <span>Usuários</span>
          <span v-if="mostrarBadgePerfis" class="ml-auto bg-red-500 text-white text-[10px] font-bold px-2 py-0.5 rounded-full">
            {{ countUsuarioSolicitacoesPendentes }}
          </span>
        </router-link>

        <router-link v-if="authStore.isAuthenticated" to="/suporte" class="flex items-center space-x-2 py-2.5 px-4 rounded transition duration-200 hover:bg-paper-active-link hover:text-white w-full">
          <LifebuoyIcon class="h-6 w-6 shrink-0" />
          <span>Suporte</span>
          <span v-if="mostrarBadgeSuporte" class="ml-auto bg-red-500 text-white text-[10px] font-bold px-2 py-0.5 rounded-full tabular-nums">
            {{ countAlertasSuporte }}
          </span>
        </router-link>

        <div v-if="authStore.isAuthenticated" class="pt-3 mt-3 border-t border-white/20">
          <a
            href="http://10.34.3.49:8080/lec/"
            target="_blank"
            rel="noopener noreferrer"
            class="flex items-center space-x-2.5 py-2.5 px-3 rounded transition duration-200 hover:bg-paper-active-link hover:text-white w-full"
            title="Abrir o Sistema LEC em nova aba"
          >
            <div class="bg-white rounded px-1.5 py-0.5 shrink-0 shadow-xs flex items-center justify-center">
              <img :src="logoSistemaLec" alt="Sistema LEC" class="h-5 w-auto object-contain" />
            </div>
            <span class="text-sm font-semibold whitespace-nowrap">Acesso Sistema LEC</span>
          </a>
        </div>
      </nav>
    </aside>

    <!-- Content -->
    <div class="flex-1 flex flex-col bg-paper-bg overflow-y-auto h-full">
      <header class="flex justify-between items-center p-6 bg-white/80 backdrop-blur-md border-b border-gray-300 sticky top-0 z-10">
        <div>
          <h1 class="text-2xl font-semibold text-paper-text">{{ $route.name }}</h1>
        </div>
        <div class="flex items-center space-x-4">
          <!-- Profile Switcher -->
          <div v-if="authStore.isAuthenticated" class="flex items-center space-x-2 bg-gray-50 border border-gray-200 rounded-lg px-2.5 py-1.5 shadow-sm">
            <span class="text-[10px] uppercase font-bold text-gray-400">Perfil:</span>
            <select 
              v-if="perfisStore.podeAlternarPerfil"
              v-model="perfisStore.perfilAtivoId"
              @change="perfisStore.setPerfilAtivo(perfisStore.perfilAtivoId)"
              class="text-xs font-semibold bg-transparent border-none focus:ring-0 text-gray-700 cursor-pointer"
            >
              <option v-for="perf in (authStore.isAdmin ? perfisStore.perfis : perfisStore.perfisDoUsuario)" :key="perf.id" :value="perf.id">
                {{ perf.nome }}
              </option>
            </select>
            <span v-else class="text-xs font-semibold text-gray-700 px-1">
              {{ perfisStore.perfilAtivo.nome }}
            </span>
          </div>

          <router-link v-if="!authStore.isAuthenticated" to="/login">
            <Button variant="primary">
              <template #icon>
                <ArrowRightOnRectangleIcon class="h-5 w-5" />
              </template>
              Login
            </Button>
          </router-link>
          <ProfileDropdown v-else />
        </div>
      </header>
      <main class="flex-1">
        <div class="container py-4 md:py-6">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  UsersIcon,
  Bars3Icon,
  ArrowRightOnRectangleIcon,
  ComputerDesktopIcon,
  ClipboardDocumentListIcon,
  ChevronDownIcon,
  MapIcon,
  ClockIcon,
  UserGroupIcon,
  LifebuoyIcon,
} from '@heroicons/vue/24/outline';
import ProfileDropdown from '../components/ProfileDropdown.vue';
import Button from '../components/Button.vue';
import api from '../services/api';
import { useAuthStore } from '../stores/auth';
import { usePerfisStore } from '../stores/perfis';
import HospitalIcon from '../components/HospitalIcon.vue';
import logoSistemaLec from '../assets/logo-sistema-lec.png';

const sidebarOpen = ref(false);
const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();
const perfisStore = usePerfisStore();

const countPendentes = ref(0);
const countAlertasNavegacao = ref(0);
const countUsuarioSolicitacoesPendentes = ref(0);
const countAlertasSuporte = ref(0);
const outrasSolicitacoesAberto = ref(route.path.startsWith('/outras-solicitacoes'));
const alertasOutrasSolicitacoes = ref({
  total: 0,
  URGENCIA: 0,
  INTERNADO: 0,
  SUBSTITUICAO_LEC: 0,
});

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

const carregarCountPendentes = async () => {
  if (!authStore.isAuthenticated || !perfisStore.acessoMenusLecPermitido) {
    countPendentes.value = 0;
    return;
  }
  try {
    const { data } = await api.get('/api/solicitacoes/pendentes-resumo');
    let list = Array.isArray(data) ? data : [];
    
    const pAtivo = perfisStore.perfilAtivo;
    if (pAtivo && pAtivo.tipo === 'ESPECIALIDADE' && pAtivo.especialidade) {
      list = list.filter((s: any) => s.especialidade && isSameSpecialty(s.especialidade, pAtivo.especialidade));
    }
    
    countPendentes.value = list.length;
  } catch (error) {
    console.error('Erro ao carregar count pendentes', error);
  }
};

const carregarCountUsuarioSolicitacoes = async () => {
  if (!authStore.isAuthenticated) return;
  const pAtivo = perfisStore.perfilAtivo;
  if (!pAtivo || (pAtivo.tipo !== 'ADMIN' && pAtivo.tipo !== 'GESTAO_LEC')) {
    countUsuarioSolicitacoesPendentes.value = 0;
    return;
  }
  try {
    const { data } = await api.get('/api/usuarios/solicitacoes/count');
    countUsuarioSolicitacoesPendentes.value = data.count;
  } catch (error) {
    console.error('Erro ao carregar count de solicitações de usuário', error);
  }
};

const carregarCountAlertasNavegacao = async () => {
  if (!authStore.isAuthenticated) return;
  const pAtivo = perfisStore.perfilAtivo;
  if (!pAtivo || (pAtivo.tipo !== 'ADMIN' && pAtivo.tipo !== 'GESTAO_LEC')) {
    countAlertasNavegacao.value = 0;
    return;
  }
  try {
    const { data } = await api.get('/api/navegacao/alertas/count');
    countAlertasNavegacao.value = Number(data?.count || 0);
  } catch (error) {
    console.error('Erro ao carregar count de alertas da navegação', error);
  }
};

const carregarCountOutrasSolicitacoes = async () => {
  if (!authStore.isAuthenticated) return;
  const pAtivo = perfisStore.perfilAtivo;
  if (!pAtivo || (pAtivo.tipo !== 'ADMIN' && pAtivo.tipo !== 'GESTAO_LEC')) {
    alertasOutrasSolicitacoes.value = { total: 0, URGENCIA: 0, INTERNADO: 0, SUBSTITUICAO_LEC: 0 };
    return;
  }
  try {
    const { data } = await api.get('/api/outras-solicitacoes/alertas/count');
    alertasOutrasSolicitacoes.value = {
      total: Number(data?.total || 0),
      URGENCIA: Number(data?.URGENCIA || 0),
      INTERNADO: Number(data?.INTERNADO || 0),
      SUBSTITUICAO_LEC: Number(data?.SUBSTITUICAO_LEC || 0),
    };
  } catch (error) {
    console.error('Erro ao carregar count de outras solicitações', error);
  }
};

const carregarCountAlertasSuporte = async () => {
  if (!authStore.isAuthenticated) {
    countAlertasSuporte.value = 0;
    return;
  }
  const pAtivo = perfisStore.perfilAtivo;
  if (!pAtivo || (pAtivo.tipo !== 'ADMIN' && pAtivo.tipo !== 'GESTAO_LEC')) {
    countAlertasSuporte.value = 0;
    return;
  }
  try {
    const { data } = await api.get('/api/suporte/alertas/count', {
      params: { perfil_id: pAtivo.id },
    });
    countAlertasSuporte.value = Number(data?.count || 0);
  } catch (error) {
    console.error('Erro ao carregar count de alertas do suporte', error);
  }
};

const mostrarBadgeSistemaLec = computed(() => {
  const p = perfisStore.perfilAtivo;
  return p && (p.tipo === 'ADMIN' || p.tipo === 'GESTAO_LEC') && countPendentes.value > 0;
});

const mostrarBadgeNavegacao = computed(() => {
  const p = perfisStore.perfilAtivo;
  return p && (p.tipo === 'ADMIN' || p.tipo === 'GESTAO_LEC') && countAlertasNavegacao.value > 0;
});

const mostrarBadgePerfis = computed(() => {
  const p = perfisStore.perfilAtivo;
  return p && (p.tipo === 'ADMIN' || p.tipo === 'GESTAO_LEC') && countUsuarioSolicitacoesPendentes.value > 0;
});

const mostrarBadgeSuporte = computed(() => {
  const p = perfisStore.perfilAtivo;
  return p && (p.tipo === 'ADMIN' || p.tipo === 'GESTAO_LEC') && countAlertasSuporte.value > 0;
});

const verificarAcessoRotaAtual = () => {
  if (!authStore.isAuthenticated || perfisStore.perfis.length === 0) return;
  const p = perfisStore.perfilAtivo;
  if (
    p?.tipo === 'ESPECIALIDADE' &&
    !perfisStore.acessoMenusLecPermitido &&
    (route.path === '/interacoes' || route.path === '/pacientes')
  ) {
    router.replace('/historico');
  }
};

// Monitora login, token/perfil ativo e alterações de rotas para atualizar o count e validar acesso
watch([() => authStore.isAuthenticated, () => authStore.accessToken, () => perfisStore.perfilAtivoId, () => perfisStore.acessoMenusLecPermitido, () => route.path], () => {
  verificarAcessoRotaAtual();
  carregarCountPendentes();
  carregarCountAlertasNavegacao();
  carregarCountUsuarioSolicitacoes();
  carregarCountOutrasSolicitacoes();
  carregarCountAlertasSuporte();
  if (route.path.startsWith('/outras-solicitacoes')) {
    outrasSolicitacoesAberto.value = true;
  }
}, { immediate: true });

let intervalId: any = null;

onMounted(async () => {
  await perfisStore.fetchPerfis();
  verificarAcessoRotaAtual();
  carregarCountPendentes();
  carregarCountAlertasNavegacao();
  carregarCountUsuarioSolicitacoes();
  carregarCountOutrasSolicitacoes();
  carregarCountAlertasSuporte();
  window.addEventListener('navegacao-alertas-updated', carregarCountAlertasNavegacao);
  window.addEventListener('outras-solicitacoes-alertas-updated', carregarCountOutrasSolicitacoes);
  window.addEventListener('suporte-alertas-updated', carregarCountAlertasSuporte);
  intervalId = setInterval(() => {
    if (authStore.isAuthenticated) {
      perfisStore.fetchPerfis(true).then(() => verificarAcessoRotaAtual());
    }
    carregarCountPendentes();
    carregarCountAlertasNavegacao();
    carregarCountUsuarioSolicitacoes();
    carregarCountOutrasSolicitacoes();
    carregarCountAlertasSuporte();
  }, 10000);
});

onUnmounted(() => {
  window.removeEventListener('navegacao-alertas-updated', carregarCountAlertasNavegacao);
  window.removeEventListener('outras-solicitacoes-alertas-updated', carregarCountOutrasSolicitacoes);
  window.removeEventListener('suporte-alertas-updated', carregarCountAlertasSuporte);
  if (intervalId) clearInterval(intervalId);
});

// Close sidebar on route change
watch(() => route.path, () => {
  sidebarOpen.value = false;
});
</script>