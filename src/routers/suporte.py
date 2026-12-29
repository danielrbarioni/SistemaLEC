import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.auth import auth_handler
from ..helpers.historico_helper import registrar_evento_historico
from ..models.profile import Profile
from ..models.solicitacao import Solicitacao
from ..models.suporte import SuporteSolicitacao
from ..models.user import User
from ..resources.database import get_app_db_session
from .perfil import get_current_user_role

router = APIRouter(
    prefix="/suporte",
    tags=["Suporte"],
    dependencies=[Depends(auth_handler.decode_token)],
)

DESTINOS_VALIDOS = {
    "ADMIN": "Admin",
    "GESTAO_LEC": "Gestão LEC",
}

DECISOES_VALIDAS = {"ATENDIDA", "NAO_ATENDIDA"}

_TABELA_SUPORTE_GARANTIDA = False


async def _garantir_tabela_suporte(db: AsyncSession) -> None:
    """Garante de forma idempotente a criação da tabela suporte_solicitacoes sem tocar em main.py."""
    global _TABELA_SUPORTE_GARANTIDA
    if _TABELA_SUPORTE_GARANTIDA:
        return
    ddl_stmts = [
        """
        CREATE TABLE IF NOT EXISTS suporte_solicitacoes (
            id VARCHAR PRIMARY KEY,
            perfil_origem_id VARCHAR NOT NULL,
            perfil_origem_nome VARCHAR NOT NULL,
            perfil_origem_tipo VARCHAR NOT NULL,
            especialidade_origem VARCHAR,
            usuario_solicitante VARCHAR NOT NULL,
            perfil_destino VARCHAR NOT NULL,
            mensagem TEXT NOT NULL,
            status VARCHAR NOT NULL DEFAULT 'PENDENTE',
            data_criacao VARCHAR NOT NULL,
            usuario_resposta VARCHAR,
            perfil_resposta VARCHAR,
            data_resposta VARCHAR,
            comentario_resposta TEXT,
            transferencias_json TEXT,
            historico_solicitacao_id VARCHAR
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_suporte_solicitacoes_origem ON suporte_solicitacoes (perfil_origem_id)",
        "CREATE INDEX IF NOT EXISTS ix_suporte_solicitacoes_destino ON suporte_solicitacoes (perfil_destino)",
        "CREATE INDEX IF NOT EXISTS ix_suporte_solicitacoes_status ON suporte_solicitacoes (status)",
    ]
    for stmt in ddl_stmts:
        await db.execute(text(stmt))
    try:
        await db.execute(text("ALTER TABLE suporte_solicitacoes ADD COLUMN transferencias_json TEXT"))
    except Exception:
        pass
    await db.commit()
    _TABELA_SUPORTE_GARANTIDA = True


def _parse_transferencias(raw_json: Optional[str]) -> List[Dict[str, Any]]:
    if not raw_json:
        return []
    try:
        data = json.loads(raw_json)
        return data if isinstance(data, list) else []
    except Exception:
        return []


async def _usuario_possui_privilegio_admin(user_info: dict, db: AsyncSession) -> bool:
    username = str(user_info.get("username") or user_info.get("sub") or "").strip()
    if (
        username.lower() == "admin"
        or user_info.get("is_admin") is True
        or user_info.get("is_admin_user") is True
        or "GLO-SEC-HCPE-SETISD" in (user_info.get("groups") or [])
        or "GLO-SEC-HCPE-SETISD" in (user_info.get("original_groups") or [])
        or any(
            (p.get("tipo") == "ADMIN" or p.get("perfil_id") == "ADMIN")
            for p in (user_info.get("available_profiles") or [])
            if isinstance(p, dict)
        )
    ):
        return True
    if username:
        stmt_adm = select(User).where(
            func.lower(User.username) == func.lower(username),
            User.perfil_id == "ADMIN",
        )
        res_adm = await db.execute(stmt_adm)
        if res_adm.scalar_one_or_none() is not None:
            return True
    return False


async def _resolver_perfil_ativo(
    user_info: dict,
    db: AsyncSession,
    perfil_id_solicitado: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Resolve de forma segura o perfil ativo do usuário a partir do JWT + cadastro de perfis.
    Quando `perfil_id_solicitado` é informado pelo frontend, valida estritamente no backend
    se o usuário autenticado possui permissão para atuar sob aquele perfil.
    """
    perfil_tipo = str(get_current_user_role(user_info) or "NENHUM").strip().upper()
    perfil_id = str(user_info.get("perfil_id") or "").strip()
    especialidade = user_info.get("especialidade")
    perfil_nome = str(user_info.get("perfil_nome") or "").strip()

    req_pid = perfil_id_solicitado.strip() if isinstance(perfil_id_solicitado, str) else ""
    if req_pid:
        eh_admin_real = await _usuario_possui_privilegio_admin(user_info, db)
        autorizado = eh_admin_real or req_pid == perfil_id or req_pid in ("NENHUM", "OBSERVADOR")
        if not autorizado:
            avail = user_info.get("available_profiles") or []
            if any(isinstance(p, dict) and str(p.get("perfil_id") or "") == req_pid for p in avail):
                autorizado = True
        if not autorizado:
            username = str(user_info.get("username") or user_info.get("sub") or "").strip()
            if username:
                res_u = await db.execute(
                    select(User).where(
                        func.lower(User.username) == func.lower(username),
                        User.perfil_id == req_pid,
                    )
                )
                if res_u.scalar_one_or_none() is not None:
                    autorizado = True
        if not autorizado:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuário não possui permissão para atuar sob o perfil informado.",
            )
        perfil_id = req_pid
        perfil_nome = ""
        especialidade = None

    if not perfil_id:
        if perfil_tipo == "ADMIN":
            perfil_id = "ADMIN"
        elif perfil_tipo == "GESTAO_LEC":
            perfil_id = "GESTAO_LEC"
        elif perfil_tipo in ("EPO_GENERALISTA", "BLOCO_CIRURGICO", "NENHUM", "OBSERVADOR"):
            perfil_id = perfil_tipo
        else:
            perfil_id = "NENHUM"

    prof_db = None
    if perfil_id:
        res = await db.execute(select(Profile).where(Profile.id == perfil_id))
        prof_db = res.scalar_one_or_none()

    if prof_db:
        perfil_tipo = str(prof_db.tipo or perfil_tipo).strip().upper()
        perfil_nome = str(prof_db.nome or perfil_nome or perfil_id).strip()
        especialidade = prof_db.especialidade or especialidade
    else:
        pid_up = perfil_id.upper()
        if pid_up in ("ADMIN", "GESTAO_LEC", "EPO_GENERALISTA", "BLOCO_CIRURGICO", "NENHUM", "OBSERVADOR"):
            perfil_tipo = pid_up
        fallback_nomes = {
            "ADMIN": "Admin",
            "GESTAO_LEC": "Gestão LEC",
            "EPO_GENERALISTA": "EPO GENERALISTA",
            "BLOCO_CIRURGICO": "BLOCO CIRÚRGICO",
            "NENHUM": "NENHUM",
            "OBSERVADOR": "NENHUM",
        }
        if not perfil_nome:
            perfil_nome = fallback_nomes.get(pid_up) or fallback_nomes.get(perfil_tipo) or perfil_id

    return {
        "id": perfil_id,
        "nome": perfil_nome,
        "tipo": perfil_tipo,
        "especialidade": especialidade,
    }


def _serializar_suporte(obj: SuporteSolicitacao) -> Dict[str, Any]:
    transferencias = _parse_transferencias(obj.transferencias_json)
    dest_cod = str(obj.perfil_destino or "").strip().upper()
    return {
        "id": obj.id,
        "perfil_origem_id": obj.perfil_origem_id,
        "perfil_origem_nome": obj.perfil_origem_nome,
        "perfil_origem_tipo": obj.perfil_origem_tipo,
        "especialidade_origem": obj.especialidade_origem,
        "usuario_solicitante": obj.usuario_solicitante,
        "perfil_destino": dest_cod,
        "perfil_destino_label": DESTINOS_VALIDOS.get(dest_cod, dest_cod),
        "mensagem": obj.mensagem,
        "status": obj.status,
        "data_criacao": obj.data_criacao,
        "usuario_resposta": obj.usuario_resposta,
        "perfil_resposta": obj.perfil_resposta,
        "data_resposta": obj.data_resposta,
        "comentario_resposta": obj.comentario_resposta,
        "transferencias": transferencias,
        "historico_solicitacao_id": obj.historico_solicitacao_id,
    }


class SuporteCriarPayload(BaseModel):
    perfil_destino: str  # ADMIN | GESTAO_LEC
    mensagem: str
    perfil_id: Optional[str] = None


class SuporteResponderPayload(BaseModel):
    decisao: str  # ATENDIDA | NAO_ATENDIDA
    comentario_resposta: Optional[str] = None
    perfil_id: Optional[str] = None


class SuporteTransferirPayload(BaseModel):
    comentario: Optional[str] = None
    perfil_id: Optional[str] = None


@router.get("/alertas/count", response_model=dict)
async def obter_contagem_alertas_suporte(
    perfil_id: Optional[str] = None,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Retorna a quantidade de solicitações de suporte PENDENTES destinadas ao perfil ativo.
    - Para ADMIN: conta exclusivamente pendências com perfil_destino == 'ADMIN' (nunca GESTAO_LEC).
    - Para GESTAO_LEC: conta exclusivamente pendências com perfil_destino == 'GESTAO_LEC'.
    - Para os demais perfis: retorna 0.
    """
    await _garantir_tabela_suporte(db)
    perfil = await _resolver_perfil_ativo(user_info, db, perfil_id_solicitado=perfil_id)
    tipo = perfil["tipo"]

    if tipo not in ("ADMIN", "GESTAO_LEC"):
        return {"count": 0, "perfil_ativo_tipo": tipo}

    stmt = select(func.count(SuporteSolicitacao.id)).where(
        SuporteSolicitacao.perfil_destino == tipo,
        SuporteSolicitacao.status == "PENDENTE",
    )
    res = await db.execute(stmt)
    total = int(res.scalar() or 0)
    return {"count": total, "perfil_ativo_tipo": tipo}


@router.get("/solicitacoes", response_model=dict)
async def listar_solicitacoes_suporte(
    perfil_id: Optional[str] = None,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Retorna as listas de solicitações de suporte de acordo com o perfil ativo:
    - enviadas_meu_perfil (todos exceto ADMIN; especialidades veem apenas as da sua especialidade específica): DESC por data_criacao.
    - recebidas_pendentes (ADMIN ou GESTAO_LEC): ASC por data_criacao (mais antiga -> mais recente).
    - recebidas_respondidas (ADMIN ou GESTAO_LEC): DESC por data_resposta (mais recente -> mais antiga).
    - acompanhamento_gestao_lec_pendentes (apenas ADMIN): ASC por data_criacao.
    - acompanhamento_gestao_lec_respondidas (apenas ADMIN): DESC por data_resposta.
    """
    await _garantir_tabela_suporte(db)
    perfil = await _resolver_perfil_ativo(user_info, db, perfil_id_solicitado=perfil_id)
    tipo = perfil["tipo"]
    perfil_id = perfil["id"]

    enviadas_meu_perfil: List[Dict[str, Any]] = []
    recebidas_pendentes: List[Dict[str, Any]] = []
    recebidas_respondidas: List[Dict[str, Any]] = []
    acompanhamento_gestao_lec_pendentes: List[Dict[str, Any]] = []
    acompanhamento_gestao_lec_respondidas: List[Dict[str, Any]] = []

    if tipo != "ADMIN":
        stmt_env = (
            select(SuporteSolicitacao)
            .where(SuporteSolicitacao.perfil_origem_id == perfil_id)
            .order_by(SuporteSolicitacao.data_criacao.desc(), SuporteSolicitacao.id.desc())
        )
        res_env = await db.execute(stmt_env)
        enviadas_meu_perfil = [_serializar_suporte(r) for r in res_env.scalars().all()]

    if tipo in ("ADMIN", "GESTAO_LEC"):
        stmt_pend = (
            select(SuporteSolicitacao)
            .where(
                SuporteSolicitacao.perfil_destino == tipo,
                SuporteSolicitacao.status == "PENDENTE",
            )
            .order_by(SuporteSolicitacao.data_criacao.asc(), SuporteSolicitacao.id.asc())
        )
        res_pend = await db.execute(stmt_pend)
        recebidas_pendentes = [_serializar_suporte(r) for r in res_pend.scalars().all()]

        stmt_resp = (
            select(SuporteSolicitacao)
            .where(
                SuporteSolicitacao.perfil_destino == tipo,
                SuporteSolicitacao.status != "PENDENTE",
            )
            .order_by(SuporteSolicitacao.data_resposta.desc(), SuporteSolicitacao.data_criacao.desc())
        )
        res_resp = await db.execute(stmt_resp)
        recebidas_respondidas = [_serializar_suporte(r) for r in res_resp.scalars().all()]

    if tipo == "ADMIN":
        stmt_gl_pend = (
            select(SuporteSolicitacao)
            .where(
                SuporteSolicitacao.perfil_destino == "GESTAO_LEC",
                SuporteSolicitacao.status == "PENDENTE",
            )
            .order_by(SuporteSolicitacao.data_criacao.asc(), SuporteSolicitacao.id.asc())
        )
        res_gl_pend = await db.execute(stmt_gl_pend)
        acompanhamento_gestao_lec_pendentes = [_serializar_suporte(r) for r in res_gl_pend.scalars().all()]

        stmt_gl_resp = (
            select(SuporteSolicitacao)
            .where(
                SuporteSolicitacao.perfil_destino == "GESTAO_LEC",
                SuporteSolicitacao.status != "PENDENTE",
            )
            .order_by(SuporteSolicitacao.data_resposta.desc(), SuporteSolicitacao.data_criacao.desc())
        )
        res_gl_resp = await db.execute(stmt_gl_resp)
        acompanhamento_gestao_lec_respondidas = [_serializar_suporte(r) for r in res_gl_resp.scalars().all()]

    return {
        "perfil_ativo": perfil,
        "enviadas_meu_perfil": enviadas_meu_perfil,
        "recebidas_pendentes": recebidas_pendentes,
        "recebidas_respondidas": recebidas_respondidas,
        "acompanhamento_gestao_lec_pendentes": acompanhamento_gestao_lec_pendentes,
        "acompanhamento_gestao_lec_respondidas": acompanhamento_gestao_lec_respondidas,
    }


@router.post("/solicitacoes", response_model=dict, status_code=status.HTTP_201_CREATED)
async def criar_solicitacao_suporte(
    payload: SuporteCriarPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Cria uma nova solicitação de suporte respeitando as restrições do perfil ativo."""
    await _garantir_tabela_suporte(db)
    perfil = await _resolver_perfil_ativo(user_info, db, perfil_id_solicitado=payload.perfil_id)
    tipo = perfil["tipo"]

    if tipo == "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="O perfil Admin não pode enviar solicitações de suporte, apenas responder.",
        )

    dest = str(payload.perfil_destino or "").strip().upper()
    if dest not in DESTINOS_VALIDOS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selecione um perfil destinatário válido (Admin ou Gestão LEC).",
        )

    if tipo == "GESTAO_LEC" and dest != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O perfil Gestão LEC só pode enviar solicitações de suporte para o perfil Admin.",
        )

    msg = str(payload.mensagem or "").strip()
    if not msg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A mensagem da solicitação de suporte é obrigatória.",
        )
    if len(msg) > 4000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A mensagem deve ter no máximo 4000 caracteres.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "usuario").strip()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    novo_id = str(uuid.uuid4())[:8]
    dest_label = DESTINOS_VALIDOS[dest]

    esp_hist = (perfil.get("especialidade") or "").strip() if tipo == "ESPECIALIDADE" else ""

    hist_ev = await registrar_evento_historico(
        db=db,
        tipo="SUPORTE_SOLICITACAO",
        origem_menu="Suporte",
        evento_tipo="SOLICITACAO",
        detalhes=(
            f"[Suporte · #{novo_id}] Solicitação enviada por {perfil['nome']} para {dest_label}.\n"
            f"Mensagem: {msg}"
        ),
        status="PENDENTE",
        especialidade=esp_hist or "—",
        procedimento=f"Destino: {dest_label}",
        codigo_paciente=0,
        nome_paciente="—",
        perfil_executor=perfil["nome"],
        usuario=username,
    )

    obj = SuporteSolicitacao(
        id=novo_id,
        perfil_origem_id=perfil["id"],
        perfil_origem_nome=perfil["nome"],
        perfil_origem_tipo=tipo,
        especialidade_origem=esp_hist or None,
        usuario_solicitante=username,
        perfil_destino=dest,
        mensagem=msg,
        status="PENDENTE",
        data_criacao=now_str,
        transferencias_json="[]",
        historico_solicitacao_id=hist_ev.id,
    )
    db.add(obj)
    await db.commit()
    return _serializar_suporte(obj)


@router.post("/solicitacoes/{solicitacao_id}/responder", response_model=dict)
async def responder_solicitacao_suporte(
    solicitacao_id: str,
    payload: SuporteResponderPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Registra atendimento (ATENDIDA ou NAO_ATENDIDA) e comentário de resposta pelo perfil destinatário."""
    await _garantir_tabela_suporte(db)
    perfil = await _resolver_perfil_ativo(user_info, db, perfil_id_solicitado=payload.perfil_id)
    tipo = perfil["tipo"]

    res = await db.execute(select(SuporteSolicitacao).where(SuporteSolicitacao.id == solicitacao_id))
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação de suporte não encontrada.")
    if obj.status != "PENDENTE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Esta solicitação de suporte já foi respondida.")

    if tipo not in ("ADMIN", "GESTAO_LEC") or tipo != obj.perfil_destino:
        dest_label = DESTINOS_VALIDOS.get(obj.perfil_destino, obj.perfil_destino)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Apenas o perfil destinatário ({dest_label}) pode responder a esta solicitação.",
        )

    decisao = str(payload.decisao or "").strip().upper()
    if decisao not in DECISOES_VALIDAS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A decisão deve ser ATENDIDA ou NAO_ATENDIDA.",
        )

    comentario = str(payload.comentario_resposta or "").strip()
    if decisao == "NAO_ATENDIDA" and not comentario:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O comentário de resposta é obrigatório em caso de não atendimento.",
        )
    if len(comentario) > 4000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O comentário de resposta deve ter no máximo 4000 caracteres.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dest_label = DESTINOS_VALIDOS[obj.perfil_destino]
    status_hist = "APROVADO" if decisao == "ATENDIDA" else "REJEITADO"

    obj.status = decisao
    obj.usuario_resposta = username
    obj.perfil_resposta = dest_label
    obj.data_resposta = now_str
    obj.comentario_resposta = comentario or None

    # Atualiza status da solicitação original no Histórico (evita permanecer como PENDENTE após resposta)
    if obj.historico_solicitacao_id:
        res_orig = await db.execute(select(Solicitacao).where(Solicitacao.id == obj.historico_solicitacao_id))
        orig_hist = res_orig.scalar_one_or_none()
        if orig_hist:
            orig_hist.status = status_hist

    verbo = "Atendeu" if decisao == "ATENDIDA" else "Não atendeu"
    status_txt = "Atendida" if decisao == "ATENDIDA" else "Não atendida"
    detalhes_resp = (
        f"{verbo} a solicitação #{obj.id} (Suporte · origem: {obj.perfil_origem_nome} ➔ destino: {dest_label})."
        + (f"\nComentário: {comentario}" if comentario else "")
    )

    await registrar_evento_historico(
        db=db,
        tipo="SUPORTE_SOLICITACAO",
        origem_menu="Suporte",
        evento_tipo="RESPOSTA",
        detalhes=detalhes_resp,
        status=status_hist,
        especialidade=obj.especialidade_origem or "—",
        procedimento=f"Destino: {dest_label} ({status_txt})",
        codigo_paciente=0,
        nome_paciente="—",
        perfil_executor=dest_label,
        usuario=username,
    )

    await db.commit()
    return _serializar_suporte(obj)


@router.post("/solicitacoes/{solicitacao_id}/transferir", response_model=dict)
async def transferir_solicitacao_suporte(
    solicitacao_id: str,
    payload: SuporteTransferirPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Transfere uma solicitação PENDENTE entre Gestão LEC e Admin (e vice-versa),
    com comentário opcional e registro completo no histórico.
    """
    await _garantir_tabela_suporte(db)
    perfil = await _resolver_perfil_ativo(user_info, db, perfil_id_solicitado=payload.perfil_id)
    tipo = perfil["tipo"]

    res = await db.execute(select(SuporteSolicitacao).where(SuporteSolicitacao.id == solicitacao_id))
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação de suporte não encontrada.")
    if obj.status != "PENDENTE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Apenas solicitações pendentes podem ser transferidas.",
        )

    if tipo not in ("ADMIN", "GESTAO_LEC") or tipo != obj.perfil_destino:
        dest_label = DESTINOS_VALIDOS.get(obj.perfil_destino, obj.perfil_destino)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Apenas o perfil destinatário atual ({dest_label}) pode transferir esta solicitação.",
        )

    de_cod = obj.perfil_destino
    para_cod = "ADMIN" if de_cod == "GESTAO_LEC" else "GESTAO_LEC"

    if para_cod == "GESTAO_LEC" and obj.perfil_origem_tipo == "GESTAO_LEC":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Não é possível transferir esta solicitação para Gestão LEC pois ela foi enviada pelo próprio perfil Gestão LEC.",
        )

    comentario = str(payload.comentario or "").strip()
    if len(comentario) > 4000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O comentário da transferência deve ter no máximo 4000 caracteres.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    de_label = DESTINOS_VALIDOS[de_cod]
    para_label = DESTINOS_VALIDOS[para_cod]

    transferencias = _parse_transferencias(obj.transferencias_json)
    transferencias.append({
        "de": de_cod,
        "de_label": de_label,
        "para": para_cod,
        "para_label": para_label,
        "usuario": username,
        "perfil": de_label,
        "data": now_str,
        "comentario": comentario or None,
    })
    obj.transferencias_json = json.dumps(transferencias, ensure_ascii=False)
    obj.perfil_destino = para_cod

    detalhes_tr = (
        f"Transferiu a solicitação #{obj.id} (Suporte · origem: {obj.perfil_origem_nome}) "
        f"de {de_label} para {para_label}."
        + (f"\nComentário da transferência: {comentario}" if comentario else "")
    )

    await registrar_evento_historico(
        db=db,
        tipo="SUPORTE_TRANSFERENCIA",
        origem_menu="Suporte",
        evento_tipo="ALTERACAO",
        detalhes=detalhes_tr,
        status="PENDENTE",
        especialidade=obj.especialidade_origem or "—",
        procedimento=f"Transferência: {de_label} ➔ {para_label}",
        codigo_paciente=0,
        nome_paciente="—",
        perfil_executor=de_label,
        usuario=username,
    )

    await db.commit()
    return _serializar_suporte(obj)
