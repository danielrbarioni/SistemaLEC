import { createRouter, createWebHistory, NavigationGuardNext } from 'vue-router';
import { useAuthStore } from '../stores/auth';
import { usePerfisStore } from '../stores/perfis';
import { useToast } from 'vue-toastification';
import Login from '../views/Login.vue';

import Pacientes from '../views/Pacientes.vue';
import InteracoesLec from '../views/InteracoesLec.vue';
import NavegacaoLec from '../views/NavegacaoLec.vue';
import OutrasSolicitacoesInclusao from '../views/OutrasSolicitacoesInclusao.vue';
import SubstituicaoLec from '../views/SubstituicaoLec.vue';
import Perfis from '../views/Perfis.vue';
import Suporte from '../views/Suporte.vue';
import Historico from '../views/Historico.vue';


const routes = [
  {
    path: '/',
    redirect: '/interacoes',
  },
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: { layout: 'LoginLayout' },
  },
  {
    path: '/pacientes',
    name: 'Pacientes LEC',
    component: Pacientes,
    meta: { requiresAuth: true },
  },
  {
    path: '/interacoes',
    name: 'Solicitações LEC',
    component: InteracoesLec,
    meta: { requiresAuth: true },
  },
  {
    path: '/outras-solicitacoes/urgencia',
    name: 'Outras Solicitações — Urgência',
    component: OutrasSolicitacoesInclusao,
    props: { categoria: 'URGENCIA' },
    meta: { requiresAuth: true },
  },
  {
    path: '/outras-solicitacoes/internado',
    name: 'Outras Solicitações — Internado',
    component: OutrasSolicitacoesInclusao,
    props: { categoria: 'INTERNADO' },
    meta: { requiresAuth: true },
  },
  {
    path: '/outras-solicitacoes/substituicao-lec',
    name: 'Outras Solicitações — Substituição LEC',
    component: SubstituicaoLec,
    meta: { requiresAuth: true },
  },
  {
    path: '/navegacao',
    name: 'Jornada Pré-operatória',
    component: NavegacaoLec,
    meta: { requiresAuth: true },
  },
  {
    path: '/historico',
    name: 'Histórico',
    component: Historico,
    meta: { requiresAuth: true },
  },
  {
    path: '/perfis',
    name: 'Usuários',
    component: Perfis,
    meta: { requiresAuth: true },
  },
  {
    path: '/suporte',
    name: 'Suporte',
    component: Suporte,
    meta: { requiresAuth: true },
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  linkActiveClass: 'bg-paper-active-link',
  linkExactActiveClass: 'bg-paper-active-link',
});

router.beforeEach((to, _from, next: NavigationGuardNext) => {
  const authStore = useAuthStore();

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({ name: 'Login' });
  } else {
    const perfisStore = usePerfisStore();
    const perfilTipo = perfisStore.perfilAtivo?.tipo;

    if (perfilTipo === 'NENHUM' || perfilTipo === 'OBSERVADOR' || perfilTipo === 'BLOCO_CIRURGICO') {
      if (to.path !== '/perfis' && to.path !== '/suporte' && to.name !== 'Login' && to.name !== 'Usuários' && to.name !== 'Perfis' && to.name !== 'Suporte') {
        try {
          if (perfilTipo !== 'BLOCO_CIRURGICO') {
            const toast = useToast();
            toast.error('Solicite criação de usuário e associação a um perfil, no menu Usuários');
          }
        } catch {
          // Fallback silencioso ou alert se toast falhar
        }
        next({ path: '/perfis' });
        return;
      }
    }

    if (
      (to.path === '/interacoes' || to.path === '/pacientes') &&
      perfisStore.perfis.length > 0 &&
      perfilTipo === 'ESPECIALIDADE' &&
      !perfisStore.acessoMenusLecPermitido
    ) {
      if (_from.name && _from.name !== 'Login' && _from.path !== '/') {
        try {
          const toast = useToast();
          toast.warning('Os menus Solicitações LEC e Pacientes LEC estão desabilitados para esta especialidade.');
        } catch {
          // Fallback silencioso
        }
      }
      next({ path: '/historico' });
      return;
    }

    if (to.path === '/navegacao') {
      if (perfilTipo !== 'ADMIN' && perfilTipo !== 'GESTAO_LEC') {
        next({ path: perfisStore.acessoMenusLecPermitido ? '/interacoes' : '/historico' });
        return;
      }
    }

    if (to.path.startsWith('/outras-solicitacoes')) {
      if (perfilTipo !== 'ADMIN' && perfilTipo !== 'GESTAO_LEC') {
        next({ path: perfisStore.acessoMenusLecPermitido ? '/interacoes' : '/historico' });
        return;
      }
    }

    next();
  }
});

export default router;
