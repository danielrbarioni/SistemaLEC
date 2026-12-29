import json
import re
import time
import uuid
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.auth import auth_handler
from ..helpers.historico_helper import registrar_evento_historico
from ..helpers.string_helper import aplicar_nome_social_dict
from ..models.navegacao_config import (
    NavegacaoConfig,
    NavegacaoClassificacao,
    NavegacaoObservacao,
    NavegacaoEstadoPaciente,
    NavegacaoTransicaoAghu,
)
from ..models.solicitacao import Solicitacao
from ..resources.database import get_aghu_db_session, get_app_db_session

router = APIRouter(
    prefix="/api/navegacao",
    tags=["Navegacao"],
    dependencies=[Depends(auth_handler.decode_token)],
)

_TABELAS_EXTRAS_GARANTIDAS = False


async def _garantir_tabelas_jornada_extras(db: AsyncSession) -> None:
    """Garante de forma idempotente a existência das tabelas auxiliares da Jornada no SQLite sem alterar main.py."""
    global _TABELAS_EXTRAS_GARANTIDAS
    if _TABELAS_EXTRAS_GARANTIDAS:
        return
    ddl_stmts = [
        """
        CREATE TABLE IF NOT EXISTS navegacao_observacoes (
            id VARCHAR PRIMARY KEY,
            pac_codigo INTEGER NOT NULL,
            prontuario VARCHAR NOT NULL,
            tabela_origem VARCHAR NOT NULL,
            numero_consulta_ref INTEGER,
            data_consulta_ref VARCHAR,
            texto TEXT NOT NULL,
            status VARCHAR NOT NULL DEFAULT 'VIGENTE',
            usuario_criacao VARCHAR,
            perfil_criacao VARCHAR,
            data_criacao VARCHAR NOT NULL,
            data_encerramento VARCHAR,
            usuario_encerramento VARCHAR,
            motivo_encerramento VARCHAR
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_nav_obs_pac ON navegacao_observacoes (pac_codigo)",
        "CREATE INDEX IF NOT EXISTS ix_nav_obs_status ON navegacao_observacoes (status)",
        """
        CREATE TABLE IF NOT EXISTS navegacao_estado_paciente (
            pac_codigo INTEGER PRIMARY KEY,
            prontuario VARCHAR NOT NULL,
            tabela_atual VARCHAR NOT NULL,
            numero_consulta INTEGER,
            data_consulta VARCHAR,
            grade_sigla VARCHAR,
            status_consulta VARCHAR,
            atualizado_em VARCHAR NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_nav_est_tab ON navegacao_estado_paciente (tabela_atual)",
        """
        CREATE TABLE IF NOT EXISTS navegacao_transicoes_aghu (
            id VARCHAR PRIMARY KEY,
            pac_codigo INTEGER NOT NULL,
            prontuario VARCHAR NOT NULL,
            tabela_origem VARCHAR,
            tabela_destino VARCHAR NOT NULL,
            numero_consulta INTEGER,
            data_consulta VARCHAR,
            grade_sigla VARCHAR,
            grade_nome VARCHAR,
            status_consulta VARCHAR,
            data_deteccao VARCHAR NOT NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_nav_tr_pac ON navegacao_transicoes_aghu (pac_codigo)",
    ]
    for stmt in ddl_stmts:
        await db.execute(text(stmt))
    await db.commit()
    _TABELAS_EXTRAS_GARANTIDAS = True

# Cache em memória para os painéis da navegação (TTL de 60 segundos)
_NAVEGACAO_PAINEIS_CACHE: Dict[int, Dict[str, Any]] = {}
_NAVEGACAO_CACHE_TS: Dict[int, float] = {}
_NAVEGACAO_CACHE_TTL: float = 60.0


def invalidate_navegacao_cache() -> None:
    _NAVEGACAO_PAINEIS_CACHE.clear()
    _NAVEGACAO_CACHE_TS.clear()


DEFAULT_NAVEGACAO_CONFIG: Dict[str, Any] = {
    "janela_meses": 12,
    "grades_epo": [
        {"sigla": "EPO", "nome": "ENFERMAGEM - PRÉ OPERATÓRIO", "ativo": True},
        {"sigla": "EPG", "nome": "ENFERMAGEM PRE-OPERATORIO GINECOLOGIA", "ativo": True},
        {"sigla": "POO", "nome": "ENFERMAGEM PRE-OPERATORIO OTORRINO", "ativo": True},
        {"sigla": "OEP", "nome": "ENFERMAGEM PRE-OPERATORIO PLASTICA", "ativo": True},
        {"sigla": "POT", "nome": "TELEENFERMAGEM PRE-OPERATORIO", "ativo": True},
        {"sigla": "POF", "nome": "ENFERMAGEM PRE-OPERATORIO OFTALMOLOGIA", "ativo": True},
    ],
    "grades_preop": [
        {"sigla": "RIS", "nome": "CARDIO - RISCO CIRURGICO", "ativo": True},
        {"sigla": "PPC", "nome": "PNEUMOLOGIA - PARECER", "ativo": True},
        {"sigla": "RCI", "nome": "CARDIO - RISCO CIRURGICO INFANTIL", "ativo": True},
        {"sigla": "OHR", "nome": "OCI AVALIACAO DE RISCO CIRURGICO", "ativo": True},
        {"sigla": "PPO", "nome": "PNEUMOPEDIATRIA - PRE-OPERATORIO", "ativo": True},
    ],
    "grades_apa": [
        {"sigla": "ANE", "nome": "ANESTESIOLOGIA", "ativo": True},
        {"sigla": "TAN", "nome": "ANESTESIOLOGIA - TELEMEDICINA", "ativo": True},
    ],
    "grupos_exames": [
        {
            "id": "LAB",
            "nome": "Laboratório",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "H", "descricao": "HEMOGRAMA COMPLETO"},
                {"sigla": "G", "descricao": "GLICOSE"},
                {"sigla": "URE", "descricao": "UREIA"},
                {"sigla": "CRE", "descricao": "CREATININA"},
                {"sigla": "TP", "descricao": "TEMPO DE PROTROMBINA"},
                {"sigla": "TTPA", "descricao": "TEMPO DE TROMBOPLASTINA PARCIAL ATIVADA"},
                {"sigla": "COAG", "descricao": "COAGULOGRAMA"},
                {"sigla": "NA", "descricao": "SODIO"},
                {"sigla": "K", "descricao": "POTASSIO"},
                {"sigla": "EAS", "descricao": "SUMARIO DE URINA"},
            ],
        },
        {
            "id": "RAIO_X",
            "nome": "Raio X",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "RXPAP", "descricao": "RX TÓRAX (PA+PERFIL)"},
                {"sigla": "RXCVB", "descricao": "RX CORAÇÃO E VASOS DA BASE - TÓRAX"},
                {"sigla": "RXTX1", "descricao": "TÓRAX ( AP ) LEITO"},
                {"sigla": "RXTX4", "descricao": "TÓRAX (PA+P+OBL)"},
                {"sigla": "RXTX5", "descricao": "TÓRAX ESQUERDO (PA+LAT+OBL)"},
                {"sigla": "RXTX7", "descricao": "TÓRAX (PA-+NSP+EXP+P)"},
                {"sigla": "RXTX9", "descricao": "RX TÓRAX (PARA CONTROLE DE CATÉTER RADIOPACO)"},
                {"sigla": "DL", "descricao": "DIÁLISE LAUDO RX TÓRAX PA + PERFIL"},
            ],
        },
        {
            "id": "ESPIROMETRIA",
            "nome": "Espirometria",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "ESP", "descricao": "ESPIROMETRIA SEM PROVA FARMACODINÂMICA"},
                {"sigla": "ESPB", "descricao": "ESPIROMETRIA COM PROVA FARMACODINÂMICA"},
                {"sigla": "ESPP", "descricao": "ESPIROMETRIA PEDIÁTRICA"},
            ],
        },
        {
            "id": "ECOCARDIOGRAMA",
            "nome": "Ecocardiograma Transtorácico",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "ETT", "descricao": "ECOCARDIOGRAMA TRANSTORÁCICO"},
                {"sigla": "ECO", "descricao": "ECOCARDIOGRAMA"},
                {"sigla": "ECOPE", "descricao": "ECOCARDIOGRAMA PEDIATRICO"},
                {"sigla": "ECOBO", "descricao": "ECOCARDIOGRAMA COM MACROBOLHAS"},
                {"sigla": "ETE", "descricao": "ECOCARDIOGRAMA TRANSESOFÁGICO"},
            ],
        },
        {
            "id": "CINTILOGRAFIA",
            "nome": "Cintilografia Miocárdica",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "CMDIP", "descricao": "CINTILOGRAFIA DO MIOCARDIO COM DIPIRIDAMOL"},
                {"sigla": "CMREP", "descricao": "CINTILOGRAFIA DO MIOCARDIO EM REPOUSO"},
                {"sigla": "CMTLR", "descricao": "CINTILOGRAFIA DO MIOCÁRDIO COM TÁLIO EM REPOUSO"},
                {"sigla": "CMPIR", "descricao": "CINTILOGRAFIA MIOCARCARDICA COM PIROFOSFATO"},
            ],
        },
        {
            "id": "RESSONANCIA",
            "nome": "Ressonância Magnética (Todas)",
            "ativo": True,
            "incluir_padrao_texto": "RESSON",
            "exames": [],
        },
        {
            "id": "HOLTER",
            "nome": "Holter 24h",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "HOLT", "descricao": "HOLTER 24 HORAS"},
            ],
        },
        {
            "id": "TESTE_ESTEIRA",
            "nome": "Teste de Esteira",
            "ativo": True,
            "incluir_padrao_texto": "",
            "exames": [
                {"sigla": "ERGO", "descricao": "ERGOMETRIA (TESTE ERGOMETRICO)"},
                {"sigla": "ERGOE", "descricao": "ERGOESPIROMETRIA"},
            ],
        },
    ],
}


async def _obter_ou_criar_config(db: AsyncSession) -> Dict[str, Any]:
    stmt = select(NavegacaoConfig).where(NavegacaoConfig.id == "default")
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()
    if obj and obj.config_json:
        try:
            cfg = json.loads(obj.config_json)
            cfg.pop("grades_pos_apa", None)
            cfg["data_atualizacao"] = obj.data_atualizacao
            cfg["usuario_atualizacao"] = obj.usuario_atualizacao
            return cfg
        except Exception:
            pass

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    novo = NavegacaoConfig(
        id="default",
        config_json=json.dumps(DEFAULT_NAVEGACAO_CONFIG, ensure_ascii=False),
        data_atualizacao=now_str,
        usuario_atualizacao="Sistema",
    )
    db.add(novo)
    await db.commit()
    out = dict(DEFAULT_NAVEGACAO_CONFIG)
    out["data_atualizacao"] = now_str
    out["usuario_atualizacao"] = "Sistema"
    return out


class NavegacaoConfigUpdate(BaseModel):
    janela_meses: int = 12
    grades_epo: List[Dict[str, Any]]
    grades_preop: List[Dict[str, Any]]
    grades_apa: List[Dict[str, Any]]
    grupos_exames: List[Dict[str, Any]]


@router.get("/config", response_model=dict)
async def get_navegacao_config(
    db: AsyncSession = Depends(get_app_db_session),
):
    return await _obter_ou_criar_config(db)


@router.put("/config", response_model=dict)
async def update_navegacao_config(
    payload: NavegacaoConfigUpdate,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    from .perfil import get_current_user_role
    role = get_current_user_role(user_info)
    groups = user_info.get("groups") or []
    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    if role not in ("ADMIN", "GESTAO_LEC") and "GLO-SEC-HCPE-SETISD" not in groups and username.lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas usuários ADMIN ou GESTÃO LEC podem editar a configuração de grades e exames da Jornada Pré-operatória.",
        )

    cfg_dict = payload.model_dump()
    cfg_dict["janela_meses"] = max(1, min(60, int(cfg_dict.get("janela_meses") or 12)))
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    stmt = select(NavegacaoConfig).where(NavegacaoConfig.id == "default")
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()
    if obj:
        obj.config_json = json.dumps(cfg_dict, ensure_ascii=False)
        obj.data_atualizacao = now_str
        obj.usuario_atualizacao = username
    else:
        obj = NavegacaoConfig(
            id="default",
            config_json=json.dumps(cfg_dict, ensure_ascii=False),
            data_atualizacao=now_str,
            usuario_atualizacao=username,
        )
        db.add(obj)
    await db.commit()
    invalidate_navegacao_cache()

    out = dict(cfg_dict)
    out["data_atualizacao"] = now_str
    out["usuario_atualizacao"] = username
    return out


@router.get("/aghu/grades", response_model=List[dict])
async def buscar_grades_aghu(
    q: str = Query("", description="Termo de busca por sigla ou nome da especialidade/grade no AGHU"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
):
    """Pesquisa siglas/grades de consulta cadastradas no AGHU para configuração pela Gestão LEC."""
    if not aghu_db:
        return []
    termo = f"%{q.strip().upper()}%" if q and q.strip() else "%"
    sql = text("""
        SELECT
            e.seq AS esp_seq,
            e.sigla AS sigla,
            e.nome_especialidade AS nome,
            e.ind_situacao AS situacao,
            COUNT(g.seq) AS total_grades,
            COUNT(CASE WHEN g.ind_situacao = 'A' THEN 1 END) AS grades_ativas
        FROM agh.agh_especialidades e
        LEFT JOIN agh.aac_grade_agendamen_consultas g ON g.esp_seq = e.seq
        WHERE e.ind_situacao = 'A'
          AND (
            UPPER(e.sigla) LIKE :termo
            OR UPPER(e.nome_especialidade) LIKE :termo
            OR CAST(g.seq AS TEXT) LIKE :termo
          )
        GROUP BY e.seq, e.sigla, e.nome_especialidade, e.ind_situacao
        HAVING COUNT(g.seq) > 0
        ORDER BY e.sigla ASC
        LIMIT 80
    """)
    res = await aghu_db.execute(sql, {"termo": termo})
    return [dict(r) for r in res.mappings().all()]


@router.get("/aghu/exames", response_model=List[dict])
async def buscar_exames_aghu(
    q: str = Query("", description="Termo de busca por sigla ou descrição do exame no AGHU"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
):
    """Pesquisa exames ativos no catálogo agh.ael_exames do AGHU para configuração pela Gestão LEC."""
    if not aghu_db:
        return []
    termo = f"%{q.strip().upper()}%" if q and q.strip() else "%"
    sql = text("""
        SELECT
            sigla,
            descricao,
            COALESCE(NULLIF(TRIM(descricao_usual), ''), descricao) AS descricao_usual,
            ind_situacao AS situacao
        FROM agh.ael_exames
        WHERE ind_situacao = 'A'
          AND (
            UPPER(sigla) LIKE :termo
            OR UPPER(descricao) LIKE :termo
            OR UPPER(COALESCE(descricao_usual, '')) LIKE :termo
          )
        ORDER BY descricao ASC
        LIMIT 100
    """)
    res = await aghu_db.execute(sql, {"termo": termo})
    return [dict(r) for r in res.mappings().all()]


def _mapear_status_consulta(
    ret_seq: Optional[int],
    retorno_desc: str,
    dt_consulta: Optional[datetime] = None,
    hoje_date: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Mapeia o ret_seq do AGHU (agh.aac_retornos) e a data da consulta para os status das tabelas da Navegação:
    - Agendado (ret_seq 9 ou 20 com data >= hoje)
    - Agendado (data passada) (ret_seq 9 ou 20 com data < hoje)
    - Realizado (ret_seq 10 = PACIENTE ATENDIDO, 60 = EM ATENDIMENTO)
    - Falta do paciente (ret_seq 40 = PACIENTE FALTOU, 50 = PACIENTE DESISTIU CONS)
    - Falta do profissional (ret_seq 30 = PROFISSIONAL FALTOU)
    """
    if hoje_date is None:
        hoje_date = datetime.now().date()
    is_passada = bool(dt_consulta and dt_consulta.date() < hoje_date)

    if ret_seq == 10:
        return {"status": "Realizado", "status_detalhe": "Realizado", "ret_seq": 10, "is_passada": is_passada}
    if ret_seq == 60:
        return {"status": "Realizado", "status_detalhe": "Realizado (Em Atendimento)", "ret_seq": 60, "is_passada": is_passada}
    if ret_seq == 40:
        return {"status": "Falta do paciente", "status_detalhe": "Falta do paciente", "ret_seq": 40, "is_passada": is_passada}
    if ret_seq == 50:
        return {"status": "Falta do paciente", "status_detalhe": "Falta do paciente (Desistiu)", "ret_seq": 50, "is_passada": is_passada}
    if ret_seq == 30:
        return {"status": "Falta do profissional", "status_detalhe": "Falta do profissional", "ret_seq": 30, "is_passada": is_passada}
    if ret_seq in (9, 20) or ret_seq is None:
        if is_passada:
            return {
                "status": "Agendado (data passada)",
                "status_detalhe": "Agendado (data passada)",
                "ret_seq": ret_seq or 9,
                "is_passada": True,
            }
        det = "Agendado (Aguardando Atendimento)" if ret_seq == 20 else "Agendado"
        return {"status": "Agendado", "status_detalhe": det, "ret_seq": ret_seq or 9, "is_passada": False}

    desc_up = (retorno_desc or "").upper()
    if "ATENDID" in desc_up:
        return {"status": "Realizado", "status_detalhe": retorno_desc or "Realizado", "ret_seq": ret_seq, "is_passada": is_passada}
    if "PROFISSIONAL" in desc_up and "FALT" in desc_up:
        return {"status": "Falta do profissional", "status_detalhe": retorno_desc or "Falta do profissional", "ret_seq": ret_seq, "is_passada": is_passada}
    if "FALT" in desc_up or "DESIST" in desc_up:
        return {"status": "Falta do paciente", "status_detalhe": retorno_desc or "Falta do paciente", "ret_seq": ret_seq, "is_passada": is_passada}
    if is_passada:
        return {
            "status": "Agendado (data passada)",
            "status_detalhe": "Agendado (data passada)",
            "ret_seq": ret_seq,
            "is_passada": True,
        }
    return {"status": "Agendado", "status_detalhe": retorno_desc or "Agendado", "ret_seq": ret_seq, "is_passada": False}


def _mapear_status_exame(sit_codigo: str, sit_desc: str) -> Dict[str, str]:
    cod = (sit_codigo or "").strip().upper()
    if cod == "LI":
        return {"categoria": "LIBERADO", "label": "Liberado", "cor": "verde"}
    if cod in ("EO", "EX", "AE", "RE", "CO", "CS", "EC"):
        return {"categoria": "EM_ANDAMENTO", "label": sit_desc.title() if sit_desc else "Em Execução", "cor": "azul"}
    if cod in ("AG", "AC", "AX", "PE"):
        return {"categoria": "SOLICITADO", "label": sit_desc.title() if sit_desc else "Solicitado/Agendado", "cor": "amarelo"}
    return {"categoria": "OUTRO", "label": sit_desc.title() if sit_desc else cod, "cor": "cinza"}


def _mapear_status_cirurgia(
    situacao: Optional[str],
    data_cirurgia: Optional[Any] = None,
    hoje_date: Optional[Any] = None,
) -> Dict[str, str]:
    cod = (situacao or "").strip().upper()
    if hoje_date is None:
        hoje_date = datetime.now().date()
    dt_date = data_cirurgia.date() if isinstance(data_cirurgia, datetime) else data_cirurgia
    if cod == "AGND" and dt_date is not None and dt_date < hoje_date:
        return {"codigo": "AGND_PASSADA", "label": "Agendada (data passada)", "cor": "roxo"}
    mapa = {
        "RZDA": {"codigo": "RZDA", "label": "Realizada", "cor": "verde"},
        "AGND": {"codigo": "AGND", "label": "Agendada", "cor": "azul"},
        "PREP": {"codigo": "PREP", "label": "Em Preparo", "cor": "amarelo"},
        "CHAM": {"codigo": "CHAM", "label": "Chamada", "cor": "roxo"},
        "TRAN": {"codigo": "TRAN", "label": "Em Transoperatório", "cor": "teal"},
        "CANC": {"codigo": "CANC", "label": "Cancelada", "cor": "vermelho"},
    }
    return mapa.get(cod, {"codigo": cod or "OUTRO", "label": cod or "Não informado", "cor": "cinza"})


def _agrupar_consultas_preop(
    rows: List[Dict[str, Any]],
    hoje_date: Optional[Any] = None,
) -> Dict[int, List[Dict[str, Any]]]:
    """
    Agrupa todas as consultas pré-operatórias dentro da janela temporal por (pac_codigo, grade_sigla),
    ordenando `ocorrencias` da mais antiga para a mais recente (ASC) e preservando a ocorrência mais
    recente nos campos de topo para compatibilidade com filtros.
    """
    if hoje_date is None:
        hoje_date = datetime.now().date()
    grupos: Dict[tuple, List[tuple]] = {}
    for idx, r in enumerate(rows):
        pcod = int(r["pac_codigo"])
        sigla_raw = str(r.get("grade_sigla") or "").strip()
        sigla_key = sigla_raw.upper()
        st_p = _mapear_status_consulta(
            r.get("ret_seq"),
            r.get("retorno_descricao") or "",
            r.get("dt_consulta"),
            hoje_date,
        )
        dt_val = r.get("dt_consulta")
        if isinstance(dt_val, datetime):
            dt_p = dt_val.strftime("%Y-%m-%d %H:%M")
        else:
            dt_p = str(dt_val or "").strip()
        num_cons = int(r["numero_consulta"]) if r.get("numero_consulta") is not None else idx
        grupos.setdefault((pcod, sigla_key), []).append((
            (dt_p or "", num_cons, idx),
            sigla_raw,
            r.get("grade_nome") or "",
            {
                "grd_seq": r.get("grd_seq"),
                "data": dt_p,
                "status": st_p["status"],
                "status_detalhe": st_p["status_detalhe"],
            },
        ))

    preop_por_pac: Dict[int, List[Dict[str, Any]]] = {}
    for (pcod, _sigla_key), itens in grupos.items():
        itens.sort(key=lambda x: x[0])
        ocorrencias = [it[3] for it in itens]
        _k, latest_sigla, latest_nome, latest = itens[-1]
        preop_por_pac.setdefault(pcod, []).append({
            "sigla": latest_sigla,
            "nome": latest_nome,
            "grd_seq": latest["grd_seq"],
            "data": latest["data"],
            "status": latest["status"],
            "status_detalhe": latest["status_detalhe"],
            "ocorrencias": ocorrencias,
        })
    return preop_por_pac


def _agrupar_exames_preop(
    rows: List[Dict[str, Any]],
    sigla_para_grupo: Dict[str, Dict[str, str]],
) -> Dict[int, List[Dict[str, Any]]]:
    """
    Agrupa todas as solicitações não canceladas de exames pré-operatórios dentro da janela temporal
    por (pac_codigo, exame_sigla), ordenando `ocorrencias` da mais antiga para a mais recente (ASC)
    e preservando a ocorrência mais recente nos campos de topo.
    """
    grupos: Dict[tuple, List[tuple]] = {}
    for idx, rx in enumerate(rows):
        pcod = int(rx["pac_codigo"])
        s_ex = str(rx.get("exame_sigla") or "").strip().upper()
        st_ex = _mapear_status_exame(rx.get("sit_codigo") or "", rx.get("sit_descricao") or "")
        dt_val = rx.get("data_exame")
        if isinstance(dt_val, datetime):
            dt_ex = dt_val.strftime("%Y-%m-%d %H:%M")
        else:
            dt_ex = str(dt_val or "").strip()
        soe_seq = int(rx["soe_seq"]) if rx.get("soe_seq") is not None else idx
        seqp = int(rx["seqp"]) if rx.get("seqp") is not None else 0
        grupos.setdefault((pcod, s_ex), []).append((
            (dt_ex or "", soe_seq, seqp, idx),
            rx.get("exame_nome") or s_ex,
            {
                "data": dt_ex,
                "sit_codigo": rx.get("sit_codigo"),
                "status": st_ex["label"],
                "status_categoria": st_ex["categoria"],
                "cor": st_ex["cor"],
            },
        ))

    exames_por_pac: Dict[int, List[Dict[str, Any]]] = {}
    for (pcod, s_ex), itens in grupos.items():
        itens.sort(key=lambda x: x[0])
        ocorrencias = [it[2] for it in itens]
        _k, latest_nome, latest = itens[-1]
        grp_info = sigla_para_grupo.get(s_ex, {"grupo_id": "OUTRO", "grupo_nome": "Outros"})
        exames_por_pac.setdefault(pcod, []).append({
            "sigla": s_ex,
            "nome": latest_nome,
            "grupo_id": grp_info["grupo_id"],
            "grupo_nome": grp_info["grupo_nome"],
            "sit_codigo": latest["sit_codigo"],
            "status": latest["status"],
            "status_categoria": latest["status_categoria"],
            "cor": latest["cor"],
            "data": latest["data"],
            "ocorrencias": ocorrencias,
        })
    return exames_por_pac


def _agrupar_cirurgias_pos_apa(crg_raw: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Unifica registros de cirurgias pós-APA do mesmo procedimento (`procedimento_id` ou nome normalizado),
    com `ocorrencias` ordenadas da mais antiga para a mais recente (ASC) e campos de topo preenchidos
    pela ocorrência mais recente. Os cards resultantes ficam ordenados pela data mais recente (DESC).
    """
    grupos: Dict[tuple, List[Dict[str, Any]]] = {}
    for c in crg_raw:
        pid = c.get("procedimento_id")
        if pid is not None:
            chave = ("ID", int(pid))
        else:
            chave = ("NOME", str(c.get("procedimento_nome") or "").strip().upper())
        grupos.setdefault(chave, []).append(c)

    unificados: List[Dict[str, Any]] = []
    for itens in grupos.values():
        itens.sort(key=lambda x: (x.get("data") or "", int(x.get("crg_seq") or 0)))
        ocorrencias = [
            {
                "crg_seq": it["crg_seq"],
                "data": it["data"],
                "data_iso": it["data_iso"],
                "situacao_codigo": it["situacao_codigo"],
                "status": it["status"],
                "cor": it["cor"],
            }
            for it in itens
        ]
        latest = itens[-1]
        unificados.append({
            "crg_seq": latest["crg_seq"],
            "data": latest["data"],
            "data_iso": latest["data_iso"],
            "procedimento_id": latest.get("procedimento_id"),
            "procedimento_nome": latest.get("procedimento_nome") or "Procedimento não informado",
            "especialidade_sigla": latest.get("especialidade_sigla") or "",
            "especialidade_nome": latest.get("especialidade_nome") or "",
            "situacao_codigo": latest["situacao_codigo"],
            "status": latest["status"],
            "cor": latest["cor"],
            "ocorrencias": ocorrencias,
        })

    unificados.sort(key=lambda x: (x.get("data") or "", int(x.get("crg_seq") or 0)), reverse=True)
    return unificados


CLASSIFICACOES_POR_TABELA: Dict[str, Dict[str, Dict[str, Any]]] = {
    "T1_2": {
        "REAGENDAR_EPO": {
            "label": "Reagendar consulta EPO",
            "requer_acao": True,
            "tipo": "SUBTABELA",
        },
        "SEM_SEGUIMENTO": {
            "label": "Sem seguimento cirúrgico",
            "requer_acao": False,
            "tipo": "SUBTABELA",
        },
        "REALIZADA_SEM_REGISTRO_AGHU": {
            "label": "Realizada (sem registro no AGHU)",
            "requer_acao": False,
            "tipo": "PROMOCAO",
        },
    },
    "T2": {
        "REAGENDAR_EPO": {
            "label": "Reagendar consulta EPO",
            "requer_acao": True,
            "tipo": "SUBTABELA",
        },
        "AGENDAR_APA": {
            "label": "Agendar consulta APA",
            "requer_acao": True,
            "tipo": "SUBTABELA",
        },
        "SEM_SEGUIMENTO": {
            "label": "Sem seguimento cirúrgico",
            "requer_acao": False,
            "tipo": "SUBTABELA",
        },
    },
    "T3_2": {
        "REAGENDAR_APA": {
            "label": "Reagendar consulta APA",
            "requer_acao": True,
            "tipo": "SUBTABELA",
        },
        "SEM_SEGUIMENTO": {
            "label": "Sem seguimento cirúrgico",
            "requer_acao": False,
            "tipo": "SUBTABELA",
        },
        "REALIZADA_SEM_REGISTRO_AGHU": {
            "label": "Realizada (sem registro no AGHU)",
            "requer_acao": False,
            "tipo": "PROMOCAO",
        },
    },
    "T4": {
        "REAGENDAR_APA": {
            "label": "Reagendar consulta APA",
            "requer_acao": True,
            "tipo": "SUBTABELA",
        },
        "PACIENTE_PRONTO_LEC": {
            "label": 'Paciente "liberado para cirurgia" no Sistema LEC',
            "requer_acao": False,
            "tipo": "SUBTABELA",
        },
        "PROCEDIMENTO_JA_REALIZADO": {
            "label": "Procedimento já realizado",
            "requer_acao": False,
            "tipo": "SUBTABELA",
        },
        "SEM_SEGUIMENTO": {
            "label": "Sem seguimento cirúrgico",
            "requer_acao": False,
            "tipo": "SUBTABELA",
        },
    },
}


CLASSIFICACOES_REAGENDAMENTO_TRIPLO = {"REAGENDAR_EPO"}


def _normalizar_substatus_reagendamento(valor: Optional[str]) -> Optional[str]:
    txt = str(valor or "").strip().upper()
    if not txt:
        return None
    if txt in ("PENDENTE", "IMEDIATO", "ATUAL", "MOMENTO_ATUAL"):
        return "IMEDIATO"
    if txt in ("FUTURO", "SOLICITADO"):
        return txt
    return txt


def _resolver_substatus_reagendamento(cls_obj: NavegacaoClassificacao) -> Optional[str]:
    """
    Resolve o substatus de reagendamento (FUTURO | IMEDIATO | SOLICITADO) para
    REAGENDAR_EPO e REAGENDAR_APA, mantendo retrocompatibilidade com registros antigos.
    """
    if cls_obj.classificacao not in CLASSIFICACOES_REAGENDAMENTO_TRIPLO:
        return None
    sub = _normalizar_substatus_reagendamento(getattr(cls_obj, "substatus_reagendamento", None))
    if sub in ("FUTURO", "IMEDIATO", "SOLICITADO"):
        return sub
    return "SOLICITADO" if bool(cls_obj.acao_realizada) else "IMEDIATO"


def _classificacao_isenta_janela(cls_obj: Optional[NavegacaoClassificacao]) -> bool:
    """
    Retorna True quando a classificação representa uma ação pendente (vermelho) ou
    um reagendamento futuro (amarelo), devendo permanecer visível nos painéis da
    Jornada Pré-operatória mesmo quando a consulta EPO/APA de referência for
    anterior à janela_meses selecionada.

    Listas Principais, promoções isoladas para Lista Principal e classificações em verde
    (Sem seguimento cirúrgico, Procedimento já realizado, Paciente "liberado para cirurgia"
    no Sistema LEC, Reagendamento solicitado e Agendamento solicitado) continuam
    obedecendo estritamente à Janela AGHU.
    """
    if not cls_obj:
        return False
    if cls_obj.classificacao == "PACIENTE_PRONTO_LEC":
        return False
    # Ações pendentes (vermelho): check ainda não dado
    if bool(cls_obj.requer_acao) and not bool(cls_obj.acao_realizada):
        return True
    # Ações futuras (amarelo): 1. Reagendamento futuro em REAGENDAR_EPO / REAGENDAR_APA
    if cls_obj.classificacao in CLASSIFICACOES_REAGENDAMENTO_TRIPLO:
        if _resolver_substatus_reagendamento(cls_obj) == "FUTURO":
            return True
    return False


def _montar_listas_paineis_com_resgate(
    rows_janela: List[Dict[str, Any]],
    rows_resgate: List[Dict[str, Any]],
    classif_por_pac_tab: Dict[Any, NavegacaoClassificacao],
    set_epo: set,
    set_apa: set,
    hoje_date: date,
    obs_vigente_tabs_por_pac: Optional[Dict[int, set]] = None,
) -> Dict[str, Any]:
    """
    Agrupa consultas EPO/APA por paciente, aplica progressão de estágio (EPO -> APA),
    cruza com classificações persistidas e aplica a regra de visibilidade temporal:
    - Pacientes dentro da janela (rows_janela): todos exibidos normalmente (`fora_janela_aghu=False`).
    - Pacientes resgatados fora da janela (rows_resgate): exibidos (`fora_janela_aghu=True`) quando:
      (a) a classificação efetiva compatível satisfizer `_classificacao_isenta_janela` (pendentes vermelhas / reagendamento futuro amarelo); OU
      (b) caírem na Lista Principal de uma tabela onde possuem observação `VIGENTE`.
      Caso um evento mais recente no AGHU tenha superado a classificação antiga ou realocado o paciente
      para outra tabela, as classificações entram em `classificacoes_superadas` e os realocados entram em
      `realocados_fora_janela` para encerramento automático da observação vigente da tabela anterior.
    """
    tabela_1_1: List[Dict[str, Any]] = []
    tabela_1_2: List[Dict[str, Any]] = []
    tabela_2: List[Dict[str, Any]] = []
    tabela_3_1: List[Dict[str, Any]] = []
    tabela_3_2: List[Dict[str, Any]] = []
    tabela_4: List[Dict[str, Any]] = []
    realocados_fora_janela: List[Tuple[int, str, Dict[str, Any]]] = []

    obs_map = obs_vigente_tabs_por_pac or {}

    def _tem_obs_vigente_tab(pcod_check: int, tab_check: str) -> bool:
        return tab_check in obs_map.get(pcod_check, set())

    def _registrar_se_realocado(pcod_check: int, tab_final: str, item_final: Dict[str, Any], is_fora: bool) -> None:
        if not is_fora:
            return
        obs_tabs = obs_map.get(pcod_check)
        if obs_tabs and any(t_old != tab_final for t_old in obs_tabs):
            realocados_fora_janela.append((pcod_check, tab_final, item_final))

    pacs_na_janela = {int(r["pac_codigo"]) for r in rows_janela}
    epo_por_pac: Dict[int, List[Dict[str, Any]]] = {}
    apa_por_pac: Dict[int, List[Dict[str, Any]]] = {}

    def _indexar_row(row: Dict[str, Any]) -> None:
        pac_info = aplicar_nome_social_dict({
            "nome": row["nome"],
            "nome_social": row["nome_social"],
        })
        st = _mapear_status_consulta(row["ret_seq"], row["retorno_descricao"], row["dt_consulta"], hoje_date)
        dt_iso = row["dt_consulta"].strftime("%Y-%m-%d %H:%M") if row["dt_consulta"] else ""
        dt_nasc_iso = row["dt_nascimento"].strftime("%Y-%m-%d") if row["dt_nascimento"] else ""
        pcod_row = int(row["pac_codigo"])

        item_base = {
            "prontuario": str(row["prontuario"]),
            "pac_codigo": pcod_row,
            "nome_paciente": pac_info.get("nome") or row["nome"] or "",
            "possui_nome_social": bool(pac_info.get("possui_nome_social")),
            "dt_nascimento": dt_nasc_iso,
            "grade_sigla": row["grade_sigla"],
            "grade_nome": row["grade_nome"],
            "grd_seq": row["grd_seq"],
            "numero_consulta": int(row["numero_consulta"]) if row["numero_consulta"] is not None else None,
            "data_consulta": dt_iso,
            "dt_obj": row["dt_consulta"],
            "status": st["status"],
            "status_detalhe": st["status_detalhe"],
            "status_original_aghu": st["status"],
            "status_detalhe_original_aghu": st["status_detalhe"],
            "ret_seq": row["ret_seq"],
            "subtabela": "PRINCIPAL",
            "classificacao_info": None,
            "promovido_sem_registro": False,
            "promocao_info": None,
            "fora_janela_aghu": pcod_row not in pacs_na_janela,
        }

        sig = row["grade_sigla"]
        if sig in set_epo:
            epo_por_pac.setdefault(pcod_row, []).append(item_base)
        if sig in set_apa:
            apa_por_pac.setdefault(pcod_row, []).append(item_base)

    for r in rows_janela:
        _indexar_row(r)
    for r in rows_resgate:
        if int(r["pac_codigo"]) not in pacs_na_janela:
            _indexar_row(r)

    todos_pacs = set(epo_por_pac.keys()) | set(apa_por_pac.keys())
    classificacoes_ativas_ids: set = set()

    for pcod in todos_pacs:
        fora_janela = pcod not in pacs_na_janela
        epos = epo_por_pac.get(pcod, [])
        apas = apa_por_pac.get(pcod, [])

        # Ordena pela data mais recente dentro de cada grupo (EPO e APA)
        epos.sort(key=lambda x: x["data_consulta"] or "", reverse=True)
        apas.sort(key=lambda x: x["data_consulta"] or "", reverse=True)

        epo_atual = epos[0] if epos else None
        apa_atual = apas[0] if apas else None

        dt_epo = epo_atual["dt_obj"] if epo_atual else None
        dt_apa = apa_atual["dt_obj"] if apa_atual else None

        # Progressão de estágio (Opção A):
        # Se existe APA e (não existe EPO ou a APA é posterior/igual ao dia da EPO), o paciente está no estágio de APA (3.1, 3.2 ou 4).
        # Se existe EPO e (não existe APA ou a EPO é posterior ao dia da APA), o paciente está no estágio de EPO (1.1, 1.2 ou 2).
        em_estagio_apa = False
        if apa_atual and not epo_atual:
            em_estagio_apa = True
        elif apa_atual and epo_atual and dt_apa and dt_epo:
            if dt_apa.date() >= dt_epo.date():
                em_estagio_apa = True

        if em_estagio_apa and apa_atual:
            item_apa = {k: v for k, v in apa_atual.items() if k != "dt_obj"}
            if item_apa["status"] == "Agendado":
                _registrar_se_realocado(pcod, "T3_1", item_apa, fora_janela)
                if not fora_janela or _tem_obs_vigente_tab(pcod, "T3_1"):
                    tabela_3_1.append(item_apa)
            elif item_apa["status"] in ("Agendado (data passada)", "Agendado (Data Passada)", "Falta do paciente", "Falta do profissional"):
                cls_32 = classif_por_pac_tab.get((pcod, "T3_2"))
                if _classificacao_compativel_com_evento(cls_32, item_apa):
                    classificacoes_ativas_ids.add(cls_32.id)
                    if cls_32.classificacao == "REALIZADA_SEM_REGISTRO_AGHU":
                        item_apa["status"] = "Realizado"
                        item_apa["status_detalhe"] = "Realizado (sem registro no AGHU)"
                        item_apa["promovido_sem_registro"] = True
                        item_apa["promocao_info"] = _serializar_classificacao(cls_32)
                        item_apa["exames_solicitados"] = []
                        item_apa["consultas_preop"] = []
                        item_apa["cirurgias_pos_apa"] = []
                        cls_4 = classif_por_pac_tab.get((pcod, "T4"))
                        cls_4_ok = _classificacao_compativel_com_evento(cls_4, item_apa)
                        if cls_4_ok:
                            classificacoes_ativas_ids.add(cls_4.id)
                            item_apa["subtabela"] = cls_4.classificacao
                            item_apa["classificacao_info"] = _serializar_classificacao(cls_4)
                        _registrar_se_realocado(pcod, "T4", item_apa, fora_janela)
                        manter_principal_obs = (not cls_4_ok) and _tem_obs_vigente_tab(pcod, "T4")
                        if not fora_janela or (cls_4_ok and _classificacao_isenta_janela(cls_4)) or manter_principal_obs:
                            tabela_4.append(item_apa)
                    else:
                        item_apa["subtabela"] = cls_32.classificacao
                        item_apa["classificacao_info"] = _serializar_classificacao(cls_32)
                        _registrar_se_realocado(pcod, "T3_2", item_apa, fora_janela)
                        if not fora_janela or _classificacao_isenta_janela(cls_32):
                            tabela_3_2.append(item_apa)
                else:
                    _registrar_se_realocado(pcod, "T3_2", item_apa, fora_janela)
                    if not fora_janela or _tem_obs_vigente_tab(pcod, "T3_2"):
                        tabela_3_2.append(item_apa)
            elif item_apa["status"] == "Realizado":
                item_apa["exames_solicitados"] = []
                item_apa["consultas_preop"] = []
                item_apa["cirurgias_pos_apa"] = []
                cls_4 = classif_por_pac_tab.get((pcod, "T4"))
                cls_4_ok = _classificacao_compativel_com_evento(cls_4, item_apa)
                if cls_4_ok:
                    classificacoes_ativas_ids.add(cls_4.id)
                    item_apa["subtabela"] = cls_4.classificacao
                    item_apa["classificacao_info"] = _serializar_classificacao(cls_4)
                _registrar_se_realocado(pcod, "T4", item_apa, fora_janela)
                manter_principal_obs = (not cls_4_ok) and _tem_obs_vigente_tab(pcod, "T4")
                if not fora_janela or (cls_4_ok and _classificacao_isenta_janela(cls_4)) or manter_principal_obs:
                    tabela_4.append(item_apa)
        elif epo_atual:
            item_epo = {k: v for k, v in epo_atual.items() if k != "dt_obj"}
            if item_epo["status"] == "Agendado":
                _registrar_se_realocado(pcod, "T1_1", item_epo, fora_janela)
                if not fora_janela or _tem_obs_vigente_tab(pcod, "T1_1"):
                    tabela_1_1.append(item_epo)
            elif item_epo["status"] in ("Agendado (data passada)", "Agendado (Data Passada)", "Falta do paciente", "Falta do profissional"):
                cls_12 = classif_por_pac_tab.get((pcod, "T1_2"))
                if _classificacao_compativel_com_evento(cls_12, item_epo):
                    classificacoes_ativas_ids.add(cls_12.id)
                    if cls_12.classificacao == "REALIZADA_SEM_REGISTRO_AGHU":
                        item_epo["status"] = "Realizado"
                        item_epo["status_detalhe"] = "Realizado (sem registro no AGHU)"
                        item_epo["promovido_sem_registro"] = True
                        item_epo["promocao_info"] = _serializar_classificacao(cls_12)
                        item_epo["exames_solicitados"] = []
                        item_epo["consultas_preop"] = []
                        cls_2 = classif_por_pac_tab.get((pcod, "T2"))
                        cls_2_ok = _classificacao_compativel_com_evento(cls_2, item_epo)
                        if cls_2_ok:
                            classificacoes_ativas_ids.add(cls_2.id)
                            item_epo["subtabela"] = cls_2.classificacao
                            item_epo["classificacao_info"] = _serializar_classificacao(cls_2)
                        _registrar_se_realocado(pcod, "T2", item_epo, fora_janela)
                        manter_principal_obs = (not cls_2_ok) and _tem_obs_vigente_tab(pcod, "T2")
                        if not fora_janela or (cls_2_ok and _classificacao_isenta_janela(cls_2)) or manter_principal_obs:
                            tabela_2.append(item_epo)
                    else:
                        item_epo["subtabela"] = cls_12.classificacao
                        item_epo["classificacao_info"] = _serializar_classificacao(cls_12)
                        _registrar_se_realocado(pcod, "T1_2", item_epo, fora_janela)
                        if not fora_janela or _classificacao_isenta_janela(cls_12):
                            tabela_1_2.append(item_epo)
                else:
                    _registrar_se_realocado(pcod, "T1_2", item_epo, fora_janela)
                    if not fora_janela or _tem_obs_vigente_tab(pcod, "T1_2"):
                        tabela_1_2.append(item_epo)
            elif item_epo["status"] == "Realizado":
                item_epo["exames_solicitados"] = []
                item_epo["consultas_preop"] = []
                cls_2 = classif_por_pac_tab.get((pcod, "T2"))
                cls_2_ok = _classificacao_compativel_com_evento(cls_2, item_epo)
                if cls_2_ok:
                    classificacoes_ativas_ids.add(cls_2.id)
                    item_epo["subtabela"] = cls_2.classificacao
                    item_epo["classificacao_info"] = _serializar_classificacao(cls_2)
                _registrar_se_realocado(pcod, "T2", item_epo, fora_janela)
                manter_principal_obs = (not cls_2_ok) and _tem_obs_vigente_tab(pcod, "T2")
                if not fora_janela or (cls_2_ok and _classificacao_isenta_janela(cls_2)) or manter_principal_obs:
                    tabela_2.append(item_epo)

    classificacoes_superadas = [
        c_obj for (pc, _), c_obj in classif_por_pac_tab.items()
        if pc in todos_pacs and c_obj.id not in classificacoes_ativas_ids
    ]

    return {
        "tabela_1_1": tabela_1_1,
        "tabela_1_2": tabela_1_2,
        "tabela_2": tabela_2,
        "tabela_3_1": tabela_3_1,
        "tabela_3_2": tabela_3_2,
        "tabela_4": tabela_4,
        "classificacoes_superadas": classificacoes_superadas,
        "realocados_fora_janela": realocados_fora_janela,
    }


def _descrever_local_navegacao(
    tabela_origem: str,
    classificacao: Optional[str] = None,
    substatus_reagendamento: Optional[str] = None,
    requer_acao: bool = False,
    acao_realizada: bool = False,
) -> str:
    """
    Retorna a descrição padronizada do local (Painel › Classificação › Subclassificação) na Jornada Pré-operatória
    para exibição exata das transições no menu Histórico (Ver Detalhes).
    """
    tab = (tabela_origem or "").strip().upper()
    tab_nome = NOMES_TABELAS_NAVEGACAO.get(tab, tab)
    cls_cod = (classificacao or "").strip().upper()

    if not cls_cod or cls_cod == "PRINCIPAL":
        return f"{tab_nome} › Lista Principal"

    if cls_cod == "REALIZADA_SEM_REGISTRO_AGHU":
        if tab == "T1_2":
            return f"{NOMES_TABELAS_NAVEGACAO['T2']} › Lista Principal (Realizada sem registro no AGHU)"
        if tab == "T3_2":
            return f"{NOMES_TABELAS_NAVEGACAO['T4']} › Lista Principal (Realizada sem registro no AGHU)"

    meta = CLASSIFICACOES_POR_TABELA.get(tab, {}).get(cls_cod, {})
    label_sub = meta.get("label") or cls_cod

    if cls_cod in CLASSIFICACOES_REAGENDAMENTO_TRIPLO:
        sub = _normalizar_substatus_reagendamento(substatus_reagendamento)
        if not sub:
            sub = "SOLICITADO" if acao_realizada else ("IMEDIATO" if requer_acao else "FUTURO")
        mapa_sub = {
            "FUTURO": "1. Reagendamento futuro",
            "IMEDIATO": "2. Reagendamento imediato",
            "SOLICITADO": "3. Reagendamento solicitado",
        }
        return f"{tab_nome} › Classificação: {label_sub} › {mapa_sub.get(sub, sub)}"

    if cls_cod == "AGENDAR_APA":
        sub_lbl = "2. Agendamento solicitado" if acao_realizada else "1. Agendamento imediato"
        return f"{tab_nome} › Classificação: {label_sub} › {sub_lbl}"

    if cls_cod == "REAGENDAR_APA":
        sub_lbl = "2. Reagendamento solicitado" if acao_realizada else "1. Reagendamento imediato"
        return f"{tab_nome} › Classificação: {label_sub} › {sub_lbl}"

    if requer_acao or meta.get("requer_acao"):
        sub_lbl = "2. Ações Solicitadas" if acao_realizada else "1. Ações Pendentes"
        return f"{tab_nome} › Classificação: {label_sub} › {sub_lbl}"

    return f"{tab_nome} › Classificação: {label_sub}"


def _serializar_classificacao(cls_obj: NavegacaoClassificacao) -> Dict[str, Any]:
    meta = CLASSIFICACOES_POR_TABELA.get(cls_obj.tabela_origem, {}).get(cls_obj.classificacao, {})
    sub_reag = _resolver_substatus_reagendamento(cls_obj)
    dt_pendente = getattr(cls_obj, "data_reagendamento_pendente", None)
    if sub_reag in ("IMEDIATO", "SOLICITADO") and not dt_pendente:
        dt_pendente = cls_obj.data_classificacao
    return {
        "id": cls_obj.id,
        "pac_codigo": cls_obj.pac_codigo,
        "prontuario": cls_obj.prontuario,
        "tabela_origem": cls_obj.tabela_origem,
        "numero_consulta_ref": cls_obj.numero_consulta_ref,
        "data_consulta_ref": cls_obj.data_consulta_ref,
        "grade_sigla_ref": cls_obj.grade_sigla_ref,
        "status_consulta_ref": cls_obj.status_consulta_ref,
        "classificacao": cls_obj.classificacao,
        "label": meta.get("label") or cls_obj.classificacao,
        "requer_acao": False if cls_obj.classificacao == "PACIENTE_PRONTO_LEC" else bool(cls_obj.requer_acao),
        "acao_realizada": bool(cls_obj.acao_realizada),
        "substatus_reagendamento": sub_reag,
        "data_reagendamento_pendente": dt_pendente,
        "especialidade_indicada": getattr(cls_obj, "especialidade_indicada", None) or None,
        "usuario_classificacao": cls_obj.usuario_classificacao,
        "data_classificacao": cls_obj.data_classificacao,
        "usuario_acao": cls_obj.usuario_acao,
        "data_acao": cls_obj.data_acao,
    }


def _classificacao_compativel_com_evento(
    cls_obj: Optional[NavegacaoClassificacao],
    item_evento: Dict[str, Any],
) -> bool:
    """
    Valida o encadeamento temporal entre a classificação registrada e o evento mais recente do AGHU:
    - Se o paciente teve uma nova consulta no AGHU (novo numero_consulta ou nova data_consulta),
      a classificação anterior não se aplica ao novo evento, retornando o paciente para a Lista Principal.
    """
    if not cls_obj:
        return False
    num_ev = item_evento.get("numero_consulta")
    if cls_obj.numero_consulta_ref is not None and num_ev is not None:
        if int(cls_obj.numero_consulta_ref) != int(num_ev):
            return False
    dt_ev = str(item_evento.get("data_consulta") or "").strip()
    dt_ref = str(cls_obj.data_consulta_ref or "").strip()
    if dt_ref and dt_ev and dt_ref != dt_ev:
        return False
    return True


NOMES_TABELAS_NAVEGACAO: Dict[str, str] = {
    "T1_1": "Consulta EPO agendada",
    "T1_2": "Consulta EPO não realizada",
    "T2": "Consulta EPO realizada",
    "T3_1": "APA agendada",
    "T3_2": "APA não realizada",
    "T4": "APA realizada",
}


def _obter_perfil_ativo_usuario(user_info: dict) -> str:
    from .perfil import get_current_user_role
    return str(
        user_info.get("perfil_nome")
        or user_info.get("currentProfile")
        or user_info.get("perfil_id")
        or get_current_user_role(user_info)
        or "ADMIN"
    ).strip()


def _verificar_permissao_navegacao(user_info: dict) -> None:
    from .perfil import get_current_user_role
    role = get_current_user_role(user_info)
    groups = user_info.get("groups") or []
    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    if role not in ("ADMIN", "GESTAO_LEC") and "GLO-SEC-HCPE-SETISD" not in groups and username.lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas usuários com perfil ADMIN ou GESTÃO LEC possuem permissão para executar ações no menu Jornada Pré-operatória.",
        )


@router.get("/alertas/count", response_model=dict)
async def obter_contagem_alertas_navegacao(
    db: AsyncSession = Depends(get_app_db_session),
):
    """Retorna o total de alertas de ações pendentes (check ainda não dado) nas classificações do módulo Jornada Pré-operatória."""
    from sqlalchemy import func
    stmt = select(func.count(NavegacaoClassificacao.id)).where(
        NavegacaoClassificacao.requer_acao == 1,
        NavegacaoClassificacao.acao_realizada == 0,
        NavegacaoClassificacao.classificacao != "PACIENTE_PRONTO_LEC",
    )
    res = await db.execute(stmt)
    total = int(res.scalar() or 0)
    return {"count": total}


class ClassificarPacientePayload(BaseModel):
    pac_codigo: int
    prontuario: str
    nome_paciente: Optional[str] = "—"
    tabela_origem: str  # 'T1_2', 'T2', 'T3_2', 'T4'
    numero_consulta_ref: Optional[int] = None
    data_consulta_ref: str
    grade_sigla_ref: Optional[str] = None
    grade_nome_ref: Optional[str] = None
    status_consulta_ref: Optional[str] = None
    classificacao: str
    modo_reagendamento: Optional[str] = None  # 'FUTURO' | 'IMEDIATO' (apenas para REAGENDAR_EPO)
    especialidade_indicada: Optional[str] = None  # opcional ao enviar para agendamento/reagendamento
    perfil_executor: Optional[str] = None
    encerrar_observacao_vigente: bool = False


class TicarAcaoClassificacaoPayload(BaseModel):
    id: str
    acao_realizada: bool = True
    nome_paciente: Optional[str] = None
    perfil_executor: Optional[str] = None
    encerrar_observacao_vigente: bool = False


class TransicaoClassificacaoPayload(BaseModel):
    id: str
    destino: str  # 'PRINCIPAL' | 'FUTURO' | 'IMEDIATO' | 'SEM_SEGUIMENTO'
    especialidade_indicada: Optional[str] = None  # opcional ao promover FUTURO -> IMEDIATO
    nome_paciente: Optional[str] = None
    perfil_executor: Optional[str] = None
    encerrar_observacao_vigente: bool = False


@router.post("/classificar", response_model=dict)
async def classificar_paciente_navegacao(
    payload: ClassificarPacientePayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_navegacao(user_info)
    tab = (payload.tabela_origem or "").strip().upper()
    cod_cls = (payload.classificacao or "").strip().upper()
    if tab not in CLASSIFICACOES_POR_TABELA or cod_cls not in CLASSIFICACOES_POR_TABELA[tab]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Classificação '{cod_cls}' inválida para o painel '{tab}'.",
        )

    meta = CLASSIFICACOES_POR_TABELA[tab][cod_cls]
    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = (payload.perfil_executor or "").strip() or _obter_perfil_ativo_usuario(user_info)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cls_id = f"{int(payload.pac_codigo)}:{tab}"

    sub_reag: Optional[str] = None
    dt_pendente: Optional[str] = None
    esp_indicada: Optional[str] = None
    requer_acao_bool = bool(meta.get("requer_acao"))

    if cod_cls in CLASSIFICACOES_REAGENDAMENTO_TRIPLO:
        modo = _normalizar_substatus_reagendamento(payload.modo_reagendamento) or "IMEDIATO"
        if modo not in ("FUTURO", "IMEDIATO"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ao classificar da Lista Principal, escolha apenas '1. Reagendamento futuro' (FUTURO) ou '2. Reagendamento imediato' (IMEDIATO).",
            )
        sub_reag = modo
        esp_indicada = (payload.especialidade_indicada or "").strip() or None
        if modo == "FUTURO":
            requer_acao_bool = False
            dt_pendente = None
        else:
            requer_acao_bool = True
            dt_pendente = now_str
    elif cod_cls in ("AGENDAR_APA", "REAGENDAR_APA"):
        esp_indicada = (payload.especialidade_indicada or "").strip() or None

    stmt = select(NavegacaoClassificacao).where(NavegacaoClassificacao.id == cls_id)
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()

    local_origem = (
        _descrever_local_navegacao(
            obj.tabela_origem,
            obj.classificacao,
            _resolver_substatus_reagendamento(obj),
            bool(obj.requer_acao),
            bool(obj.acao_realizada),
        )
        if obj
        else _descrever_local_navegacao(tab, "PRINCIPAL")
    )

    if obj:
        obj.prontuario = str(payload.prontuario).strip()
        obj.numero_consulta_ref = payload.numero_consulta_ref
        obj.data_consulta_ref = payload.data_consulta_ref
        obj.grade_sigla_ref = payload.grade_sigla_ref
        obj.status_consulta_ref = payload.status_consulta_ref
        obj.classificacao = cod_cls
        obj.requer_acao = 1 if requer_acao_bool else 0
        obj.acao_realizada = 0
        obj.substatus_reagendamento = sub_reag
        obj.data_reagendamento_pendente = dt_pendente
        obj.especialidade_indicada = esp_indicada
        obj.usuario_classificacao = username
        obj.data_classificacao = now_str
        obj.usuario_acao = None
        obj.data_acao = None
    else:
        obj = NavegacaoClassificacao(
            id=cls_id,
            pac_codigo=int(payload.pac_codigo),
            prontuario=str(payload.prontuario).strip(),
            tabela_origem=tab,
            numero_consulta_ref=payload.numero_consulta_ref,
            data_consulta_ref=payload.data_consulta_ref,
            grade_sigla_ref=payload.grade_sigla_ref,
            status_consulta_ref=payload.status_consulta_ref,
            classificacao=cod_cls,
            requer_acao=1 if requer_acao_bool else 0,
            acao_realizada=0,
            substatus_reagendamento=sub_reag,
            data_reagendamento_pendente=dt_pendente,
            especialidade_indicada=esp_indicada,
            usuario_classificacao=username,
            data_classificacao=now_str,
            usuario_acao=None,
            data_acao=None,
        )
        db.add(obj)

    local_destino = _descrever_local_navegacao(tab, cod_cls, sub_reag, requer_acao_bool, False)
    tab_nome = NOMES_TABELAS_NAVEGACAO.get(tab, tab)
    grade_info = f"{payload.grade_sigla_ref or '—'}" + (f" ({payload.grade_nome_ref})" if payload.grade_nome_ref else "")
    cod_pront_int = int(payload.prontuario) if str(payload.prontuario).strip().isdigit() else 0
    nome_pac_str = (payload.nome_paciente or "").strip() or f"Paciente #{payload.prontuario}"
    esp_ind_txt = f"\nEspecialidade cirúrgica indicada: {esp_indicada}." if esp_indicada else ""

    detalhes_hist = (
        f"[Jornada Pré-operatória · {tab_nome}] Classificação '{meta['label']}' "
        f"{'registrada com pendência (alerta ativo)' if requer_acao_bool else 'executada diretamente'} "
        f"para o prontuário #{payload.prontuario} ({nome_pac_str}).\n"
        f"Transição: {local_origem} ➔ {local_destino}"
        f"{esp_ind_txt}\n"
        f"Evento de referência no AGHU: Especialidade {grade_info} · Data da consulta: {payload.data_consulta_ref or '—'} · "
        f"Status no AGHU: {payload.status_consulta_ref or '—'}."
    )

    await registrar_evento_historico(
        db=db,
        tipo=f"NAV_{cod_cls}",
        origem_menu="Jornada Pré-operatória",
        evento_tipo="SOLICITACAO" if requer_acao_bool else "EXECUCAO",
        detalhes=detalhes_hist,
        status="PENDENTE" if requer_acao_bool else "CONCLUIDO",
        especialidade=esp_indicada or payload.grade_nome_ref or payload.grade_sigla_ref or "—",
        procedimento=f"{tab_nome} · Consulta {payload.data_consulta_ref or ''}".strip(),
        codigo_paciente=cod_pront_int,
        nome_paciente=nome_pac_str,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    if cod_cls == "REALIZADA_SEM_REGISTRO_AGHU":
        dest_tab = "T2" if tab == "T1_2" else ("T4" if tab == "T3_2" else None)
        if dest_tab:
            await _encerrar_observacoes_vigentes_paciente(
                db=db,
                pac_codigo=payload.pac_codigo,
                motivo=f"Paciente realocado para {NOMES_TABELAS_NAVEGACAO.get(dest_tab, dest_tab)}",
                usuario=username,
                tabela_especifica=tab,
            )
    elif payload.encerrar_observacao_vigente:
        await _encerrar_obs_vigente_com_historico(
            db=db,
            pac_codigo=int(payload.pac_codigo),
            prontuario=str(payload.prontuario).strip(),
            nome_paciente=nome_pac_str,
            tabela_origem=tab,
            motivo=f"Encerrada ao classificar como '{meta['label']}'",
            usuario=username,
            perfil_executor=perfil_exec,
        )

    await db.commit()
    invalidate_navegacao_cache()
    return _serializar_classificacao(obj)


@router.post("/classificacao/transicao", response_model=dict)
async def transicionar_classificacao_navegacao(
    payload: TransicaoClassificacaoPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Executa transições direcionadas nas classificações Reagendar consulta EPO (T1_2) e Reagendar consulta APA (T3_2 e T4):
    - De 1. Reagendamento futuro: -> IMEDIATO (com especialidade opcional), PRINCIPAL ou SEM_SEGUIMENTO
    - De 2. Reagendamento imediato: -> PRINCIPAL, FUTURO ou SEM_SEGUIMENTO
    - De 3. Reagendamento solicitado: -> PRINCIPAL, FUTURO, IMEDIATO ou SEM_SEGUIMENTO
    """
    _verificar_permissao_navegacao(user_info)
    stmt = select(NavegacaoClassificacao).where(NavegacaoClassificacao.id == payload.id)
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Classificação não encontrada.")

    if obj.classificacao not in CLASSIFICACOES_REAGENDAMENTO_TRIPLO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transições direcionadas aplicam-se apenas às classificações Reagendar consulta EPO e Reagendar consulta APA.",
        )

    sub_atual = _resolver_substatus_reagendamento(obj) or "IMEDIATO"
    destino_raw = (payload.destino or "").strip().upper()
    if destino_raw in ("PENDENTE", "ATUAL", "MOMENTO_ATUAL"):
        destino = "IMEDIATO"
    else:
        destino = destino_raw

    destinos_permitidos = {
        "FUTURO": {"IMEDIATO", "PRINCIPAL", "SEM_SEGUIMENTO"},
        "IMEDIATO": {"PRINCIPAL", "FUTURO", "SEM_SEGUIMENTO"},
        "SOLICITADO": {"PRINCIPAL", "FUTURO", "IMEDIATO", "SEM_SEGUIMENTO"},
    }
    if destino not in destinos_permitidos.get(sub_atual, set()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transição inválida de '{sub_atual}' para '{destino}'.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = (payload.perfil_executor or "").strip() or _obter_perfil_ativo_usuario(user_info)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    tab_orig = obj.tabela_origem
    cls_orig = obj.classificacao
    pront_str = obj.prontuario
    dt_ref = obj.data_consulta_ref
    grade_ref = obj.grade_sigla_ref
    tab_nome = NOMES_TABELAS_NAVEGACAO.get(tab_orig, tab_orig)
    meta_orig = CLASSIFICACOES_POR_TABELA.get(tab_orig, {}).get(cls_orig, {})
    label_orig = meta_orig.get("label") or cls_orig
    cod_pront_int = int(pront_str) if str(pront_str).strip().isdigit() else 0
    tipo_hist_orig = f"NAV_{cls_orig}"

    local_origem = _descrever_local_navegacao(tab_orig, cls_orig, sub_atual, bool(obj.requer_acao), bool(obj.acao_realizada))

    # Localiza solicitação original mais recente no Histórico para sincronizar status se necessário
    stmt_orig = (
        select(Solicitacao)
        .where(
            Solicitacao.origem_menu.in_(["Jornada Pré-operatória", "Navegação"]),
            Solicitacao.codigo_paciente == cod_pront_int,
            Solicitacao.tipo == tipo_hist_orig,
            Solicitacao.evento_tipo == "SOLICITACAO",
        )
        .order_by(Solicitacao.data_criacao.desc())
    )
    res_orig = await db.execute(stmt_orig)
    solic_orig = res_orig.scalars().first()
    nome_pac_str = (payload.nome_paciente or "").strip() or (solic_orig.nome_paciente if solic_orig else f"Paciente #{pront_str}")
    esp_str = (solic_orig.especialidade if solic_orig else grade_ref) or "—"
    proc_str = (solic_orig.procedimento if solic_orig else f"{tab_nome} · Consulta {dt_ref or ''}") or "—"
    id_ref_txt = f" #{solic_orig.id}" if solic_orig else ""

    if destino == "IMEDIATO":
        if sub_atual == "FUTURO":
            esp_ind = (payload.especialidade_indicada or "").strip() or None
            obj.substatus_reagendamento = "IMEDIATO"
            obj.requer_acao = 1
            obj.acao_realizada = 0
            obj.data_reagendamento_pendente = now_str
            obj.especialidade_indicada = esp_ind
            obj.usuario_acao = None
            obj.data_acao = None
            local_destino = _descrever_local_navegacao(tab_orig, cls_orig, "IMEDIATO", True, False)
            esp_ind_txt = f"\nEspecialidade cirúrgica indicada: {esp_ind}." if esp_ind else ""
            detalhes_hist = (
                f"[Jornada Pré-operatória · {tab_nome}] Solicitou '{label_orig}' imediato (gerando alerta pendente) "
                f"para o prontuário #{pront_str} ({nome_pac_str}).\n"
                f"Transição: {local_origem} ➔ {local_destino}"
                f"{esp_ind_txt}"
            )
            await registrar_evento_historico(
                db=db,
                tipo=tipo_hist_orig,
                origem_menu="Jornada Pré-operatória",
                evento_tipo="SOLICITACAO",
                detalhes=detalhes_hist,
                status="PENDENTE",
                especialidade=esp_ind or esp_str,
                procedimento=proc_str,
                codigo_paciente=cod_pront_int,
                nome_paciente=nome_pac_str,
                perfil_executor=perfil_exec,
                usuario=username,
            )
        else:
            # Desfazer de SOLICITADO -> IMEDIATO (preserva data_reagendamento_pendente e especialidade_indicada originais)
            obj.substatus_reagendamento = "IMEDIATO"
            obj.requer_acao = 1
            obj.acao_realizada = 0
            if not obj.data_reagendamento_pendente:
                obj.data_reagendamento_pendente = obj.data_classificacao or now_str
            obj.usuario_acao = None
            obj.data_acao = None
            if solic_orig:
                solic_orig.status = "PENDENTE"
            local_destino = _descrever_local_navegacao(tab_orig, cls_orig, "IMEDIATO", True, False)
            esp_ind_preserv = obj.especialidade_indicada
            esp_ind_txt = f"\nEspecialidade cirúrgica indicada: {esp_ind_preserv}." if esp_ind_preserv else ""
            detalhes_hist = (
                f"[Jornada Pré-operatória · {tab_nome}] Desfez a classificação/marcação de '{label_orig}' como solicitada "
                f"para o prontuário #{pront_str} ({nome_pac_str}).\n"
                f"Transição: {local_origem} ➔ {local_destino}"
                f"{esp_ind_txt}"
            )
            await registrar_evento_historico(
                db=db,
                tipo=tipo_hist_orig,
                origem_menu="Jornada Pré-operatória",
                evento_tipo="CANCELAMENTO_EXECUCAO",
                detalhes=detalhes_hist,
                status="CANCELADO",
                especialidade=esp_ind_preserv or esp_str,
                procedimento=proc_str,
                codigo_paciente=cod_pront_int,
                nome_paciente=nome_pac_str,
                perfil_executor=perfil_exec,
                usuario=username,
            )

        if payload.encerrar_observacao_vigente:
            await _encerrar_obs_vigente_com_historico(
                db=db,
                pac_codigo=int(obj.pac_codigo),
                prontuario=pront_str,
                nome_paciente=nome_pac_str,
                tabela_origem=tab_orig,
                motivo=f"Encerrada durante transição de '{label_orig}' para '2. Reagendamento imediato'",
                usuario=username,
                perfil_executor=perfil_exec,
            )

        await db.commit()
        invalidate_navegacao_cache()
        return {"ok": True, "destino": destino, "classificacao": _serializar_classificacao(obj)}

    if destino == "FUTURO":
        vinha_de_imediato = sub_atual == "IMEDIATO"
        if vinha_de_imediato and solic_orig and solic_orig.status == "PENDENTE":
            solic_orig.status = "CANCELADO"

        obj.substatus_reagendamento = "FUTURO"
        obj.requer_acao = 0
        obj.acao_realizada = 0
        obj.data_reagendamento_pendente = None
        obj.usuario_acao = None
        obj.data_acao = None
        local_destino = _descrever_local_navegacao(tab_orig, cls_orig, "FUTURO", False, False)
        esp_ind_preserv = obj.especialidade_indicada
        esp_ind_txt = f"\nEspecialidade cirúrgica indicada: {esp_ind_preserv}." if esp_ind_preserv else ""

        detalhes_hist = (
            f"Cancelou a solicitação{id_ref_txt} ({label_orig}): Reagendamento imediato cancelado na {tab_nome} "
            f"para o prontuário #{pront_str} ({nome_pac_str}), retornando para Reagendamento futuro.\n"
            f"Transição: {local_origem} ➔ {local_destino}"
            f"{esp_ind_txt}"
            if vinha_de_imediato
            else f"[Jornada Pré-operatória · {tab_nome}] Desfez a classificação/marcação de '{label_orig}' do prontuário #{pront_str} ({nome_pac_str}), "
            f"retornando para Reagendamento futuro.\n"
            f"Transição: {local_origem} ➔ {local_destino}"
            f"{esp_ind_txt}"
        )
        await registrar_evento_historico(
            db=db,
            tipo=tipo_hist_orig,
            origem_menu="Jornada Pré-operatória",
            evento_tipo="CANCELAMENTO" if vinha_de_imediato else "CANCELAMENTO_EXECUCAO",
            detalhes=detalhes_hist,
            status="CANCELADO",
            especialidade=esp_str,
            procedimento=proc_str,
            codigo_paciente=cod_pront_int,
            nome_paciente=nome_pac_str,
            perfil_executor=perfil_exec,
            usuario=username,
        )
        if payload.encerrar_observacao_vigente:
            await _encerrar_obs_vigente_com_historico(
                db=db,
                pac_codigo=int(obj.pac_codigo),
                prontuario=pront_str,
                nome_paciente=nome_pac_str,
                tabela_origem=tab_orig,
                motivo=f"Encerrada durante transição de '{label_orig}' para '1. Reagendamento futuro'",
                usuario=username,
                perfil_executor=perfil_exec,
            )
        await db.commit()
        invalidate_navegacao_cache()
        return {"ok": True, "destino": destino, "classificacao": _serializar_classificacao(obj)}

    if destino == "SEM_SEGUIMENTO":
        if sub_atual == "IMEDIATO" and solic_orig and solic_orig.status == "PENDENTE":
            solic_orig.status = "CANCELADO"

        obj.classificacao = "SEM_SEGUIMENTO"
        obj.substatus_reagendamento = None
        obj.requer_acao = 0
        obj.acao_realizada = 0
        obj.data_reagendamento_pendente = None
        obj.especialidade_indicada = None
        obj.usuario_classificacao = username
        obj.data_classificacao = now_str
        obj.usuario_acao = None
        obj.data_acao = None
        local_destino = _descrever_local_navegacao(tab_orig, "SEM_SEGUIMENTO", None, False, False)

        acao_txt = "Desfez o reagendamento solicitado e classificou" if sub_atual == "SOLICITADO" else "Cancelou o reagendamento e classificou"
        detalhes_hist = (
            f"[Jornada Pré-operatória · {tab_nome}] {acao_txt} o prontuário #{pront_str} ({nome_pac_str}) "
            f"como 'Sem seguimento cirúrgico'.\n"
            f"Transição: {local_origem} ➔ {local_destino}"
        )
        await registrar_evento_historico(
            db=db,
            tipo="NAV_SEM_SEGUIMENTO",
            origem_menu="Jornada Pré-operatória",
            evento_tipo="EXECUCAO",
            detalhes=detalhes_hist,
            status="CONCLUIDO",
            especialidade=esp_str,
            procedimento=proc_str,
            codigo_paciente=cod_pront_int,
            nome_paciente=nome_pac_str,
            perfil_executor=perfil_exec,
            usuario=username,
        )
        if payload.encerrar_observacao_vigente:
            await _encerrar_obs_vigente_com_historico(
                db=db,
                pac_codigo=int(obj.pac_codigo),
                prontuario=pront_str,
                nome_paciente=nome_pac_str,
                tabela_origem=tab_orig,
                motivo="Encerrada ao classificar como 'Sem seguimento cirúrgico'",
                usuario=username,
                perfil_executor=perfil_exec,
            )
        await db.commit()
        invalidate_navegacao_cache()
        return {"ok": True, "destino": destino, "classificacao": _serializar_classificacao(obj)}

    # destino == "PRINCIPAL"
    vinha_de_imediato = sub_atual == "IMEDIATO"
    if vinha_de_imediato and solic_orig and solic_orig.status == "PENDENTE":
        solic_orig.status = "CANCELADO"

    local_destino = _descrever_local_navegacao(tab_orig, "PRINCIPAL")
    detalhes_hist = (
        f"Cancelou a solicitação{id_ref_txt} ({label_orig}): Solicitação imediata '{label_orig}' cancelada na {tab_nome} "
        f"para o prontuário #{pront_str} ({nome_pac_str}), retornando o paciente à Lista Principal.\n"
        f"Transição: {local_origem} ➔ {local_destino}"
        if vinha_de_imediato
        else f"[Jornada Pré-operatória · {tab_nome}] Desfez a classificação '{label_orig}' do prontuário #{pront_str} ({nome_pac_str}), "
        f"retornando o paciente à Lista Principal.\n"
        f"Transição: {local_origem} ➔ {local_destino}"
    )
    await registrar_evento_historico(
        db=db,
        tipo=tipo_hist_orig,
        origem_menu="Jornada Pré-operatória",
        evento_tipo="CANCELAMENTO" if vinha_de_imediato else "CANCELAMENTO_EXECUCAO",
        detalhes=detalhes_hist,
        status="CANCELADO",
        especialidade=esp_str,
        procedimento=proc_str,
        codigo_paciente=cod_pront_int,
        nome_paciente=nome_pac_str,
        perfil_executor=perfil_exec,
        usuario=username,
    )
    if payload.encerrar_observacao_vigente:
        await _encerrar_obs_vigente_com_historico(
            db=db,
            pac_codigo=int(obj.pac_codigo),
            prontuario=pront_str,
            nome_paciente=nome_pac_str,
            tabela_origem=tab_orig,
            motivo=f"Encerrada ao retornar de '{label_orig}' para Lista Principal",
            usuario=username,
            perfil_executor=perfil_exec,
        )
    await db.delete(obj)
    await db.commit()
    invalidate_navegacao_cache()
    return {"ok": True, "destino": destino, "id": payload.id}


@router.post("/classificacao/ticar", response_model=dict)
async def ticar_acao_classificacao_navegacao(
    payload: TicarAcaoClassificacaoPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_navegacao(user_info)
    stmt = select(NavegacaoClassificacao).where(NavegacaoClassificacao.id == payload.id)
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classificação não encontrada.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = (payload.perfil_executor or "").strip() or _obter_perfil_ativo_usuario(user_info)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sub_antes = _resolver_substatus_reagendamento(obj)
    if obj.classificacao in CLASSIFICACOES_REAGENDAMENTO_TRIPLO and payload.acao_realizada and sub_antes == "FUTURO":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Só é possível marcar como solicitada a partir de '2. Reagendamento imediato'.",
        )

    local_origem = _descrever_local_navegacao(
        obj.tabela_origem,
        obj.classificacao,
        sub_antes,
        bool(obj.requer_acao),
        bool(obj.acao_realizada),
    )

    obj.acao_realizada = 1 if payload.acao_realizada else 0
    obj.usuario_acao = username if payload.acao_realizada else None
    obj.data_acao = now_str if payload.acao_realizada else None
    if obj.classificacao in CLASSIFICACOES_REAGENDAMENTO_TRIPLO:
        obj.substatus_reagendamento = "SOLICITADO" if payload.acao_realizada else "IMEDIATO"
        obj.requer_acao = 1
        if not obj.data_reagendamento_pendente:
            obj.data_reagendamento_pendente = obj.data_classificacao or now_str

    local_destino = _descrever_local_navegacao(
        obj.tabela_origem,
        obj.classificacao,
        _resolver_substatus_reagendamento(obj),
        bool(obj.requer_acao),
        bool(obj.acao_realizada),
    )

    meta = CLASSIFICACOES_POR_TABELA.get(obj.tabela_origem, {}).get(obj.classificacao, {})
    label_cls = meta.get("label") or obj.classificacao
    tab_nome = NOMES_TABELAS_NAVEGACAO.get(obj.tabela_origem, obj.tabela_origem)
    cod_pront_int = int(obj.prontuario) if str(obj.prontuario).strip().isdigit() else 0
    tipo_hist = f"NAV_{obj.classificacao}"

    # Localiza a solicitação original mais recente desta classificação no histórico para atualizar seu status e vincular a Resposta
    stmt_orig = (
        select(Solicitacao)
        .where(
            Solicitacao.origem_menu.in_(["Jornada Pré-operatória", "Navegação"]),
            Solicitacao.codigo_paciente == cod_pront_int,
            Solicitacao.tipo == tipo_hist,
            Solicitacao.evento_tipo == "SOLICITACAO",
        )
        .order_by(Solicitacao.data_criacao.desc())
    )
    res_orig = await db.execute(stmt_orig)
    solic_orig = res_orig.scalars().first()
    nome_pac_str = (payload.nome_paciente or "").strip() or (solic_orig.nome_paciente if solic_orig else f"Paciente #{obj.prontuario}")
    esp_ind = getattr(obj, "especialidade_indicada", None) or None
    esp_str = esp_ind or (solic_orig.especialidade if solic_orig else obj.grade_sigla_ref) or "—"
    proc_str = (solic_orig.procedimento if solic_orig else f"{tab_nome} · Consulta {obj.data_consulta_ref or ''}") or "—"
    esp_ind_txt = f"\nEspecialidade cirúrgica indicada: {esp_ind}." if esp_ind else ""

    is_agendamento_consulta = obj.classificacao in ("REAGENDAR_EPO", "AGENDAR_APA", "REAGENDAR_APA")
    termo_cumprimento = "solicitada" if is_agendamento_consulta else "executada"

    if payload.acao_realizada:
        id_ref_txt = f" #{solic_orig.id}" if solic_orig else ""
        if solic_orig:
            solic_orig.status = "CONCLUIDO"
        detalhes_resp = (
            f"Aprovou a solicitação{id_ref_txt} ({label_cls}). "
            f"Justificativa: Ação '{label_cls}' marcada como {termo_cumprimento} na classificação da {tab_nome} "
            f"para o prontuário #{obj.prontuario} ({nome_pac_str}).\n"
            f"Transição: {local_origem} ➔ {local_destino}"
            f"{esp_ind_txt}"
        )
        await registrar_evento_historico(
            db=db,
            tipo=tipo_hist,
            origem_menu="Jornada Pré-operatória",
            evento_tipo="RESPOSTA",
            detalhes=detalhes_resp,
            status="CONCLUIDO",
            especialidade=esp_str,
            procedimento=proc_str,
            codigo_paciente=cod_pront_int,
            nome_paciente=nome_pac_str,
            perfil_executor=perfil_exec,
            usuario=username,
        )
    else:
        if solic_orig:
            solic_orig.status = "PENDENTE"
        detalhes_reab = (
            f"[Jornada Pré-operatória · {tab_nome}] Desfez a classificação/marcação de '{label_cls}' como {termo_cumprimento} "
            f"para o prontuário #{obj.prontuario} ({nome_pac_str}).\n"
            f"Transição: {local_origem} ➔ {local_destino}"
            f"{esp_ind_txt}"
        )
        await registrar_evento_historico(
            db=db,
            tipo=tipo_hist,
            origem_menu="Jornada Pré-operatória",
            evento_tipo="CANCELAMENTO_EXECUCAO",
            detalhes=detalhes_reab,
            status="CANCELADO",
            especialidade=esp_str,
            procedimento=proc_str,
            codigo_paciente=cod_pront_int,
            nome_paciente=nome_pac_str,
            perfil_executor=perfil_exec,
            usuario=username,
        )

    if payload.encerrar_observacao_vigente:
        acao_lbl = f"marcar '{label_cls}' como {termo_cumprimento}" if payload.acao_realizada else f"desfazer marcação de '{label_cls}'"
        await _encerrar_obs_vigente_com_historico(
            db=db,
            pac_codigo=int(obj.pac_codigo),
            prontuario=str(obj.prontuario).strip(),
            nome_paciente=nome_pac_str,
            tabela_origem=obj.tabela_origem,
            motivo=f"Encerrada ao {acao_lbl}",
            usuario=username,
            perfil_executor=perfil_exec,
        )

    await db.commit()
    invalidate_navegacao_cache()
    return _serializar_classificacao(obj)


@router.delete("/classificacao/{classificacao_id:path}", response_model=dict)
async def desfazer_classificacao_navegacao(
    classificacao_id: str,
    perfil_executor: Optional[str] = None,
    nome_paciente: Optional[str] = None,
    encerrar_observacao_vigente: bool = False,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_navegacao(user_info)
    stmt = select(NavegacaoClassificacao).where(NavegacaoClassificacao.id == classificacao_id)
    res = await db.execute(stmt)
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Classificação não encontrada.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = (perfil_executor or "").strip() or _obter_perfil_ativo_usuario(user_info)

    pac_cod = obj.pac_codigo
    pront_str = obj.prontuario
    tab_orig = obj.tabela_origem
    cls_tipo = obj.classificacao
    requer_acao_bool = bool(obj.requer_acao)
    acao_ja_realizada_bool = bool(obj.acao_realizada)
    dt_ref = obj.data_consulta_ref
    grade_ref = obj.grade_sigla_ref

    local_origem = _descrever_local_navegacao(
        tab_orig,
        cls_tipo,
        _resolver_substatus_reagendamento(obj),
        requer_acao_bool,
        acao_ja_realizada_bool,
    )
    local_destino = _descrever_local_navegacao(tab_orig, "PRINCIPAL")

    meta = CLASSIFICACOES_POR_TABELA.get(tab_orig, {}).get(cls_tipo, {})
    label_cls = meta.get("label") or cls_tipo
    tab_nome = NOMES_TABELAS_NAVEGACAO.get(tab_orig, tab_orig)
    cod_pront_int = int(pront_str) if str(pront_str).strip().isdigit() else 0
    tipo_hist = f"NAV_{cls_tipo}"

    # Localiza o registro original no histórico
    stmt_orig = (
        select(Solicitacao)
        .where(
            Solicitacao.origem_menu.in_(["Jornada Pré-operatória", "Navegação"]),
            Solicitacao.codigo_paciente == cod_pront_int,
            Solicitacao.tipo == tipo_hist,
        )
        .order_by(Solicitacao.data_criacao.desc())
    )
    res_orig = await db.execute(stmt_orig)
    solic_orig = res_orig.scalars().first()
    nome_pac_str = (nome_paciente or "").strip() or (solic_orig.nome_paciente if solic_orig else f"Paciente #{pront_str}")
    esp_str = (solic_orig.especialidade if solic_orig else grade_ref) or "—"
    proc_str = (solic_orig.procedimento if solic_orig else f"{tab_nome} · Consulta {dt_ref or ''}") or "—"

    is_cancelamento_solicitacao_pendente = requer_acao_bool and not acao_ja_realizada_bool

    if solic_orig and solic_orig.evento_tipo == "SOLICITACAO" and solic_orig.status == "PENDENTE":
        solic_orig.status = "CANCELADO"

    id_ref_txt = f" #{solic_orig.id}" if solic_orig else ""
    await registrar_evento_historico(
        db=db,
        tipo=tipo_hist,
        origem_menu="Jornada Pré-operatória",
        evento_tipo="CANCELAMENTO" if is_cancelamento_solicitacao_pendente else "CANCELAMENTO_EXECUCAO",
        detalhes=(
            f"Cancelou a solicitação{id_ref_txt} ({label_cls}): Solicitação pendente '{label_cls}' cancelada na {tab_nome} "
            f"para o prontuário #{pront_str} ({nome_pac_str}), retornando o paciente à Lista Principal.\n"
            f"Transição: {local_origem} ➔ {local_destino}"
            if is_cancelamento_solicitacao_pendente
            else f"[Jornada Pré-operatória · {tab_nome}] Desfez a classificação '{label_cls}' do prontuário #{pront_str} ({nome_pac_str}), "
            f"retornando o paciente à Lista Principal e status anterior.\n"
            f"Transição: {local_origem} ➔ {local_destino}"
        ),
        status="CANCELADO",
        especialidade=esp_str,
        procedimento=proc_str,
        codigo_paciente=cod_pront_int,
        nome_paciente=nome_pac_str,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    await db.delete(obj)

    # Se desfez a promoção REALIZADA_SEM_REGISTRO_AGHU de T1_2 -> T2 ou de T3_2 -> T4,
    # remove também eventual classificação dependente em T2 ou T4 para retornar limpo à lista principal de origem
    if cls_tipo == "REALIZADA_SEM_REGISTRO_AGHU":
        tab_dependente = "T2" if tab_orig == "T1_2" else ("T4" if tab_orig == "T3_2" else None)
        if tab_dependente:
            dep_id = f"{pac_cod}:{tab_dependente}"
            res_dep = await db.execute(select(NavegacaoClassificacao).where(NavegacaoClassificacao.id == dep_id))
            dep_obj = res_dep.scalar_one_or_none()
            if dep_obj:
                await db.delete(dep_obj)
            await _encerrar_observacoes_vigentes_paciente(
                db=db,
                pac_codigo=pac_cod,
                motivo=f"Paciente retornado para {NOMES_TABELAS_NAVEGACAO.get(tab_orig, tab_orig)}",
                usuario=username,
                tabela_especifica=tab_dependente,
            )
    elif encerrar_observacao_vigente:
        await _encerrar_obs_vigente_com_historico(
            db=db,
            pac_codigo=int(pac_cod),
            prontuario=str(pront_str).strip(),
            nome_paciente=nome_pac_str,
            tabela_origem=tab_orig,
            motivo=f"Encerrada ao cancelar/desfazer '{label_cls}'",
            usuario=username,
            perfil_executor=perfil_exec,
        )

    await db.commit()
    invalidate_navegacao_cache()
    return {"ok": True, "id": classificacao_id}


# =========================================================================
# Observações Vigentes e Linha do Tempo Única do Paciente na Jornada
# =========================================================================


def _serializar_observacao(obs: NavegacaoObservacao) -> Dict[str, Any]:
    return {
        "id": obs.id,
        "pac_codigo": obs.pac_codigo,
        "prontuario": obs.prontuario,
        "tabela_origem": obs.tabela_origem,
        "tabela_nome": NOMES_TABELAS_NAVEGACAO.get(obs.tabela_origem, obs.tabela_origem),
        "numero_consulta_ref": obs.numero_consulta_ref,
        "data_consulta_ref": obs.data_consulta_ref,
        "texto": obs.texto,
        "status": obs.status,
        "vigente": obs.status == "VIGENTE",
        "usuario_criacao": obs.usuario_criacao,
        "perfil_criacao": obs.perfil_criacao,
        "data_criacao": obs.data_criacao,
        "data_encerramento": obs.data_encerramento,
        "usuario_encerramento": obs.usuario_encerramento,
        "motivo_encerramento": obs.motivo_encerramento,
    }


async def _encerrar_observacoes_vigentes_paciente(
    db: AsyncSession,
    pac_codigo: int,
    motivo: str,
    usuario: Optional[str] = None,
    tabela_especifica: Optional[str] = None,
) -> int:
    await _garantir_tabelas_jornada_extras(db)
    stmt = select(NavegacaoObservacao).where(
        NavegacaoObservacao.pac_codigo == int(pac_codigo),
        NavegacaoObservacao.status == "VIGENTE",
    )
    if tabela_especifica:
        stmt = stmt.where(NavegacaoObservacao.tabela_origem == tabela_especifica)
    res = await db.execute(stmt)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    encerradas = 0
    for obs in res.scalars().all():
        obs.status = "ENCERRADA"
        obs.data_encerramento = now_str
        obs.usuario_encerramento = usuario or "SISTEMA"
        obs.motivo_encerramento = motivo
        encerradas += 1
    return encerradas


async def _encerrar_obs_vigente_com_historico(
    db: AsyncSession,
    pac_codigo: int,
    prontuario: str,
    nome_paciente: str,
    tabela_origem: str,
    motivo: str,
    usuario: str,
    perfil_executor: str,
) -> int:
    """Encerra observações vigentes do paciente na tabela atual e registra no Histórico quando houver encerramento."""
    encerradas = await _encerrar_observacoes_vigentes_paciente(
        db=db,
        pac_codigo=pac_codigo,
        motivo=motivo,
        usuario=usuario,
        tabela_especifica=tabela_origem,
    )
    if encerradas > 0:
        tab_nome = NOMES_TABELAS_NAVEGACAO.get(tabela_origem, tabela_origem)
        cod_pront_int = int(prontuario) if str(prontuario).strip().isdigit() else 0
        await registrar_evento_historico(
            db=db,
            tipo="NAV_OBSERVACAO",
            origem_menu="Jornada Pré-operatória",
            evento_tipo="EXECUCAO",
            detalhes=(
                f"[Jornada Pré-operatória · {tab_nome}] Encerrou a observação vigente do prontuário "
                f"#{prontuario} ({nome_paciente}). Motivo: {motivo}."
            ),
            status="CONCLUIDO",
            especialidade="—",
            procedimento=tab_nome,
            codigo_paciente=cod_pront_int,
            nome_paciente=nome_paciente,
            perfil_executor=perfil_executor,
            usuario=usuario,
        )
    return encerradas


async def _sincronizar_estados_e_observacoes(
    db: AsyncSession,
    listas_por_tabela: Dict[str, List[Dict[str, Any]]],
    realocados_fora_janela: Optional[List[Tuple[int, str, Dict[str, Any]]]] = None,
) -> None:
    """
    Sincroniza em lote o estado de painel dos pacientes na Jornada:
    1) Detecta realocações entre os 6 painéis e registra em `navegacao_transicoes_aghu`;
    2) Encerra automaticamente observações VIGENTE cuja `tabela_origem` difere do painel atual do paciente;
    3) Anexa `observacao_vigente` e `total_observacoes` a cada linha exibida nos painéis.
    """
    await _garantir_tabelas_jornada_extras(db)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    estado_atual_map: Dict[int, tuple] = {}
    for tab_id, lista in listas_por_tabela.items():
        for item in lista:
            pcod = int(item["pac_codigo"])
            estado_atual_map[pcod] = (tab_id, item)
    for pcod_r, nova_tab_r, item_r in (realocados_fora_janela or []):
        if int(pcod_r) not in estado_atual_map:
            estado_atual_map[int(pcod_r)] = (nova_tab_r, item_r)

    res_est = await db.execute(select(NavegacaoEstadoPaciente))
    estados_db: Dict[int, NavegacaoEstadoPaciente] = {
        int(e.pac_codigo): e for e in res_est.scalars().all()
    }

    houve_alteracao = False
    for pcod, (nova_tab, item) in estado_atual_map.items():
        prev = estados_db.get(pcod)
        num_c = item.get("numero_consulta")
        dt_c = item.get("data_consulta")
        grd_s = item.get("grade_sigla")
        st_c = item.get("status")
        if prev is None:
            db.add(NavegacaoEstadoPaciente(
                pac_codigo=pcod,
                prontuario=str(item.get("prontuario") or ""),
                tabela_atual=nova_tab,
                numero_consulta=num_c,
                data_consulta=dt_c,
                grade_sigla=grd_s,
                status_consulta=st_c,
                atualizado_em=now_str,
            ))
            houve_alteracao = True
        else:
            mudou_tabela = prev.tabela_atual != nova_tab
            mudou_evento = (
                prev.numero_consulta != num_c
                or (prev.data_consulta or "") != (dt_c or "")
                or (prev.status_consulta or "") != (st_c or "")
            )
            if mudou_tabela:
                # Registra transição automática do AGHU se não for mera promoção manual do mesmo número de consulta
                mesma_consulta_promovida = bool(item.get("promovido_sem_registro")) and prev.numero_consulta == num_c
                if not mesma_consulta_promovida:
                    db.add(NavegacaoTransicaoAghu(
                        id=str(uuid.uuid4()),
                        pac_codigo=pcod,
                        prontuario=str(item.get("prontuario") or prev.prontuario or ""),
                        tabela_origem=prev.tabela_atual,
                        tabela_destino=nova_tab,
                        numero_consulta=num_c,
                        data_consulta=dt_c,
                        grade_sigla=grd_s,
                        grade_nome=item.get("grade_nome"),
                        status_consulta=st_c,
                        data_deteccao=now_str,
                    ))
                prev.tabela_atual = nova_tab
                prev.numero_consulta = num_c
                prev.data_consulta = dt_c
                prev.grade_sigla = grd_s
                prev.status_consulta = st_c
                prev.atualizado_em = now_str
                houve_alteracao = True
            elif mudou_evento:
                prev.numero_consulta = num_c
                prev.data_consulta = dt_c
                prev.grade_sigla = grd_s
                prev.status_consulta = st_c
                prev.atualizado_em = now_str
                houve_alteracao = True

    res_obs = await db.execute(
        select(NavegacaoObservacao).order_by(NavegacaoObservacao.data_criacao.desc())
    )
    todas_obs = res_obs.scalars().all()
    obs_vigente_por_pac: Dict[int, Dict[str, Any]] = {}
    total_obs_por_pac: Dict[int, int] = {}

    for obs in todas_obs:
        pcod = int(obs.pac_codigo)
        total_obs_por_pac[pcod] = total_obs_por_pac.get(pcod, 0) + 1
        if obs.status == "VIGENTE":
            if pcod in estado_atual_map:
                nova_tab, _it = estado_atual_map[pcod]
                if nova_tab != obs.tabela_origem:
                    obs.status = "ENCERRADA"
                    obs.data_encerramento = now_str
                    obs.usuario_encerramento = "AGHU"
                    obs.motivo_encerramento = f"Paciente realocado para {NOMES_TABELAS_NAVEGACAO.get(nova_tab, nova_tab)}"
                    houve_alteracao = True
                    continue
            if pcod not in obs_vigente_por_pac:
                obs_vigente_por_pac[pcod] = _serializar_observacao(obs)

    if houve_alteracao:
        await db.commit()

    for _tab_id, lista in listas_por_tabela.items():
        for item in lista:
            pcod = int(item["pac_codigo"])
            item["observacao_vigente"] = obs_vigente_por_pac.get(pcod)
            item["total_observacoes"] = total_obs_por_pac.get(pcod, 0)


def _normalizar_data_ordenacao(dt_str: Optional[str]) -> str:
    s = str(dt_str or "").strip().replace("T", " ")
    if len(s) == 10:
        return f"{s} 00:00:00"
    if len(s) == 16:
        return f"{s}:00"
    return s[:19]


def _montar_timeline_unica(
    observacoes: List[Dict[str, Any]],
    acoes_manuais: List[Dict[str, Any]],
    consultas_aghu: List[Dict[str, Any]],
    transicoes_aghu_db: List[Dict[str, Any]],
    siglas_epo_set: set,
    siglas_apa_set: set,
    hoje_date: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Constrói a linha do tempo única do paciente na Jornada Pré-operatória ordenada
    de cima para baixo da mais recente para a mais antiga (DESC), integrando:
    1) Observações (vigente e anteriores);
    2) Classificações/subclassificações manuais;
    3) Eventos e transições entre painéis gerados pelo AGHU (nova consulta EPO ou nova consulta APA).
    """
    if hoje_date is None:
        hoje_date = datetime.now().date()

    obs_ordenadas = sorted(
        observacoes,
        key=lambda o: _normalizar_data_ordenacao(o.get("data_criacao")),
        reverse=True,
    )
    obs_vigente = next((o for o in obs_ordenadas if o.get("status") == "VIGENTE"), None)

    timeline: List[Dict[str, Any]] = []

    # 1) Observações
    for o in obs_ordenadas:
        dt_ev = o.get("data_criacao") or ""
        timeline.append({
            "id": f"obs-{o.get('id')}",
            "tipo_evento": "OBSERVACAO",
            "data_evento": dt_ev,
            "data_ordenacao": _normalizar_data_ordenacao(dt_ev),
            "prioridade": 3 if o.get("status") == "VIGENTE" else 2,
            "obs_id": o.get("id"),
            "vigente": o.get("status") == "VIGENTE",
            "status": o.get("status"),
            "texto": o.get("texto"),
            "tabela_origem": o.get("tabela_origem"),
            "tabela_nome": o.get("tabela_nome") or NOMES_TABELAS_NAVEGACAO.get(o.get("tabela_origem") or "", o.get("tabela_origem") or ""),
            "usuario": o.get("usuario_criacao") or "—",
            "perfil": o.get("perfil_criacao") or "",
            "data_encerramento": o.get("data_encerramento"),
            "usuario_encerramento": o.get("usuario_encerramento"),
            "motivo_encerramento": o.get("motivo_encerramento"),
        })

    # 2) Classificações / Subclassificações manuais (Histórico da Jornada)
    for ac in acoes_manuais:
        det = str(ac.get("detalhes") or "")
        trans_m = re.search(r"(?:^|\n)\s*Transição:\s*([^\n]+?)\s*(?:➔|->)\s*([^\n]+)", det, re.IGNORECASE)
        origem_txt = trans_m.group(1).strip() if trans_m else None
        destino_txt = trans_m.group(2).strip() if trans_m else None
        esp_m = re.search(r"(?:^|\n)\s*Especialidade cirúrgica indicada:\s*([^\n]+)", det, re.IGNORECASE)
        esp_ind = esp_m.group(1).strip().rstrip(".") if esp_m else None
        primeira_linha = det.splitlines()[0].strip() if det else ""
        dt_ev = str(ac.get("data_criacao") or "")
        timeline.append({
            "id": f"cls-{ac.get('id')}",
            "tipo_evento": "CLASSIFICACAO_MANUAL",
            "data_evento": dt_ev,
            "data_ordenacao": _normalizar_data_ordenacao(dt_ev),
            "prioridade": 2,
            "acao_tipo": ac.get("tipo"),
            "evento_tipo": ac.get("evento_tipo"),
            "status": ac.get("status"),
            "origem": origem_txt,
            "destino": destino_txt,
            "especialidade_indicada": esp_ind,
            "resumo": primeira_linha,
            "usuario": ac.get("usuario") or "—",
            "perfil": ac.get("perfil_executor") or "",
        })

    # 3) Eventos / Transições no AGHU (todas as consultas EPO e APA do paciente ordenadas ASC para inferir transições)
    consultas_asc = sorted(
        consultas_aghu,
        key=lambda c: (
            _normalizar_data_ordenacao(
                c["dt_consulta"].strftime("%Y-%m-%d %H:%M")
                if isinstance(c.get("dt_consulta"), datetime)
                else str(c.get("dt_consulta") or "")
            ),
            int(c.get("numero_consulta") or 0),
        ),
    )
    painel_anterior: Optional[str] = None
    chaves_aghu_vistas = set()

    for c in consultas_asc:
        sigla = str(c.get("grade_sigla") or "").strip().upper()
        dt_val = c.get("dt_consulta")
        st_info = _mapear_status_consulta(
            c.get("ret_seq"),
            c.get("retorno_descricao") or "",
            dt_val if isinstance(dt_val, datetime) else None,
            hoje_date,
        )
        if isinstance(dt_val, datetime):
            dt_str = dt_val.strftime("%Y-%m-%d %H:%M")
            is_futuro = dt_val.date() > hoje_date
        else:
            dt_str = str(dt_val or "").strip()
            is_futuro = False

        is_apa = sigla in siglas_apa_set
        etapa = "APA" if is_apa else "EPO"
        if is_apa:
            if st_info["status"] == "Agendado":
                tab_dest = "T3_1"
            elif st_info["status"] == "Realizado":
                tab_dest = "T4"
            else:
                tab_dest = "T3_2"
        else:
            if st_info["status"] == "Agendado":
                tab_dest = "T1_1"
            elif st_info["status"] == "Realizado":
                tab_dest = "T2"
            else:
                tab_dest = "T1_2"

        tab_orig = painel_anterior if (painel_anterior and painel_anterior != tab_dest) else None
        num_c = c.get("numero_consulta")
        chaves_aghu_vistas.add((num_c, tab_dest))

        timeline.append({
            "id": f"aghu-{num_c}-{tab_dest}",
            "tipo_evento": "EVENTO_AGHU",
            "data_evento": dt_str,
            "data_ordenacao": _normalizar_data_ordenacao(dt_str),
            "prioridade": 1,
            "etapa": etapa,
            "numero_consulta": num_c,
            "grade_sigla": c.get("grade_sigla") or sigla,
            "grade_nome": c.get("grade_nome") or "",
            "status_consulta": st_info["status_detalhe"] or st_info["status"],
            "tabela_origem": tab_orig,
            "tabela_origem_nome": NOMES_TABELAS_NAVEGACAO.get(tab_orig, tab_orig) if tab_orig else None,
            "tabela_destino": tab_dest,
            "tabela_destino_nome": NOMES_TABELAS_NAVEGACAO.get(tab_dest, tab_dest),
            "futuro": is_futuro,
            "fonte": "AGHU",
        })
        painel_anterior = tab_dest

    # Complementa com transições detectadas em `navegacao_transicoes_aghu` ainda não representadas
    for tr in transicoes_aghu_db:
        chave_tr = (tr.get("numero_consulta"), tr.get("tabela_destino"))
        if chave_tr in chaves_aghu_vistas:
            continue
        dt_ev = str(tr.get("data_deteccao") or tr.get("data_consulta") or "")
        tab_orig = tr.get("tabela_origem")
        tab_dest = tr.get("tabela_destino") or ""
        etapa = "APA" if tab_dest.startswith("T3") or tab_dest == "T4" else "EPO"
        timeline.append({
            "id": f"aghu-tr-{tr.get('id')}",
            "tipo_evento": "EVENTO_AGHU",
            "data_evento": dt_ev,
            "data_ordenacao": _normalizar_data_ordenacao(dt_ev),
            "prioridade": 1,
            "etapa": etapa,
            "numero_consulta": tr.get("numero_consulta"),
            "grade_sigla": tr.get("grade_sigla") or "",
            "grade_nome": tr.get("grade_nome") or "",
            "status_consulta": tr.get("status_consulta") or "",
            "tabela_origem": tab_orig,
            "tabela_origem_nome": NOMES_TABELAS_NAVEGACAO.get(tab_orig, tab_orig) if tab_orig else None,
            "tabela_destino": tab_dest,
            "tabela_destino_nome": NOMES_TABELAS_NAVEGACAO.get(tab_dest, tab_dest),
            "futuro": False,
            "fonte": "DETECCAO",
        })

    timeline.sort(
        key=lambda ev: (ev.get("data_ordenacao") or "", int(ev.get("prioridade") or 0)),
        reverse=True,
    )

    return {
        "observacao_vigente": obs_vigente,
        "total_observacoes": len(obs_ordenadas),
        "observacoes": obs_ordenadas,
        "timeline": timeline,
    }


class CriarObservacaoPayload(BaseModel):
    pac_codigo: int
    prontuario: str
    nome_paciente: Optional[str] = None
    tabela_origem: str  # T1_1, T1_2, T2, T3_1, T3_2, T4
    numero_consulta_ref: Optional[int] = None
    data_consulta_ref: Optional[str] = None
    texto: str
    perfil_executor: Optional[str] = None


@router.post("/observacoes", response_model=dict)
async def criar_observacao_navegacao(
    payload: CriarObservacaoPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Registra uma nova observação vigente para o paciente no painel atual da Jornada Pré-operatória."""
    _verificar_permissao_navegacao(user_info)
    await _garantir_tabelas_jornada_extras(db)

    tab = (payload.tabela_origem or "").strip().upper()
    if tab not in NOMES_TABELAS_NAVEGACAO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Painel de origem '{tab}' inválido para observação.",
        )

    texto_limpo = (payload.texto or "").strip()
    if not texto_limpo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O texto da observação não pode estar vazio.",
        )

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = (payload.perfil_executor or "").strip() or _obter_perfil_ativo_usuario(user_info)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Encerra eventual observação vigente anterior do paciente (mantida no histórico da linha do tempo)
    await _encerrar_observacoes_vigentes_paciente(
        db=db,
        pac_codigo=payload.pac_codigo,
        motivo="Substituída por nova observação",
        usuario=username,
    )

    obs = NavegacaoObservacao(
        id=str(uuid.uuid4()),
        pac_codigo=int(payload.pac_codigo),
        prontuario=str(payload.prontuario).strip(),
        tabela_origem=tab,
        numero_consulta_ref=payload.numero_consulta_ref,
        data_consulta_ref=payload.data_consulta_ref,
        texto=texto_limpo,
        status="VIGENTE",
        usuario_criacao=username,
        perfil_criacao=perfil_exec,
        data_criacao=now_str,
    )
    db.add(obs)

    tab_nome = NOMES_TABELAS_NAVEGACAO.get(tab, tab)
    cod_pront_int = int(payload.prontuario) if str(payload.prontuario).strip().isdigit() else 0
    nome_pac_str = (payload.nome_paciente or "").strip() or f"Paciente #{payload.prontuario}"
    await registrar_evento_historico(
        db=db,
        tipo="NAV_OBSERVACAO",
        origem_menu="Jornada Pré-operatória",
        evento_tipo="EXECUCAO",
        detalhes=(
            f"[Jornada Pré-operatória · {tab_nome}] Observação vigente registrada "
            f"para o prontuário #{payload.prontuario} ({nome_pac_str}):\n{texto_limpo}"
        ),
        status="CONCLUIDO",
        especialidade="—",
        procedimento=f"{tab_nome} · Observação",
        codigo_paciente=cod_pront_int,
        nome_paciente=nome_pac_str,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    await db.commit()
    invalidate_navegacao_cache()
    return _serializar_observacao(obs)


@router.post("/observacoes/{obs_id}/encerrar", response_model=dict)
async def encerrar_observacao_navegacao(
    obs_id: str,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Encerra manualmente a vigência de uma observação, mantendo-a no histórico do paciente."""
    _verificar_permissao_navegacao(user_info)
    await _garantir_tabelas_jornada_extras(db)

    res = await db.execute(select(NavegacaoObservacao).where(NavegacaoObservacao.id == obs_id))
    obs = res.scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Observação não encontrada.")

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    if obs.status == "VIGENTE":
        obs.status = "ENCERRADA"
        obs.data_encerramento = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        obs.usuario_encerramento = username
        obs.motivo_encerramento = "Encerrada manualmente"
        await db.commit()
        invalidate_navegacao_cache()

    return _serializar_observacao(obs)


@router.get("/paciente/{pac_codigo}/timeline", response_model=dict)
async def obter_timeline_paciente_navegacao(
    pac_codigo: int,
    prontuario: str = Query("", description="Prontuário do paciente para cruzar classificações manuais no Histórico"),
    db: AsyncSession = Depends(get_app_db_session),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Retorna a observação vigente, o histórico de observações anteriores e a linha do tempo única
    (mais recente -> mais antiga) combinando observações, classificações/subclassificações manuais
    e eventos/transições gerados pelo AGHU (consultas EPO e APA).
    """
    _verificar_permissao_navegacao(user_info)
    await _garantir_tabelas_jornada_extras(db)

    cfg = await _obter_ou_criar_config(db)
    siglas_epo = [g["sigla"].strip().upper() for g in cfg.get("grades_epo", []) if g.get("ativo", True) and g.get("sigla")]
    siglas_apa = [g["sigla"].strip().upper() for g in cfg.get("grades_apa", []) if g.get("ativo", True) and g.get("sigla")]
    siglas_todas = list(dict.fromkeys(siglas_epo + siglas_apa))

    # 1. Observações do paciente no SQLite
    res_obs = await db.execute(
        select(NavegacaoObservacao)
        .where(NavegacaoObservacao.pac_codigo == int(pac_codigo))
        .order_by(NavegacaoObservacao.data_criacao.desc())
    )
    obs_list = [_serializar_observacao(o) for o in res_obs.scalars().all()]

    # 2. Classificações / Subclassificações manuais no Histórico (SQLite)
    pront_clean = str(prontuario or "").strip()
    if not pront_clean and obs_list:
        pront_clean = str(obs_list[0].get("prontuario") or "")
    acoes_list: List[Dict[str, Any]] = []
    if pront_clean.isdigit():
        res_ac = await db.execute(
            select(Solicitacao)
            .where(
                Solicitacao.origem_menu.in_(["Jornada Pré-operatória", "Navegação"]),
                Solicitacao.codigo_paciente == int(pront_clean),
                Solicitacao.tipo != "NAV_OBSERVACAO",
            )
            .order_by(Solicitacao.data_criacao.desc())
        )
        for s_obj in res_ac.scalars().all():
            acoes_list.append({
                "id": s_obj.id,
                "tipo": s_obj.tipo,
                "evento_tipo": s_obj.evento_tipo,
                "status": s_obj.status,
                "detalhes": s_obj.detalhes,
                "usuario": s_obj.usuario,
                "perfil_executor": s_obj.perfil_executor,
                "data_criacao": s_obj.data_criacao,
            })

    # 3. Transições AGHU detectadas e persistidas no SQLite
    res_tr = await db.execute(
        select(NavegacaoTransicaoAghu)
        .where(NavegacaoTransicaoAghu.pac_codigo == int(pac_codigo))
        .order_by(NavegacaoTransicaoAghu.data_deteccao.desc())
    )
    transicoes_db_list = [
        {
            "id": tr.id,
            "tabela_origem": tr.tabela_origem,
            "tabela_destino": tr.tabela_destino,
            "numero_consulta": tr.numero_consulta,
            "data_consulta": tr.data_consulta,
            "grade_sigla": tr.grade_sigla,
            "grade_nome": tr.grade_nome,
            "status_consulta": tr.status_consulta,
            "data_deteccao": tr.data_deteccao,
        }
        for tr in res_tr.scalars().all()
    ]

    # 4. Todas as consultas EPO e APA do paciente no AGHU (read-only)
    consultas_aghu: List[Dict[str, Any]] = []
    if aghu_db and siglas_todas:
        sql_hist_cons = text("""
            SELECT
                c.numero AS numero_consulta,
                c.dt_consulta AS dt_consulta,
                c.ret_seq AS ret_seq,
                COALESCE(r.descricao, '') AS retorno_descricao,
                e.sigla AS grade_sigla,
                e.nome_especialidade AS grade_nome
            FROM agh.aac_consultas c
            JOIN agh.aac_grade_agendamen_consultas g ON c.grd_seq = g.seq
            JOIN agh.agh_especialidades e ON g.esp_seq = e.seq
            LEFT JOIN agh.aac_retornos r ON c.ret_seq = r.seq
            WHERE c.ind_sit_consulta = 'M'
              AND c.pac_codigo = :pac_codigo
              AND e.sigla = ANY(:siglas)
            ORDER BY c.dt_consulta ASC, c.numero ASC
        """)
        res_c = await aghu_db.execute(
            sql_hist_cons,
            {"pac_codigo": int(pac_codigo), "siglas": siglas_todas},
        )
        consultas_aghu = [dict(r) for r in res_c.mappings().all()]

    resultado = _montar_timeline_unica(
        observacoes=obs_list,
        acoes_manuais=acoes_list,
        consultas_aghu=consultas_aghu,
        transicoes_aghu_db=transicoes_db_list,
        siglas_epo_set=set(siglas_epo),
        siglas_apa_set=set(siglas_apa),
        hoje_date=datetime.now().date(),
    )

    return {
        "pac_codigo": int(pac_codigo),
        "prontuario": pront_clean,
        **resultado,
    }


@router.get("/paineis", response_model=dict)
async def obter_paineis_navegacao(
    janela_meses: Optional[int] = Query(None, description="Sobrescreve a janela em meses"),
    refresh: bool = Query(False, description="Força recarregamento direto do AGHU ignorando o cache"),
    db: AsyncSession = Depends(get_app_db_session),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
):
    cfg = await _obter_ou_criar_config(db)
    meses = max(1, min(60, int(janela_meses or cfg.get("janela_meses") or 12)))

    now_mono = time.monotonic()
    if not refresh and meses in _NAVEGACAO_PAINEIS_CACHE and (now_mono - _NAVEGACAO_CACHE_TS.get(meses, 0.0)) < _NAVEGACAO_CACHE_TTL:
        return _NAVEGACAO_PAINEIS_CACHE[meses]

    if not aghu_db:
        vazio = {
            "atualizado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "janela_meses": meses,
            "config": cfg,
            "tabela_1_1_epo_agendada": [],
            "tabela_1_2_epo_nao_realizada": [],
            "tabela_2_epo_realizada": [],
            "tabela_3_1_apa_agendada": [],
            "tabela_3_2_apa_nao_realizada": [],
            "tabela_4_apa_realizada": [],
        }
        return vazio

    siglas_epo = [g["sigla"].strip().upper() for g in cfg.get("grades_epo", []) if g.get("ativo", True) and g.get("sigla")]
    siglas_preop = [g["sigla"].strip().upper() for g in cfg.get("grades_preop", []) if g.get("ativo", True) and g.get("sigla")]
    siglas_apa = [g["sigla"].strip().upper() for g in cfg.get("grades_apa", []) if g.get("ativo", True) and g.get("sigla")]

    set_epo = set(siglas_epo)
    set_apa = set(siglas_apa)
    siglas_principais = list(set_epo | set_apa)

    # Carrega todas as classificações persistidas no SQLite para cruzamento por (pac_codigo, tabela_origem)
    res_cls_all = await db.execute(select(NavegacaoClassificacao))
    classif_por_pac_tab: Dict[Any, NavegacaoClassificacao] = {
        (int(c.pac_codigo), str(c.tabela_origem)): c for c in res_cls_all.scalars().all()
    }

    tabela_1_1: List[Dict[str, Any]] = []
    tabela_1_2: List[Dict[str, Any]] = []
    tabela_2: List[Dict[str, Any]] = []
    tabela_3_1: List[Dict[str, Any]] = []
    tabela_3_2: List[Dict[str, Any]] = []
    tabela_4: List[Dict[str, Any]] = []
    realocados_fora_janela: List[Tuple[int, str, Dict[str, Any]]] = []

    if siglas_principais:
        sql_principais = text("""
            SELECT DISTINCT ON (p.prontuario, e.sigla)
                p.prontuario AS prontuario,
                p.codigo AS pac_codigo,
                p.nome AS nome,
                p.nome_social AS nome_social,
                p.dt_nascimento AS dt_nascimento,
                e.sigla AS grade_sigla,
                e.nome_especialidade AS grade_nome,
                c.grd_seq AS grd_seq,
                c.numero AS numero_consulta,
                c.dt_consulta AS dt_consulta,
                c.ret_seq AS ret_seq,
                COALESCE(r.descricao, '') AS retorno_descricao
            FROM agh.aac_consultas c
            JOIN agh.aac_grade_agendamen_consultas g ON c.grd_seq = g.seq
            JOIN agh.agh_especialidades e ON g.esp_seq = e.seq
            JOIN agh.aip_pacientes p ON c.pac_codigo = p.codigo
            LEFT JOIN agh.aac_retornos r ON c.ret_seq = r.seq
            WHERE c.ind_sit_consulta = 'M'
              AND c.pac_codigo IS NOT NULL
              AND p.prontuario IS NOT NULL
              AND e.sigla = ANY(:siglas)
              AND c.dt_consulta >= CURRENT_DATE - (:meses * INTERVAL '1 month')
            ORDER BY p.prontuario, e.sigla, c.dt_consulta DESC
        """)
        res_principais = await aghu_db.execute(sql_principais, {"siglas": siglas_principais, "meses": meses})
        rows_principais = [dict(r) for r in res_principais.mappings().all()]

        # Carrega pacientes com observação VIGENTE para mantê-los visíveis nas Listas Principais fora da janela
        await _garantir_tabelas_jornada_extras(db)
        res_obs_vig = await db.execute(
            select(NavegacaoObservacao.pac_codigo, NavegacaoObservacao.tabela_origem).where(
                NavegacaoObservacao.status == "VIGENTE"
            )
        )
        obs_vigente_tabs_por_pac: Dict[int, set] = {}
        for pcod_o, tab_o in res_obs_vig.all():
            obs_vigente_tabs_por_pac.setdefault(int(pcod_o), set()).add(str(tab_o))

        # Resgate complementar cirúrgico (sem corte de data) para pacientes fora da janela_meses que possuem:
        # (a) ação pendente (vermelho) ou reagendamento futuro (amarelo); OU
        # (b) observação VIGENTE (mantidos quando permanecerem na Lista Principal da respectiva tabela).
        pacs_na_janela = {int(r["pac_codigo"]) for r in rows_principais}
        pacs_resgate_cls = {
            int(c_obj.pac_codigo)
            for c_obj in classif_por_pac_tab.values()
            if _classificacao_isenta_janela(c_obj) and int(c_obj.pac_codigo) not in pacs_na_janela
        }
        pacs_resgate_obs = {
            int(pc_o) for pc_o in obs_vigente_tabs_por_pac.keys()
            if int(pc_o) not in pacs_na_janela
        }
        pacs_resgate = sorted(pacs_resgate_cls | pacs_resgate_obs)
        rows_resgate: List[Dict[str, Any]] = []
        if pacs_resgate:
            sql_resgate = text("""
                SELECT DISTINCT ON (p.prontuario, e.sigla)
                    p.prontuario AS prontuario,
                    p.codigo AS pac_codigo,
                    p.nome AS nome,
                    p.nome_social AS nome_social,
                    p.dt_nascimento AS dt_nascimento,
                    e.sigla AS grade_sigla,
                    e.nome_especialidade AS grade_nome,
                    c.grd_seq AS grd_seq,
                    c.numero AS numero_consulta,
                    c.dt_consulta AS dt_consulta,
                    c.ret_seq AS ret_seq,
                    COALESCE(r.descricao, '') AS retorno_descricao
                FROM agh.aac_consultas c
                JOIN agh.aac_grade_agendamen_consultas g ON c.grd_seq = g.seq
                JOIN agh.agh_especialidades e ON g.esp_seq = e.seq
                JOIN agh.aip_pacientes p ON c.pac_codigo = p.codigo
                LEFT JOIN agh.aac_retornos r ON c.ret_seq = r.seq
                WHERE c.ind_sit_consulta = 'M'
                  AND c.pac_codigo = ANY(:pacs_resgate)
                  AND p.prontuario IS NOT NULL
                  AND e.sigla = ANY(:siglas)
                ORDER BY p.prontuario, e.sigla, c.dt_consulta DESC
            """)
            res_resgate = await aghu_db.execute(
                sql_resgate,
                {"pacs_resgate": pacs_resgate, "siglas": siglas_principais},
            )
            rows_resgate = [dict(r) for r in res_resgate.mappings().all()]

        hoje_date = datetime.now().date()
        montado = _montar_listas_paineis_com_resgate(
            rows_janela=rows_principais,
            rows_resgate=rows_resgate,
            classif_por_pac_tab=classif_por_pac_tab,
            set_epo=set_epo,
            set_apa=set_apa,
            hoje_date=hoje_date,
            obs_vigente_tabs_por_pac=obs_vigente_tabs_por_pac,
        )
        tabela_1_1 = montado["tabela_1_1"]
        tabela_1_2 = montado["tabela_1_2"]
        tabela_2 = montado["tabela_2"]
        tabela_3_1 = montado["tabela_3_1"]
        tabela_3_2 = montado["tabela_3_2"]
        tabela_4 = montado["tabela_4"]
        classificacoes_superadas = montado["classificacoes_superadas"]
        realocados_fora_janela = montado["realocados_fora_janela"]

        # Limpeza automática de classificações/pendências que foram superadas por um novo evento no AGHU
        if classificacoes_superadas:
            for c_sup in classificacoes_superadas:
                if c_sup.requer_acao and not c_sup.acao_realizada:
                    cod_pront_sup = int(c_sup.prontuario) if str(c_sup.prontuario).strip().isdigit() else 0
                    stmt_pend = select(Solicitacao).where(
                        Solicitacao.origem_menu.in_(["Jornada Pré-operatória", "Navegação"]),
                        Solicitacao.codigo_paciente == cod_pront_sup,
                        Solicitacao.tipo == f"NAV_{c_sup.classificacao}",
                        Solicitacao.status == "PENDENTE",
                    )
                    res_pend = await db.execute(stmt_pend)
                    for s_pend in res_pend.scalars().all():
                        s_pend.status = "CONCLUIDO"
                await db.delete(c_sup)
            await db.commit()

    # Enriquecimento da Tabela 2 (Consulta EPO realizada) e da Tabela 4 (APA realizada)
    # com Exames Pré-Op (grupos_exames) e Consultas Pré-Op (grades_preop).
    # Regra temporal:
    # - Pacientes na janela: exames e consultas pré-op dentro de `janela_meses`.
    # - Pacientes resgatados fora da janela: mini-query dedicada a partir da consulta de referência (-90 dias) até hoje.
    if tabela_2 or tabela_4:
        itens_2_e_4 = tabela_2 + tabela_4
        pac_codigos_2_e_4_janela = list({item["pac_codigo"] for item in itens_2_e_4 if not item.get("fora_janela_aghu")})
        itens_2_e_4_fora = [item for item in itens_2_e_4 if item.get("fora_janela_aghu")]
        pac_codigos_2_e_4_fora = list({item["pac_codigo"] for item in itens_2_e_4_fora})
        hoje_date = datetime.now().date()

        dias_corte_fora_2_e_4 = meses * 31
        if itens_2_e_4_fora:
            dts_fora = []
            for it_f in itens_2_e_4_fora:
                dt_s = str(it_f.get("data_consulta") or "")[:10]
                if len(dt_s) == 10:
                    try:
                        dts_fora.append(datetime.strptime(dt_s, "%Y-%m-%d").date())
                    except ValueError:
                        pass
            if dts_fora:
                dias_corte_fora_2_e_4 = max(dias_corte_fora_2_e_4, (hoje_date - min(dts_fora)).days + 90)

        # 1) Todas as Consultas Pré-Operatórias agrupadas por (pac_codigo, grade_sigla)
        preop_por_pac: Dict[int, List[Dict[str, Any]]] = {}
        if siglas_preop:
            if pac_codigos_2_e_4_janela:
                sql_preop = text("""
                    SELECT
                        c.numero AS numero_consulta,
                        c.pac_codigo AS pac_codigo,
                        e.sigla AS grade_sigla,
                        e.nome_especialidade AS grade_nome,
                        c.grd_seq AS grd_seq,
                        c.dt_consulta AS dt_consulta,
                        c.ret_seq AS ret_seq,
                        COALESCE(r.descricao, '') AS retorno_descricao
                    FROM agh.aac_consultas c
                    JOIN agh.aac_grade_agendamen_consultas g ON c.grd_seq = g.seq
                    JOIN agh.agh_especialidades e ON g.esp_seq = e.seq
                    LEFT JOIN agh.aac_retornos r ON c.ret_seq = r.seq
                    WHERE c.ind_sit_consulta = 'M'
                      AND c.pac_codigo = ANY(:pac_codigos)
                      AND e.sigla = ANY(:siglas_preop)
                      AND c.dt_consulta >= CURRENT_DATE - (:meses * INTERVAL '1 month')
                    ORDER BY c.pac_codigo, e.sigla, c.dt_consulta ASC, c.numero ASC
                """)
                res_preop = await aghu_db.execute(
                    sql_preop,
                    {"pac_codigos": pac_codigos_2_e_4_janela, "siglas_preop": siglas_preop, "meses": meses},
                )
                preop_por_pac.update(
                    _agrupar_consultas_preop(
                        [dict(r) for r in res_preop.mappings().all()],
                        hoje_date=hoje_date,
                    )
                )

            if pac_codigos_2_e_4_fora:
                sql_preop_fora = text("""
                    SELECT
                        c.numero AS numero_consulta,
                        c.pac_codigo AS pac_codigo,
                        e.sigla AS grade_sigla,
                        e.nome_especialidade AS grade_nome,
                        c.grd_seq AS grd_seq,
                        c.dt_consulta AS dt_consulta,
                        c.ret_seq AS ret_seq,
                        COALESCE(r.descricao, '') AS retorno_descricao
                    FROM agh.aac_consultas c
                    JOIN agh.aac_grade_agendamen_consultas g ON c.grd_seq = g.seq
                    JOIN agh.agh_especialidades e ON g.esp_seq = e.seq
                    LEFT JOIN agh.aac_retornos r ON c.ret_seq = r.seq
                    WHERE c.ind_sit_consulta = 'M'
                      AND c.pac_codigo = ANY(:pac_codigos)
                      AND e.sigla = ANY(:siglas_preop)
                      AND c.dt_consulta >= CURRENT_DATE - (:dias * INTERVAL '1 day')
                    ORDER BY c.pac_codigo, e.sigla, c.dt_consulta ASC, c.numero ASC
                """)
                res_preop_fora = await aghu_db.execute(
                    sql_preop_fora,
                    {"pac_codigos": pac_codigos_2_e_4_fora, "siglas_preop": siglas_preop, "dias": dias_corte_fora_2_e_4},
                )
                preop_por_pac.update(
                    _agrupar_consultas_preop(
                        [dict(r) for r in res_preop_fora.mappings().all()],
                        hoje_date=hoje_date,
                    )
                )

        # 2) Todos os Exames Pré-Operatórios não cancelados agrupados por (pac_codigo, exame_sigla)
        sigla_para_grupo: Dict[str, Dict[str, str]] = {}
        padroes_texto_grupos: List[Dict[str, str]] = []

        for grp in cfg.get("grupos_exames", []):
            if not grp.get("ativo", True):
                continue
            g_id = str(grp.get("id") or grp.get("nome") or "").strip()
            g_nome = str(grp.get("nome") or g_id).strip()
            padrao = str(grp.get("incluir_padrao_texto") or "").strip().upper()
            if padrao:
                padroes_texto_grupos.append({"id": g_id, "nome": g_nome, "padrao": padrao})
            for ex in grp.get("exames", []):
                s_ex = str(ex.get("sigla") or "").strip().upper()
                if s_ex:
                    sigla_para_grupo[s_ex] = {"grupo_id": g_id, "grupo_nome": g_nome}

        # Se houver grupos por padrão textual (ex.: RESSONANCIA -> '%RESSON%'), resolve no catálogo ael_exames
        for pt in padroes_texto_grupos:
            sql_pt = text("""
                SELECT sigla
                FROM agh.ael_exames
                WHERE ind_situacao = 'A'
                  AND (UPPER(descricao) LIKE :pat OR UPPER(COALESCE(descricao_usual, '')) LIKE :pat)
            """)
            res_pt = await aghu_db.execute(sql_pt, {"pat": f"%{pt['padrao']}%"})
            for r_pt in res_pt.fetchall():
                s_pt = str(r_pt[0] or "").strip().upper()
                if s_pt and s_pt not in sigla_para_grupo:
                    sigla_para_grupo[s_pt] = {"grupo_id": pt["id"], "grupo_nome": pt["nome"]}

        exames_por_pac: Dict[int, List[Dict[str, Any]]] = {}
        todas_siglas_exames = list(sigla_para_grupo.keys())
        if todas_siglas_exames:
            if pac_codigos_2_e_4_janela:
                sql_exames = text("""
                    SELECT
                        ise.soe_seq AS soe_seq,
                        ise.seqp AS seqp,
                        atd.pac_codigo AS pac_codigo,
                        ise.ufe_ema_exa_sigla AS exame_sigla,
                        COALESCE(NULLIF(TRIM(exa.descricao_usual), ''), exa.descricao) AS exame_nome,
                        ise.sit_codigo AS sit_codigo,
                        COALESCE(sit.descricao, ise.sit_codigo) AS sit_descricao,
                        COALESCE(ise.dthr_programada, soe.criado_em) AS data_exame
                    FROM agh.ael_item_solicitacao_exames ise
                    JOIN agh.ael_solicitacao_exames soe ON ise.soe_seq = soe.seq
                    JOIN agh.agh_atendimentos atd ON soe.atd_seq = atd.seq
                    JOIN agh.ael_exames exa ON ise.ufe_ema_exa_sigla = exa.sigla
                    LEFT JOIN agh.ael_sit_item_solicitacoes sit ON ise.sit_codigo = sit.codigo
                    WHERE atd.pac_codigo = ANY(:pac_codigos)
                      AND ise.ufe_ema_exa_sigla = ANY(:siglas_exames)
                      AND ise.sit_codigo <> 'CA'
                      AND soe.criado_em >= CURRENT_DATE - (:meses * INTERVAL '1 month')
                    ORDER BY atd.pac_codigo, ise.ufe_ema_exa_sigla, COALESCE(ise.dthr_programada, soe.criado_em) ASC, ise.soe_seq ASC, ise.seqp ASC
                """)
                res_exames = await aghu_db.execute(
                    sql_exames,
                    {"pac_codigos": pac_codigos_2_e_4_janela, "siglas_exames": todas_siglas_exames, "meses": meses},
                )
                exames_por_pac.update(
                    _agrupar_exames_preop(
                        [dict(rx) for rx in res_exames.mappings().all()],
                        sigla_para_grupo=sigla_para_grupo,
                    )
                )

            if pac_codigos_2_e_4_fora:
                sql_exames_fora = text("""
                    SELECT
                        ise.soe_seq AS soe_seq,
                        ise.seqp AS seqp,
                        atd.pac_codigo AS pac_codigo,
                        ise.ufe_ema_exa_sigla AS exame_sigla,
                        COALESCE(NULLIF(TRIM(exa.descricao_usual), ''), exa.descricao) AS exame_nome,
                        ise.sit_codigo AS sit_codigo,
                        COALESCE(sit.descricao, ise.sit_codigo) AS sit_descricao,
                        COALESCE(ise.dthr_programada, soe.criado_em) AS data_exame
                    FROM agh.ael_item_solicitacao_exames ise
                    JOIN agh.ael_solicitacao_exames soe ON ise.soe_seq = soe.seq
                    JOIN agh.agh_atendimentos atd ON soe.atd_seq = atd.seq
                    JOIN agh.ael_exames exa ON ise.ufe_ema_exa_sigla = exa.sigla
                    LEFT JOIN agh.ael_sit_item_solicitacoes sit ON ise.sit_codigo = sit.codigo
                    WHERE atd.pac_codigo = ANY(:pac_codigos)
                      AND ise.ufe_ema_exa_sigla = ANY(:siglas_exames)
                      AND ise.sit_codigo <> 'CA'
                      AND soe.criado_em >= CURRENT_DATE - (:dias * INTERVAL '1 day')
                    ORDER BY atd.pac_codigo, ise.ufe_ema_exa_sigla, COALESCE(ise.dthr_programada, soe.criado_em) ASC, ise.soe_seq ASC, ise.seqp ASC
                """)
                res_exames_fora = await aghu_db.execute(
                    sql_exames_fora,
                    {"pac_codigos": pac_codigos_2_e_4_fora, "siglas_exames": todas_siglas_exames, "dias": dias_corte_fora_2_e_4},
                )
                exames_por_pac.update(
                    _agrupar_exames_preop(
                        [dict(rx) for rx in res_exames_fora.mappings().all()],
                        sigla_para_grupo=sigla_para_grupo,
                    )
                )

        for item in itens_2_e_4:
            pcod = item["pac_codigo"]
            ex_list = list(exames_por_pac.get(pcod, []))
            ex_list.sort(key=lambda x: (x["grupo_nome"], x["nome"]))
            pre_list = list(preop_por_pac.get(pcod, []))
            pre_list.sort(key=lambda x: x["sigla"])
            item["exames_solicitados"] = ex_list
            item["consultas_preop"] = pre_list

    # Enriquecimento da Tabela 4 (APA realizada) com Cirurgias registradas no AGHU no dia da APA ou após a APA (data >= dt_apa)
    if tabela_4:
        pac_codigos_4_janela = list({item["pac_codigo"] for item in tabela_4 if not item.get("fora_janela_aghu")})
        itens_4_fora = [item for item in tabela_4 if item.get("fora_janela_aghu")]
        pac_codigos_4_fora = list({item["pac_codigo"] for item in itens_4_fora})
        hoje_date_crg = datetime.now().date()
        cirurgias_raw_rows: List[Dict[str, Any]] = []

        if pac_codigos_4_janela:
            sql_cirurgias = text("""
                SELECT DISTINCT ON (c.seq)
                    c.seq AS crg_seq,
                    c.pac_codigo AS pac_codigo,
                    c.data AS data_cirurgia,
                    COALESCE(c.dthr_inicio_cirg, c.dthr_prev_inicio) AS dthr_cirurgia,
                    c.situacao AS situacao,
                    pci.seq AS pci_seq,
                    COALESCE(NULLIF(TRIM(pci.descricao), ''), 'Procedimento não informado') AS pci_descricao,
                    COALESCE(esp.sigla, '') AS esp_sigla,
                    COALESCE(esp.nome_especialidade, '') AS esp_nome
                FROM agh.mbc_cirurgias c
                LEFT JOIN agh.mbc_proc_esp_por_cirurgias ppc
                    ON ppc.crg_seq = c.seq AND ppc.situacao = 'A'
                LEFT JOIN agh.mbc_procedimento_cirurgicos pci
                    ON ppc.epr_pci_seq = pci.seq
                LEFT JOIN agh.agh_especialidades esp
                    ON COALESCE(ppc.epr_esp_seq, c.esp_seq) = esp.seq
                WHERE c.pac_codigo = ANY(:pac_codigos)
                  AND c.data >= CURRENT_DATE - (:meses * INTERVAL '1 month')
                ORDER BY
                    c.seq,
                    CASE ppc.ind_resp_proc WHEN 'DESC' THEN 1 WHEN 'NOTA' THEN 2 WHEN 'AGND' THEN 3 ELSE 4 END,
                    CASE ppc.ind_principal WHEN 'S' THEN 1 ELSE 2 END
            """)
            res_cirurgias = await aghu_db.execute(
                sql_cirurgias,
                {"pac_codigos": pac_codigos_4_janela, "meses": meses},
            )
            cirurgias_raw_rows.extend([dict(rc) for rc in res_cirurgias.mappings().all()])

        if pac_codigos_4_fora:
            dias_corte_crg_fora = meses * 31
            dts_apa_fora = []
            for it_f in itens_4_fora:
                dt_s = str(it_f.get("data_consulta") or "")[:10]
                if len(dt_s) == 10:
                    try:
                        dts_apa_fora.append(datetime.strptime(dt_s, "%Y-%m-%d").date())
                    except ValueError:
                        pass
            if dts_apa_fora:
                dias_corte_crg_fora = max(dias_corte_crg_fora, (hoje_date_crg - min(dts_apa_fora)).days + 7)
            sql_cirurgias_fora = text("""
                SELECT DISTINCT ON (c.seq)
                    c.seq AS crg_seq,
                    c.pac_codigo AS pac_codigo,
                    c.data AS data_cirurgia,
                    COALESCE(c.dthr_inicio_cirg, c.dthr_prev_inicio) AS dthr_cirurgia,
                    c.situacao AS situacao,
                    pci.seq AS pci_seq,
                    COALESCE(NULLIF(TRIM(pci.descricao), ''), 'Procedimento não informado') AS pci_descricao,
                    COALESCE(esp.sigla, '') AS esp_sigla,
                    COALESCE(esp.nome_especialidade, '') AS esp_nome
                FROM agh.mbc_cirurgias c
                LEFT JOIN agh.mbc_proc_esp_por_cirurgias ppc
                    ON ppc.crg_seq = c.seq AND ppc.situacao = 'A'
                LEFT JOIN agh.mbc_procedimento_cirurgicos pci
                    ON ppc.epr_pci_seq = pci.seq
                LEFT JOIN agh.agh_especialidades esp
                    ON COALESCE(ppc.epr_esp_seq, c.esp_seq) = esp.seq
                WHERE c.pac_codigo = ANY(:pac_codigos)
                  AND c.data >= CURRENT_DATE - (:dias * INTERVAL '1 day')
                ORDER BY
                    c.seq,
                    CASE ppc.ind_resp_proc WHEN 'DESC' THEN 1 WHEN 'NOTA' THEN 2 WHEN 'AGND' THEN 3 ELSE 4 END,
                    CASE ppc.ind_principal WHEN 'S' THEN 1 ELSE 2 END
            """)
            res_cirurgias_fora = await aghu_db.execute(
                sql_cirurgias_fora,
                {"pac_codigos": pac_codigos_4_fora, "dias": dias_corte_crg_fora},
            )
            cirurgias_raw_rows.extend([dict(rc) for rc in res_cirurgias_fora.mappings().all()])

        cirurgias_por_pac: Dict[int, List[Dict[str, Any]]] = {}
        for rc in cirurgias_raw_rows:
            dt_base = rc["data_cirurgia"]
            dthr_ref = rc["dthr_cirurgia"]
            if not dt_base:
                continue
            dt_date_str = dt_base.strftime("%Y-%m-%d")
            if dthr_ref and dthr_ref.strftime("%Y-%m-%d") == dt_date_str:
                dt_fmt = dthr_ref.strftime("%Y-%m-%d %H:%M")
            else:
                dt_fmt = dt_date_str
            st_c = _mapear_status_cirurgia(rc["situacao"], dt_base, hoje_date_crg)
            cirurgias_por_pac.setdefault(int(rc["pac_codigo"]), []).append({
                "crg_seq": int(rc["crg_seq"]),
                "data": dt_fmt,
                "data_iso": dt_date_str,
                "procedimento_id": int(rc["pci_seq"]) if rc["pci_seq"] is not None else None,
                "procedimento_nome": rc["pci_descricao"] or "Procedimento não informado",
                "especialidade_sigla": (rc["esp_sigla"] or "").strip(),
                "especialidade_nome": (rc["esp_nome"] or "").strip(),
                "situacao_codigo": st_c["codigo"],
                "status": st_c["label"],
                "cor": st_c["cor"],
            })

        for item in tabela_4:
            pcod = item["pac_codigo"]
            dt_apa_date = (item.get("data_consulta") or "")[:10]
            crg_raw = [
                c_item for c_item in cirurgias_por_pac.get(pcod, [])
                if not dt_apa_date or c_item["data_iso"] >= dt_apa_date
            ]
            item["cirurgias_pos_apa"] = _agrupar_cirurgias_pos_apa(crg_raw)

    # Ordenações especificadas para cada tabela:
    # Todas as 6 tabelas (1.1, 1.2, 2, 3.1, 3.2 e 4): da data mais antiga para a mais recente (ASC)
    tabela_1_1.sort(key=lambda x: (x["data_consulta"] or "9999-99-99", x["nome_paciente"]))
    tabela_1_2.sort(key=lambda x: (x["data_consulta"] or "9999-99-99", x["nome_paciente"]))
    tabela_2.sort(key=lambda x: (x["data_consulta"] or "9999-99-99", x["nome_paciente"]))
    tabela_3_1.sort(key=lambda x: (x["data_consulta"] or "9999-99-99", x["nome_paciente"]))
    tabela_3_2.sort(key=lambda x: (x["data_consulta"] or "9999-99-99", x["nome_paciente"]))
    tabela_4.sort(key=lambda x: (x["data_consulta"] or "9999-99-99", x["nome_paciente"]))

    # Sincroniza em lote transições AGHU + encerramento automático de observações vigentes ao mudar de painel
    await _sincronizar_estados_e_observacoes(
        db,
        {
            "T1_1": tabela_1_1,
            "T1_2": tabela_1_2,
            "T2": tabela_2,
            "T3_1": tabela_3_1,
            "T3_2": tabela_3_2,
            "T4": tabela_4,
        },
        realocados_fora_janela=realocados_fora_janela,
    )

    payload_out = {
        "atualizado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "janela_meses": meses,
        "config": cfg,
        "tabela_1_1_epo_agendada": tabela_1_1,
        "tabela_1_2_epo_nao_realizada": tabela_1_2,
        "tabela_2_epo_realizada": tabela_2,
        "tabela_3_1_apa_agendada": tabela_3_1,
        "tabela_3_2_apa_nao_realizada": tabela_3_2,
        "tabela_4_apa_realizada": tabela_4,
    }
    _NAVEGACAO_PAINEIS_CACHE[meses] = payload_out
    _NAVEGACAO_CACHE_TS[meses] = now_mono
    return payload_out
