import copy
import html as html_lib
import json
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth.auth import auth_handler
from ..helpers.historico_helper import registrar_evento_historico
from ..helpers.string_helper import aplicar_nome_social_dict
from ..models.navegacao_config import NavegacaoConfig
from ..models.outra_solicitacao import OutraSolicitacao
from ..resources.database import get_aghu_db_session, get_app_db_session

router = APIRouter(
    prefix="/api/outras-solicitacoes",
    tags=["OutrasSolicitacoes"],
    dependencies=[Depends(auth_handler.decode_token)],
)

CATEGORIAS_VALIDAS = {
    "URGENCIA": "Urgência",
    "INTERNADO": "Internado",
    "SUBSTITUICAO_LEC": "Substituição LEC",
}

TIPOS_SUBSTITUTO_VALIDOS = {
    "LEC": "Paciente da LEC (Aviso Cirúrgico no Sistema LEC)",
    "URGENCIA": "Paciente em Solicitação de Urgência",
    "INTERNADO": "Paciente em Solicitação de Internado",
}

TIPO_HISTORICO_POR_CATEGORIA_ACAO = {
    ("URGENCIA", "INCLUSAO"): "OUTRAS_INCLUSAO_URGENCIA",
    ("URGENCIA", "EXCLUSAO"): "OUTRAS_EXCLUSAO_URGENCIA",
    ("INTERNADO", "INCLUSAO"): "OUTRAS_INCLUSAO_INTERNADO",
    ("INTERNADO", "EXCLUSAO"): "OUTRAS_EXCLUSAO_INTERNADO",
    ("SUBSTITUICAO_LEC", "SUBSTITUICAO"): "OUTRAS_SUBSTITUICAO_LEC",
    ("SUBSTITUICAO_LEC", "EXCLUSAO"): "OUTRAS_EXCLUSAO_SUBSTITUICAO_LEC",
}


AGHU_AGENDA_SCHEMA_CONFIG_ID = "aghu_agenda_form_schema"

DEFAULT_AGHU_AGENDA_SCHEMA: Dict[str, Any] = {
    "versao_referencia": "AGHUx 10.65.150 (/blococirurgico/agendaProcedimentos.xhtml)",
    "campos": {
        "unidadeCirurgica": {
            "label": "Unidade Cirúrgica",
            "obrigatorio": True,
            "tooltip": "Informe a unidade funcional.",
        },
        "especialidade": {
            "label": "Especialidade",
            "obrigatorio": True,
            "tooltip": "Informe a especialidade da cirurgia.",
        },
        "dataAgendamento": {
            "label": "Data Cirurgia",
            "obrigatorio": True,
            "tooltip": "Digite a data do agendamento.",
        },
        "horaControle": {
            "label": "Hora Início",
            "obrigatorio": True,
            "tooltip": "Digite a hora de Início.",
        },
        "tempoPrevisto": {
            "label": "Tempo Previsto",
            "obrigatorio": True,
            "tooltip": "Digite o tempo previsto.",
        },
        "salaCirurgica": {
            "label": "Sala Cirúrgica",
            "obrigatorio": False,
            "tooltip": "",
        },
        "projeto": {
            "label": "Projeto de Pesquisa",
            "obrigatorio": False,
            "tooltip": "",
        },
        "codigoConvenio": {
            "label": "Código do Convênio",
            "obrigatorio": False,
            "tooltip": "Digite o código do convênio do paciente.",
        },
        "inputCodigoPlano": {
            "label": "Código do Plano",
            "obrigatorio": False,
            "tooltip": "Informe o convênio e plano.",
        },
        "planoConvenio": {
            "label": "Convênio/Plano",
            "obrigatorio": True,
            "tooltip": "Selecione o convênio ou plano de saúde do paciente.",
        },
        "origemPaciente": {
            "label": "Origem Paciente",
            "obrigatorio": True,
            "tooltip": "Origem do paciente que possui cirurgia.",
        },
        "caraterAtendimentoItens": {
            "label": "Caráter de Atendimento",
            "obrigatorio": True,
            "tooltip": "Informe o Caráter de Atendimento do agendamento da cirurgia.",
        },
        "opcaoMutirao": {
            "label": "Mutirão",
            "obrigatorio": False,
            "tooltip": "",
        },
        "numeroAgenda": {
            "label": "Agenda",
            "obrigatorio": False,
            "tooltip": "",
        },
        "leitoPac": {
            "label": "Leito",
            "obrigatorio": False,
            "tooltip": "Informe o código do leito.",
        },
        "pesqPaciente": {
            "label": "Prontuário",
            "obrigatorio": True,
            "tooltip": "Pesquisa de Paciente: Utilize um dos campos 'Código' ou 'Prontuário' e tecle TAB para executar a pesquisa.",
        },
        "sbEspecialidadeProcedimento": {
            "label": "Especialidade",
            "obrigatorio": False,
            "tooltip": "Informe a especialidade do procedimento cirúrgico.",
        },
        "sbProcedimento": {
            "label": "Procedimento Cirúrgico",
            "obrigatorio": False,
            "tooltip": "",
        },
        "indPrincipal": {
            "label": "Principal",
            "obrigatorio": False,
            "tooltip": "",
        },
        "inputIdLateralidade": {
            "label": "Lado",
            "obrigatorio": False,
            "tooltip": "Lado da realização do procedimento cirúrgico.",
        },
        "cidProcedCirurgico": {
            "label": "CID",
            "obrigatorio": False,
            "tooltip": "",
        },
        "sbProfissional": {
            "label": "Profissional",
            "obrigatorio": False,
            "tooltip": "",
        },
        "sbAnestesia": {
            "label": "Anestesia",
            "obrigatorio": False,
            "tooltip": "Informe a anestesia que será utilizada na cirurgia.",
        },
        "qtdeOcurrProc": {
            "label": "Quantidade",
            "obrigatorio": True,
            "tooltip": "Informe a quantidade de ocorrências do procedimento dentro da mesma cirurgia (Múltiplos)",
        },
    },
    "opcoes_fixas": {
        "origem_paciente": [
            {"codigo": "A", "label": "Ambulatório"},
            {"codigo": "I", "label": "Internação"},
        ],
        "carater_atendimento": [
            {"codigo": "ELT", "label": "Eletiva"},
            {"codigo": "URG", "label": "Urgência"},
            {"codigo": "EMG", "label": "Emergência"},
        ],
        "lado": [
            {"codigo": "D", "label": "Direito"},
            {"codigo": "E", "label": "Esquerdo"},
            {"codigo": "B", "label": "Bilateral"},
            {"codigo": "N", "label": "Não se aplica"},
        ],
    },
}

MAPA_CONTAMINACAO_AGHU = {
    "L": "Limpa",
    "P": "Potencialmente Contaminada",
    "C": "Contaminada",
    "I": "Infectada",
}

MAPA_REGIME_SUS_AGHU = {
    "A": "Ambulatório",
    "I": "Internação",
    "H": "Hospital-Dia",
    "9": "Internação até 72h",
}

MAPA_FUNCAO_PROF_AGHU = {
    "MPF": "Médico Professor",
    "MCO": "Médico Contratado",
    "MRE": "Médico Residente",
    "MAX": "Médico Auxiliar",
    "ANP": "Anestesista Professor",
    "ANC": "Anestesista Contratado",
    "ANR": "Anestesista Residente",
    "ENF": "Enfermeiro",
    "TEF": "Técnico de Enfermagem",
    "CIR": "Circulante",
    "INS": "Instrumentador",
    "OPF": "Odontólogo Professor",
    "ORE": "Odontólogo Residente",
}


def _is_usuario_admin(user_info: dict) -> bool:
    from .perfil import get_current_user_role

    role = get_current_user_role(user_info)
    groups = user_info.get("groups") or []
    username = str(user_info.get("username") or user_info.get("sub") or "").strip()
    return role == "ADMIN" or "GLO-SEC-HCPE-SETISD" in groups or username.lower() == "admin"


def _verificar_somente_admin(user_info: dict) -> None:
    if not _is_usuario_admin(user_info):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas usuários com perfil ADMIN podem fazer o upload e atualização do código-fonte do formulário do AGHU.",
        )


def _pode_acessar_outras_solicitacoes(user_info: dict) -> bool:
    from .perfil import get_current_user_role

    role = get_current_user_role(user_info)
    groups = user_info.get("groups") or []
    return _is_usuario_admin(user_info) or role == "GESTAO_LEC" or "GESTAO_LEC" in groups


def _obter_perfil_executor_padrao(user_info: dict, informado: Optional[str]) -> str:
    txt = (informado or "").strip()
    if txt:
        return txt
    from .perfil import get_current_user_role

    role = get_current_user_role(user_info)
    if role == "GESTAO_LEC":
        return "Gestão LEC"
    return "Administrador"


def _verificar_permissao_outras_solicitacoes(user_info: dict) -> None:
    """
    Controle de acesso do menu 'Outras Solicitações':
    Disponível para os perfis ADMIN e GESTAO_LEC.
    """
    if not _pode_acessar_outras_solicitacoes(user_info):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="O menu Outras Solicitações está disponível apenas para os perfis ADMIN e Gestão LEC.",
        )


def _formatar_tempo_minimo_aghu(valor: Any) -> Dict[str, Any]:
    """Converte o inteiro HHMM do AGHU (ex.: 203 -> 02:03 / 123 min) para exibição e validação."""
    if valor is None:
        return {"hhmm": "", "minutos": 0}
    try:
        num = int(valor)
    except Exception:
        return {"hhmm": "", "minutos": 0}
    if num <= 0:
        return {"hhmm": "", "minutos": 0}
    horas = num // 100
    minutos = num % 100
    return {"hhmm": f"{horas:02d}:{minutos:02d}", "minutos": horas * 60 + minutos}


def _normalizar_opcoes_select_aghu(grupo: str, labels: List[str]) -> List[Dict[str, str]]:
    """Mapeia os rótulos extraídos de <select> do AGHU para códigos padronizados preservando rótulos novos."""
    mapa_label_para_cod = {
        "origem_paciente": {"ambulatório": "A", "ambulatorio": "A", "internação": "I", "internacao": "I"},
        "carater_atendimento": {
            "eletiva": "ELT",
            "urgência": "URG",
            "urgencia": "URG",
            "emergência": "EMG",
            "emergencia": "EMG",
        },
        "lado": {
            "direito": "D",
            "esquerdo": "E",
            "bilateral": "B",
            "não se aplica": "N",
            "nao se aplica": "N",
        },
    }.get(grupo, {})
    out: List[Dict[str, str]] = []
    for lbl in labels:
        limpo = lbl.strip()
        if not limpo or limpo.lower() == "selecione":
            continue
        cod = mapa_label_para_cod.get(limpo.lower()) or re.sub(r"[^A-Z0-9]+", "_", limpo.upper()).strip("_")[:12]
        if not any(item["codigo"] == cod for item in out):
            out.append({"codigo": cod, "label": limpo})
    return out


def _extrair_schema_de_html_aghu(raw_html: str) -> Dict[str, Any]:
    """
    Faz o parsing do código-fonte da tela /blococirurgico/agendaProcedimentos.xhtml
    (suportando tanto HTML bruto quanto página salva via 'Exibir código-fonte do frame' do Chrome).
    """
    if not raw_html or not raw_html.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O arquivo HTML enviado está vazio.",
        )

    # Desembrulha view-source do Chrome (<td class="line-content">...</td>), se presente
    lines_html = re.findall(r'<td class="line-content">(.*?)</td>', raw_html, re.DOTALL)
    if lines_html:
        decoded_lines = [html_lib.unescape(re.sub(r"<[^>]+>", "", lh)) for lh in lines_html]
        conteudo = "\n".join(decoded_lines)
    else:
        conteudo = raw_html

    # Verifica se o usuário enviou por engano a casca externa (casca.xhtml)
    if "i_frame_agendar_cirurgias" in conteudo and "formPrincipal" not in conteudo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "O arquivo enviado corresponde à casca externa do AGHU (casca.xhtml), e não ao formulário interno. "
                "Clique com o botão direito DENTRO do formulário (ao lado de 'Caráter de Atendimento') → "
                "'Exibir código-fonte do frame' → Ctrl+S para salvar o arquivo correto."
            ),
        )

    if "formPrincipal" not in conteudo and "caraterAtendimentoItens" not in conteudo and "unidadeCirurgica" not in conteudo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Não foi possível reconhecer a página 'Agendar Cirurgias / PDT Eletivas e Não Previstas' "
                "(agendaProcedimentos.xhtml) no arquivo HTML enviado."
            ),
        )

    campos_extraidos: Dict[str, Dict[str, Any]] = {}
    opcoes_fixas: Dict[str, List[Dict[str, str]]] = copy.deepcopy(DEFAULT_AGHU_AGENDA_SCHEMA["opcoes_fixas"])

    blocos = re.split(r'(?=<div\s+id="[^"]+"\s+class="aghu-boxinput")', conteudo)
    for b in blocos:
        m_id = re.match(r'<div\s+id="([^"]+)"\s+class="aghu-boxinput"', b)
        if not m_id:
            continue
        box_id = m_id.group(1).strip()
        # Ignora campos duplicados exclusivos do modal auxiliar de lado (idLateralidade2)
        if box_id == "idLateralidade2":
            continue

        b_no_script = re.sub(r"<script[^>]*>.*?</script>", "", b, flags=re.DOTALL)
        labels = [
            re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", "", x))).strip()
            for x in re.findall(r"<label[^>]*>(.*?)</label>", b_no_script, re.DOTALL)
        ]
        labels = [lb for lb in labels if lb and lb != "\xa0"]
        label_principal = labels[0] if labels else box_id

        obrigatorio = "aghu-asterisco" in b_no_script

        tips = [
            re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", "", x))).strip()
            for x in re.findall(r'<div[^>]*class="[^"]*ui-tooltip[^"]*"[^>]*>(.*?)</div>', b_no_script, re.DOTALL)
        ]
        tips = [t for t in tips if t and t != "Este campo deve ser preenchido"]
        tooltip_txt = tips[0] if tips else ""

        campos_extraidos[box_id] = {
            "label": label_principal,
            "obrigatorio": obrigatorio,
            "tooltip": tooltip_txt,
        }

        if box_id in ("origemPaciente", "caraterAtendimentoItens", "inputIdLateralidade"):
            m_sel = re.search(r"<select[^>]*>(.*?)</select>", b_no_script, re.DOTALL)
            if m_sel:
                opts_raw = [
                    re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", "", o))).strip()
                    for o in re.findall(r"<option[^>]*>(.*?)</option>", m_sel.group(1), re.DOTALL)
                ]
                grupo = (
                    "origem_paciente"
                    if box_id == "origemPaciente"
                    else ("carater_atendimento" if box_id == "caraterAtendimentoItens" else "lado")
                )
                norm_opts = _normalizar_opcoes_select_aghu(grupo, opts_raw)
                if norm_opts:
                    opcoes_fixas[grupo] = norm_opts

    if not campos_extraidos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nenhum campo do formulário do AGHU (aghu-boxinput) foi encontrado no HTML enviado.",
        )

    return {
        "versao_referencia": "Sincronizado via código-fonte HTML do AGHU",
        "campos": campos_extraidos,
        "opcoes_fixas": opcoes_fixas,
    }


def _comparar_schemas_aghu(atual: Dict[str, Any], novo: Dict[str, Any]) -> Dict[str, Any]:
    campos_atuais = atual.get("campos") or {}
    campos_novos_map = novo.get("campos") or {}

    obrigatoriedades_alteradas: List[Dict[str, Any]] = []
    tooltips_alterados: List[Dict[str, Any]] = []
    campos_novos: List[Dict[str, Any]] = []
    campos_removidos: List[Dict[str, Any]] = []

    for cid, c_novo in campos_novos_map.items():
        if cid not in campos_atuais:
            campos_novos.append({
                "campo_id": cid,
                "label": c_novo.get("label") or cid,
                "obrigatorio": bool(c_novo.get("obrigatorio")),
                "tooltip": c_novo.get("tooltip") or "",
            })
        else:
            c_old = campos_atuais[cid]
            if bool(c_old.get("obrigatorio")) != bool(c_novo.get("obrigatorio")):
                obrigatoriedades_alteradas.append({
                    "campo_id": cid,
                    "label": c_novo.get("label") or c_old.get("label") or cid,
                    "antes": bool(c_old.get("obrigatorio")),
                    "depois": bool(c_novo.get("obrigatorio")),
                })
            t_old = (c_old.get("tooltip") or "").strip()
            t_new = (c_novo.get("tooltip") or "").strip()
            if t_old != t_new:
                tooltips_alterados.append({
                    "campo_id": cid,
                    "label": c_novo.get("label") or c_old.get("label") or cid,
                    "antes": t_old,
                    "depois": t_new,
                })

    for cid, c_old in campos_atuais.items():
        if cid not in campos_novos_map:
            campos_removidos.append({
                "campo_id": cid,
                "label": c_old.get("label") or cid,
            })

    opcoes_fixas_alteradas: List[Dict[str, Any]] = []
    op_old = atual.get("opcoes_fixas") or {}
    op_new = novo.get("opcoes_fixas") or {}
    for grp in ("origem_paciente", "carater_atendimento", "lado"):
        lbls_old = [x.get("label") for x in op_old.get(grp, [])]
        lbls_new = [x.get("label") for x in op_new.get(grp, [])]
        if lbls_old != lbls_new:
            opcoes_fixas_alteradas.append({
                "grupo": grp,
                "antes": lbls_old,
                "depois": lbls_new,
            })

    total_aplicaveis = len(obrigatoriedades_alteradas) + len(tooltips_alterados) + len(opcoes_fixas_alteradas)
    total_estruturais = len(campos_novos) + len(campos_removidos)
    return {
        "obrigatoriedades_alteradas": obrigatoriedades_alteradas,
        "tooltips_alterados": tooltips_alterados,
        "opcoes_fixas_alteradas": opcoes_fixas_alteradas,
        "campos_novos": campos_novos,
        "campos_removidos": campos_removidos,
        "total_diferencas_aplicaveis": total_aplicaveis,
        "total_diferencas_estruturais": total_estruturais,
        "sem_diferencas": (total_aplicaveis == 0 and total_estruturais == 0),
    }


def _enriquecer_schema_para_resposta(schema_raw: Dict[str, Any], atualizado_em: Optional[str], usuario: Optional[str], usando_padrao: bool) -> Dict[str, Any]:
    campos = schema_raw.get("campos") or {}
    tooltips_aghu = {k: (v.get("tooltip") or "") for k, v in campos.items()}
    obrigatorios_aghu = {k: bool(v.get("obrigatorio")) for k, v in campos.items()}
    return {
        "versao_referencia": schema_raw.get("versao_referencia") or DEFAULT_AGHU_AGENDA_SCHEMA["versao_referencia"],
        "campos": campos,
        "tooltips_aghu": tooltips_aghu,
        "obrigatorios_aghu": obrigatorios_aghu,
        "opcoes_fixas": schema_raw.get("opcoes_fixas") or DEFAULT_AGHU_AGENDA_SCHEMA["opcoes_fixas"],
        "atualizado_em": atualizado_em or "",
        "usuario_atualizacao": usuario or "",
        "usando_padrao": usando_padrao,
    }


async def _obter_schema_formulario_ativo(db: AsyncSession) -> Dict[str, Any]:
    res = await db.execute(select(NavegacaoConfig).where(NavegacaoConfig.id == AGHU_AGENDA_SCHEMA_CONFIG_ID))
    row = res.scalar_one_or_none()
    if row and row.config_json:
        try:
            parsed = json.loads(row.config_json)
            if isinstance(parsed, dict) and parsed.get("campos"):
                # Garante que todos os campos padrão existam como fallback
                merged = copy.deepcopy(DEFAULT_AGHU_AGENDA_SCHEMA)
                for k, v in (parsed.get("campos") or {}).items():
                    merged["campos"][k] = v
                if parsed.get("opcoes_fixas"):
                    merged["opcoes_fixas"] = parsed["opcoes_fixas"]
                if parsed.get("versao_referencia"):
                    merged["versao_referencia"] = parsed["versao_referencia"]
                return _enriquecer_schema_para_resposta(merged, row.data_atualizacao, row.usuario_atualizacao, False)
        except Exception:
            pass
    return _enriquecer_schema_para_resposta(copy.deepcopy(DEFAULT_AGHU_AGENDA_SCHEMA), None, None, True)


def _mapear_status_cirurgia_aghu(situacao: Optional[str]) -> Dict[str, str]:
    cod = (situacao or "").strip().upper()
    mapa = {
        "AGND": {"codigo": "AGND", "label": "Agendada"},
        "PREP": {"codigo": "PREP", "label": "Em Preparo"},
        "CHAM": {"codigo": "CHAM", "label": "Chamada"},
        "TRAN": {"codigo": "TRAN", "label": "Em Transoperatório"},
        "RZDA": {"codigo": "RZDA", "label": "Realizada"},
        "CANC": {"codigo": "CANC", "label": "Cancelada"},
    }
    return mapa.get(cod, {"codigo": cod or "OUTRO", "label": cod or "Não informado"})


def _parse_dados_json(raw: Optional[str]) -> Dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def _serializar_outra_solicitacao(
    obj: OutraSolicitacao,
    exclusoes_por_origem: Optional[Dict[str, List[OutraSolicitacao]]] = None,
) -> Dict[str, Any]:
    excs = (exclusoes_por_origem or {}).get(obj.id, [])
    tem_exc_pendente = any(e.status == "PENDENTE" for e in excs)
    tem_exc_aprovada = any(e.status == "APROVADA" for e in excs)
    pode_solicitar_exclusao = (
        obj.acao != "EXCLUSAO"
        and obj.status == "APROVADA"
        and not tem_exc_pendente
        and not tem_exc_aprovada
    )
    dados_parsed = _parse_dados_json(obj.dados_json)
    if obj.categoria == "SUBSTITUICAO_LEC" and "tipo_substituto" not in dados_parsed:
        dados_parsed["tipo_substituto"] = "LEC"
    return {
        "id": obj.id,
        "categoria": obj.categoria,
        "categoria_label": CATEGORIAS_VALIDAS.get(obj.categoria, obj.categoria),
        "acao": obj.acao,
        "status": obj.status,
        "prontuario": obj.prontuario,
        "nome_paciente": obj.nome_paciente,
        "especialidade": obj.especialidade or "",
        "procedimento": obj.procedimento or "",
        "solicitacao_origem_id": obj.solicitacao_origem_id,
        "usuario_solicitante": obj.usuario_solicitante or "",
        "perfil_solicitante": obj.perfil_solicitante or "",
        "data_criacao": obj.data_criacao,
        "data_atualizacao": obj.data_atualizacao,
        "usuario_resposta": obj.usuario_resposta or "",
        "perfil_resposta": obj.perfil_resposta or "",
        "data_resposta": obj.data_resposta,
        "justificativa_resposta": obj.justificativa_resposta or "",
        "dados": dados_parsed,
        "tem_exclusao_pendente": tem_exc_pendente,
        "tem_exclusao_aprovada": tem_exc_aprovada,
        "pode_solicitar_exclusao": pode_solicitar_exclusao,
    }


def _validar_e_normalizar_substituicao_lec(
    dados_dict: Dict[str, Any],
    dados_anteriores: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Valida e normaliza os campos de Substituição LEC para as 3 origens do paciente substituto:
    - LEC (padrão retrocompatível): exige aviso_cirurgico_confirmado=True
    - URGENCIA / INTERNADO: exige ciencia_solicitacao_complementar=True
    """
    justif_sub = str(dados_dict.get("observacoes") or "").strip()
    if not justif_sub:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A justificativa da substituição é obrigatória.",
        )

    tipo_sub = str(dados_dict.get("tipo_substituto") or "LEC").strip().upper()
    if tipo_sub not in TIPOS_SUBSTITUTO_VALIDOS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Origem do paciente substituto inválida. Utilize LEC, URGENCIA ou INTERNADO.",
        )

    dados_dict["tipo_substituto"] = tipo_sub
    dados_dict["observacoes"] = justif_sub

    if tipo_sub == "LEC":
        if not bool(dados_dict.get("aviso_cirurgico_confirmado")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Confirme que o paciente substituto da LEC já possui o Aviso Cirúrgico realizado no Sistema LEC.",
            )
        dados_dict["aviso_cirurgico_confirmado"] = True
        dados_dict["ciencia_solicitacao_complementar"] = False
        dados_dict.pop("solicitacao_complementar_id", None)
        dados_dict.pop("solicitacao_complementar_categoria", None)
    else:
        alvo_lbl = "Urgência" if tipo_sub == "URGENCIA" else "Internado"
        sol_comp_id = str(dados_dict.get("solicitacao_complementar_id") or "").strip()
        if sol_comp_id:
            # Vinculação direta a solicitação de Urgência/Internado pré-existente dispensa ciência de preenchimento futuro
            dados_dict["aviso_cirurgico_confirmado"] = False
            dados_dict["ciencia_solicitacao_complementar"] = False
            dados_dict["solicitacao_complementar_id"] = sol_comp_id
            dados_dict["solicitacao_complementar_categoria"] = tipo_sub
        else:
            if not bool(dados_dict.get("ciencia_solicitacao_complementar")):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"É obrigatório registrar ciência de que ainda será necessário preencher a Solicitação de {alvo_lbl} além de concluir a Substituição LEC.",
                )
            dados_dict["aviso_cirurgico_confirmado"] = False
            dados_dict["ciencia_solicitacao_complementar"] = True

            # Preserva eventual vínculo complementar existente apenas se o campo não foi explicitamente limpo
            ant = dados_anteriores or {}
            if "solicitacao_complementar_id" not in dados_dict and ant.get("solicitacao_complementar_id") and ant.get("solicitacao_complementar_categoria") == tipo_sub:
                dados_dict["solicitacao_complementar_id"] = ant["solicitacao_complementar_id"]
                dados_dict["solicitacao_complementar_categoria"] = ant["solicitacao_complementar_categoria"]
            else:
                dados_dict.pop("solicitacao_complementar_id", None)
                dados_dict.pop("solicitacao_complementar_categoria", None)
                dados_dict.pop("solicitacao_complementar_preexistente", None)

    return dados_dict


async def _validar_solicitacao_complementar_preexistente(
    db: AsyncSession,
    comp_id: str,
    categoria_esperada: str,
    substituto_prontuario: str,
) -> OutraSolicitacao:
    """Valida que uma solicitação de Urgência/Internado pré-existente pode ser vinculada à Substituição LEC."""
    alvo_lbl = "Urgência" if categoria_esperada == "URGENCIA" else "Internado"
    res = await db.execute(
        select(OutraSolicitacao).where(
            OutraSolicitacao.id == comp_id,
            OutraSolicitacao.categoria == categoria_esperada,
            OutraSolicitacao.acao == "INCLUSAO",
            OutraSolicitacao.status.in_(["PENDENTE", "APROVADA"]),
        )
    )
    comp_obj = res.scalar_one_or_none()
    if not comp_obj:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A solicitação de {alvo_lbl} #{comp_id} não foi encontrada ou não está pendente/aprovada para vínculo.",
        )

    # Verifica se já sofreu exclusão aprovada
    res_exc = await db.execute(
        select(OutraSolicitacao.id).where(
            OutraSolicitacao.solicitacao_origem_id == comp_obj.id,
            OutraSolicitacao.acao == "EXCLUSAO",
            OutraSolicitacao.status == "APROVADA",
        )
    )
    if res_exc.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A solicitação de {alvo_lbl} #{comp_id} já foi excluída após aprovação e não pode ser vinculada.",
        )

    pront_sub_limpo = "".join(ch for ch in str(substituto_prontuario or "") if ch.isdigit()) or str(substituto_prontuario or "").strip()
    pront_comp_limpo = "".join(ch for ch in str(comp_obj.prontuario or "") if ch.isdigit()) or str(comp_obj.prontuario or "").strip()
    if pront_sub_limpo and pront_comp_limpo and pront_sub_limpo != pront_comp_limpo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A solicitação de {alvo_lbl} #{comp_id} pertence ao prontuário #{pront_comp_limpo}, diferente do paciente substituto informado (#{pront_sub_limpo}).",
        )

    return comp_obj


class OutraSolicitacaoCreatePayload(BaseModel):
    categoria: str  # URGENCIA | INTERNADO | SUBSTITUICAO_LEC
    prontuario: str
    nome_paciente: str
    especialidade: Optional[str] = ""
    procedimento: Optional[str] = ""
    perfil_executor: Optional[str] = ""
    dados: Dict[str, Any] = {}


class OutraSolicitacaoUpdatePayload(BaseModel):
    prontuario: Optional[str] = None
    nome_paciente: Optional[str] = None
    especialidade: Optional[str] = None
    procedimento: Optional[str] = None
    perfil_executor: Optional[str] = ""
    dados: Optional[Dict[str, Any]] = None


class OutraSolicitacaoResponderPayload(BaseModel):
    decisao: str  # APROVAR | REJEITAR
    justificativa: Optional[str] = ""
    perfil_executor: Optional[str] = ""


class OutraSolicitacaoExclusaoPayload(BaseModel):
    justificativa: Optional[str] = ""
    perfil_executor: Optional[str] = ""


class AghuHtmlAnalisePayload(BaseModel):
    html_content: str
    filename: Optional[str] = ""


class AghuSchemaAplicarPayload(BaseModel):
    schema_extraido: Dict[str, Any]


def _validar_e_enriquecer_inclusao_aghu(
    cat: str,
    dados: Dict[str, Any],
    schema_ativo: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Valida payload estruturado (schema_versao == 2) de Urgência ou Internado
    respeitando as regras de Caráter de Atendimento e a obrigatoriedade ativa do AGHU.
    Retorna resumo derivado (especialidade, procedimento) para as colunas de topo.
    """
    if not isinstance(dados, dict) or dados.get("schema_versao") != 2:
        return {}

    obrig = schema_ativo.get("obrigatorios_aghu") or {}
    cir = dados.get("cirurgia") if isinstance(dados.get("cirurgia"), dict) else {}
    pac = dados.get("paciente") if isinstance(dados.get("paciente"), dict) else {}
    procs = dados.get("procedimentos") if isinstance(dados.get("procedimentos"), list) else []
    profs = dados.get("profissionais") if isinstance(dados.get("profissionais"), list) else []
    sols = dados.get("solicitacoes_especiais") if isinstance(dados.get("solicitacoes_especiais"), list) else []

    carater = str(cir.get("carater_atendimento") or "").strip().upper()
    if cat == "URGENCIA":
        if carater not in ("URG", "EMG"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Em Solicitações de Urgência, o Caráter de Atendimento deve ser 'Urgência' ou 'Emergência'.",
            )
        cir["mutirao"] = None
    elif cat == "INTERNADO":
        if carater != "ELT":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Em Solicitações de Internado, o Caráter de Atendimento deve ser 'Eletiva'.",
            )

    if obrig.get("unidadeCirurgica", True) and not cir.get("unidade_cirurgica_seq"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Unidade Cirúrgica' deve ser preenchido.")
    if obrig.get("especialidade", True) and not cir.get("especialidade_seq"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Especialidade' da cirurgia deve ser preenchido.")
    if obrig.get("dataAgendamento", True) and not str(cir.get("data_cirurgia") or "").strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Data Cirurgia' deve ser preenchido.")
    if obrig.get("horaControle", True) and not str(cir.get("hora_inicio") or "").strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Hora Início' deve ser preenchido.")
    if obrig.get("tempoPrevisto", True) and not str(cir.get("tempo_previsto") or "").strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Tempo Previsto' deve ser preenchido.")
    if obrig.get("planoConvenio", True) and (cir.get("convenio_codigo") is None or cir.get("plano_seq") is None):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Convênio/Plano' deve ser preenchido.")
    if obrig.get("origemPaciente", True) and str(cir.get("origem_paciente") or "").strip().upper() not in ("A", "I"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Origem Paciente' deve ser preenchido (Ambulatório ou Internação).")
    if obrig.get("salaCirurgica", False) and not cir.get("sala_seqp"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Sala Cirúrgica' deve ser preenchido.")
    if obrig.get("leitoPac", False) and not str(pac.get("leito") or "").strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O campo obrigatório 'Leito' deve ser preenchido.")
    if obrig.get("pesqPaciente", True) and (not str(pac.get("prontuario") or "").strip() or not str(pac.get("nome") or "").strip()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pesquise e carregue um paciente válido no AGHU (Prontuário/Código).")

    if not procs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adicione pelo menos 1 procedimento no bloco 'Procedimentos Cirúrgicos'.",
        )
    if not any(bool(p.get("principal")) for p in procs):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Marque pelo menos 1 procedimento como 'Principal' no bloco 'Procedimentos Cirúrgicos'.",
        )
    for idx_p, p in enumerate(procs, 1):
        try:
            qtd = int(p.get("quantidade", 1))
        except Exception:
            qtd = 0
        if qtd < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A quantidade do procedimento #{idx_p} deve ser maior ou igual a 1.",
            )

    if not profs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Adicione pelo menos 1 profissional no bloco 'Profissionais'.",
        )
    if not any(bool(pf.get("responsavel")) for pf in profs):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Marque 1 profissional como 'Responsável' no bloco 'Profissionais'.",
        )

    for s_item in sols:
        if bool(s_item.get("exige_descricao")) and not str(s_item.get("descricao_complementar") or "").strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A solicitação especial '{s_item.get('necessidade_descricao') or ''}' exige descrição complementar obrigatória.",
            )

    esp_sigla = str(cir.get("especialidade_sigla") or "").strip()
    esp_nome = str(cir.get("especialidade_nome") or "").strip()
    esp_resumo = f"{esp_sigla} — {esp_nome}".strip(" —") if (esp_sigla or esp_nome) else ""

    proc_principal = next((p for p in procs if p.get("principal")), procs[0])
    pci_seq = proc_principal.get("pci_seq")
    pci_desc = str(proc_principal.get("descricao") or "").strip()
    proc_resumo = f"#{pci_seq} — {pci_desc}" if pci_seq is not None else pci_desc
    if len(procs) > 1:
        proc_resumo = f"{proc_resumo} (+{len(procs) - 1})"

    return {
        "especialidade": esp_resumo,
        "procedimento": proc_resumo,
    }


@router.get("/alertas/count", response_model=dict)
async def obter_alertas_outras_solicitacoes(
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Retorna a contagem de solicitações pendentes do menu Outras Solicitações por submenu."""
    if not _pode_acessar_outras_solicitacoes(user_info):
        return {"total": 0, "URGENCIA": 0, "INTERNADO": 0, "SUBSTITUICAO_LEC": 0}

    stmt = (
        select(OutraSolicitacao.categoria, func.count(OutraSolicitacao.id))
        .where(OutraSolicitacao.status == "PENDENTE")
        .group_by(OutraSolicitacao.categoria)
    )
    res = await db.execute(stmt)
    counts = {"URGENCIA": 0, "INTERNADO": 0, "SUBSTITUICAO_LEC": 0}
    for cat, qtd in res.all():
        if cat in counts:
            counts[cat] = int(qtd or 0)
    total = sum(counts.values())
    return {"total": total, **counts}


@router.get("/aghu/opcoes-agendamento", response_model=dict)
async def obter_opcoes_agendamento_aghu(
    db: AsyncSession = Depends(get_app_db_session),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Consulta somente leitura em tempo real os catálogos ativos do AGHU usados pela tela
    'Agendar Cirurgias / PDT Eletivas e Não Previstas' + schema ativo de campos/tooltips.
    """
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    # 1. Unidades Cirúrgicas ativas
    res_unfs = await aghu_db.execute(text("""
        SELECT u.seq AS unf_seq, COALESCE(u.sigla, '') AS sigla, u.descricao AS descricao, COUNT(s.seqp) AS salas_ativas
        FROM agh.mbc_sala_cirurgicas s
        JOIN agh.agh_unidades_funcionais u ON s.unf_seq = u.seq
        WHERE s.situacao = 'A'
        GROUP BY u.seq, u.sigla, u.descricao
        ORDER BY u.descricao
    """))
    unidades_cirurgicas = [
        {
            "unf_seq": int(r["unf_seq"]),
            "sigla": (r["sigla"] or "").strip(),
            "descricao": (r["descricao"] or "").strip(),
            "salas_ativas": int(r["salas_ativas"] or 0),
        }
        for r in res_unfs.mappings().all()
    ]

    # 2. Todas as especialidades ativas do AGHU (igual à tela do AGHU)
    res_esps = await aghu_db.execute(text("""
        SELECT e.seq AS esp_seq,
               COALESCE(e.sigla, '') AS sigla,
               e.nome_especialidade AS nome,
               e.esp_seq AS esp_seq_pai,
               EXISTS (
                   SELECT 1
                   FROM agh.mbc_especialidade_proc_cirgs epc
                   WHERE epc.esp_seq = e.seq AND epc.situacao = 'A'
               ) AS possui_procedimentos
        FROM agh.agh_especialidades e
        WHERE e.ind_situacao = 'A'
        ORDER BY sigla, nome
    """))
    especialidades = [
        {
            "esp_seq": int(r["esp_seq"]),
            "sigla": (r["sigla"] or "").strip(),
            "nome": (r["nome"] or "").strip(),
            "esp_seq_pai": int(r["esp_seq_pai"]) if r["esp_seq_pai"] is not None else None,
            "possui_procedimentos": bool(r["possui_procedimentos"]),
        }
        for r in res_esps.mappings().all()
    ]

    # 3. Convênios e Planos ativos
    res_convs = await aghu_db.execute(text("""
        SELECT p.cnv_codigo AS cnv_codigo, c.descricao AS convenio_descricao,
               p.seq AS plano_seq, p.descricao AS plano_descricao,
               COALESCE(p.ind_tipo_plano, '') AS tipo_plano
        FROM agh.fat_conv_saude_planos p
        JOIN agh.fat_convenios_saude c ON c.codigo = p.cnv_codigo
        WHERE p.ind_situacao = 'A' AND c.ind_situacao = 'A'
        ORDER BY p.cnv_codigo, p.seq
    """))
    convenios_planos = [
        {
            "cnv_codigo": int(r["cnv_codigo"]),
            "convenio_descricao": (r["convenio_descricao"] or "").strip(),
            "plano_seq": int(r["plano_seq"]),
            "plano_descricao": (r["plano_descricao"] or "").strip(),
            "tipo_plano": (r["tipo_plano"] or "").strip(),
            "label": f"{int(r['cnv_codigo'])}/{int(r['plano_seq'])} — {(r['convenio_descricao'] or '').strip()} / {(r['plano_descricao'] or '').strip()}",
        }
        for r in res_convs.mappings().all()
    ]

    # 4. Tipos de Anestesia ativos
    res_anest = await aghu_db.execute(text("""
        SELECT seq AS tan_seq, descricao, COALESCE(ind_ness_anest, 'N') AS ind_ness_anest
        FROM agh.mbc_tipo_anestesias
        WHERE situacao = 'A'
        ORDER BY descricao
    """))
    tipos_anestesia = [
        {
            "tan_seq": int(r["tan_seq"]),
            "descricao": (r["descricao"] or "").strip(),
            "necessita_anestesista": (r["ind_ness_anest"] or "N").upper() == "S",
        }
        for r in res_anest.mappings().all()
    ]

    # 5. Necessidades Cirúrgicas / Solicitações Especiais ativas
    res_nec = await aghu_db.execute(text("""
        SELECT seq AS nci_seq, descricao, COALESCE(ind_exige_desc_solic, 'N') AS ind_exige_desc_solic
        FROM agh.mbc_necessidade_cirurgicas
        WHERE situacao = 'A'
        ORDER BY descricao
    """))
    necessidades_cirurgicas = [
        {
            "nci_seq": int(r["nci_seq"]),
            "descricao": (r["descricao"] or "").strip(),
            "exige_descricao": (r["ind_exige_desc_solic"] or "N").upper() == "S",
        }
        for r in res_nec.mappings().all()
    ]

    # 6. Projetos de Pesquisa ativos (se houver)
    projetos_pesquisa: List[Dict[str, Any]] = []
    try:
        res_proj = await aghu_db.execute(text("""
            SELECT seq, COALESCE(numero, '') AS numero, COALESCE(nome, descricao, '') AS nome
            FROM agh.ael_projeto_pesquisas
            WHERE situacao IN ('01', '1', 'A', 'APROVADO')
            ORDER BY nome
            LIMIT 100
        """))
        projetos_pesquisa = [
            {
                "seq": int(r["seq"]),
                "numero": str(r["numero"] or "").strip(),
                "nome": str(r["nome"] or "").strip(),
            }
            for r in res_proj.mappings().all()
        ]
    except Exception:
        projetos_pesquisa = []

    # 7. Todos os leitos ativos do AGHU (sem corte arbitrário)
    res_leitos = await aghu_db.execute(text("""
        SELECT l.lto_id, l.unf_seq, COALESCE(u.sigla, '') AS unidade_sigla, COALESCE(u.descricao, '') AS unidade_descricao
        FROM agh.ain_leitos l
        JOIN agh.agh_unidades_funcionais u ON u.seq = l.unf_seq
        WHERE l.ind_situacao = 'A'
        ORDER BY l.lto_id
    """))
    leitos = [
        {
            "lto_id": (r["lto_id"] or "").strip(),
            "unf_seq": int(r["unf_seq"]),
            "unidade_sigla": (r["unidade_sigla"] or "").strip(),
            "unidade_descricao": (r["unidade_descricao"] or "").strip(),
        }
        for r in res_leitos.mappings().all()
    ]

    formulario_schema = await _obter_schema_formulario_ativo(db)

    return {
        "consultado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "unidades_cirurgicas": unidades_cirurgicas,
        "especialidades": especialidades,
        "leitos": leitos,
        "convenios_planos": convenios_planos,
        "tipos_anestesia": tipos_anestesia,
        "necessidades_cirurgicas": necessidades_cirurgicas,
        "projetos_pesquisa": projetos_pesquisa,
        "formulario_schema": formulario_schema,
    }


@router.get("/aghu/salas", response_model=List[dict])
async def listar_salas_cirurgicas_aghu(
    unf_seq: int = Query(..., description="Código da Unidade Cirúrgica"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    res = await aghu_db.execute(
        text("""
            SELECT seqp, COALESCE(nome, 'Sala ' || seqp::text) AS nome
            FROM agh.mbc_sala_cirurgicas
            WHERE unf_seq = :unf_seq AND situacao = 'A'
            ORDER BY seqp
        """),
        {"unf_seq": unf_seq},
    )
    return [{"seqp": int(r["seqp"]), "nome": (r["nome"] or "").strip()} for r in res.mappings().all()]


@router.get("/aghu/procedimentos", response_model=List[dict])
async def pesquisar_procedimentos_cirurgicos_aghu(
    esp_seq: int = Query(..., description="Código da Especialidade"),
    q: str = Query("", description="Filtro por código ou nome do procedimento"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    termo = (q or "").strip()
    if termo:
        sql = text("""
            SELECT pci.seq AS pci_seq, pci.descricao, epc.esp_seq,
                   COALESCE(pci.ind_contaminacao, '') AS ind_contaminacao,
                   COALESCE(pci.regime_proced_sus, '') AS regime_proced_sus,
                   pci.tempo_minimo,
                   COALESCE(pci.ind_lado_cirurgia, 'N') AS ind_lado_cirurgia
            FROM agh.mbc_especialidade_proc_cirgs epc
            JOIN agh.mbc_procedimento_cirurgicos pci ON pci.seq = epc.pci_seq
            WHERE epc.esp_seq = :esp_seq
              AND epc.situacao = 'A'
              AND pci.ind_situacao = 'A'
              AND (CAST(pci.seq AS TEXT) ILIKE :pat OR pci.descricao ILIKE :pat)
            ORDER BY pci.descricao
            LIMIT 80
        """)
        params = {"esp_seq": esp_seq, "pat": f"%{termo}%"}
    else:
        sql = text("""
            SELECT pci.seq AS pci_seq, pci.descricao, epc.esp_seq,
                   COALESCE(pci.ind_contaminacao, '') AS ind_contaminacao,
                   COALESCE(pci.regime_proced_sus, '') AS regime_proced_sus,
                   pci.tempo_minimo,
                   COALESCE(pci.ind_lado_cirurgia, 'N') AS ind_lado_cirurgia
            FROM agh.mbc_especialidade_proc_cirgs epc
            JOIN agh.mbc_procedimento_cirurgicos pci ON pci.seq = epc.pci_seq
            WHERE epc.esp_seq = :esp_seq
              AND epc.situacao = 'A'
              AND pci.ind_situacao = 'A'
            ORDER BY pci.descricao
            LIMIT 120
        """)
        params = {"esp_seq": esp_seq}

    res = await aghu_db.execute(sql, params)
    out: List[Dict[str, Any]] = []
    for r in res.mappings().all():
        t_min = _formatar_tempo_minimo_aghu(r["tempo_minimo"])
        cont_cod = (r["ind_contaminacao"] or "").strip().upper()
        reg_cod = (r["regime_proced_sus"] or "").strip().upper()
        out.append({
            "pci_seq": int(r["pci_seq"]),
            "descricao": (r["descricao"] or "").strip(),
            "esp_seq": int(r["esp_seq"]),
            "contaminacao_codigo": cont_cod,
            "contaminacao": MAPA_CONTAMINACAO_AGHU.get(cont_cod, cont_cod or "—"),
            "regime_sus_codigo": reg_cod,
            "regime_sus": MAPA_REGIME_SUS_AGHU.get(reg_cod, reg_cod or "—"),
            "tempo_minimo_hhmm": t_min["hhmm"],
            "tempo_minimo_min": t_min["minutos"],
            "ind_lado_cirurgia": (r["ind_lado_cirurgia"] or "N").strip().upper() == "S",
        })
    return out


@router.get("/aghu/profissionais", response_model=List[dict])
async def pesquisar_profissionais_unidade_aghu(
    unf_seq: int = Query(..., description="Código da Unidade Cirúrgica"),
    q: str = Query("", description="Filtro por nome, sigla da função ou registro"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    termo = (q or "").strip()
    if termo:
        sql = text("""
            SELECT p.ser_matricula, p.ser_vin_codigo, pf.nome, p.ind_funcao_prof,
                   COALESCE(cp.sigla, '') AS conselho,
                   COALESCE(q.nro_reg_conselho, '') AS nro_reg_conselho
            FROM agh.mbc_prof_atua_unid_cirgs p
            JOIN agh.rap_servidores s ON s.matricula = p.ser_matricula AND s.vin_codigo = p.ser_vin_codigo
            JOIN agh.rap_pessoas_fisicas pf ON pf.codigo = s.pes_codigo
            LEFT JOIN LATERAL (
                SELECT rq.nro_reg_conselho, rtq.cpr_codigo
                FROM agh.rap_qualificacoes rq
                JOIN agh.rap_tipos_qualificacao rtq ON rtq.codigo = rq.tql_codigo
                WHERE rq.pes_codigo = pf.codigo AND rq.nro_reg_conselho IS NOT NULL
                ORDER BY rq.sequencia DESC
                LIMIT 1
            ) q ON true
            LEFT JOIN agh.rap_conselhos_profissionais cp ON cp.codigo = q.cpr_codigo
            WHERE p.unf_seq = :unf_seq
              AND p.situacao = 'A'
              AND (
                  pf.nome ILIKE :pat
                  OR p.ind_funcao_prof ILIKE :pat
                  OR COALESCE(q.nro_reg_conselho, '') ILIKE :pat
              )
            ORDER BY pf.nome, p.ind_funcao_prof
            LIMIT 80
        """)
        params = {"unf_seq": unf_seq, "pat": f"%{termo}%"}
    else:
        sql = text("""
            SELECT p.ser_matricula, p.ser_vin_codigo, pf.nome, p.ind_funcao_prof,
                   COALESCE(cp.sigla, '') AS conselho,
                   COALESCE(q.nro_reg_conselho, '') AS nro_reg_conselho
            FROM agh.mbc_prof_atua_unid_cirgs p
            JOIN agh.rap_servidores s ON s.matricula = p.ser_matricula AND s.vin_codigo = p.ser_vin_codigo
            JOIN agh.rap_pessoas_fisicas pf ON pf.codigo = s.pes_codigo
            LEFT JOIN LATERAL (
                SELECT rq.nro_reg_conselho, rtq.cpr_codigo
                FROM agh.rap_qualificacoes rq
                JOIN agh.rap_tipos_qualificacao rtq ON rtq.codigo = rq.tql_codigo
                WHERE rq.pes_codigo = pf.codigo AND rq.nro_reg_conselho IS NOT NULL
                ORDER BY rq.sequencia DESC
                LIMIT 1
            ) q ON true
            LEFT JOIN agh.rap_conselhos_profissionais cp ON cp.codigo = q.cpr_codigo
            WHERE p.unf_seq = :unf_seq
              AND p.situacao = 'A'
            ORDER BY pf.nome, p.ind_funcao_prof
            LIMIT 100
        """)
        params = {"unf_seq": unf_seq}

    res = await aghu_db.execute(sql, params)
    out: List[Dict[str, Any]] = []
    for r in res.mappings().all():
        sig = (r["ind_funcao_prof"] or "").strip().upper()
        out.append({
            "ser_matricula": int(r["ser_matricula"]),
            "ser_vin_codigo": int(r["ser_vin_codigo"]),
            "nome": (r["nome"] or "").strip(),
            "funcao_sigla": sig,
            "funcao_descricao": MAPA_FUNCAO_PROF_AGHU.get(sig, sig),
            "conselho": (r["conselho"] or "").strip(),
            "nro_reg_conselho": (r["nro_reg_conselho"] or "").strip(),
        })
    return out


@router.get("/aghu/cids", response_model=List[dict])
async def pesquisar_cids_aghu(
    q: str = Query("", description="Código ou descrição do CID"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    termo = (q or "").strip()
    if len(termo) < 2:
        return []

    res = await aghu_db.execute(
        text("""
            SELECT seq, codigo, descricao
            FROM agh.agh_cids
            WHERE ind_situacao = 'A'
              AND (codigo ILIKE :pat_cod OR descricao ILIKE :pat)
            ORDER BY CASE WHEN UPPER(codigo) LIKE UPPER(:pat_cod) THEN 0 ELSE 1 END, codigo
            LIMIT 40
        """),
        {"pat_cod": f"{termo}%", "pat": f"%{termo}%"},
    )
    return [
        {"seq": int(r["seq"]), "codigo": (r["codigo"] or "").strip(), "descricao": (r["descricao"] or "").strip()}
        for r in res.mappings().all()
    ]


@router.get("/aghu/leitos", response_model=List[dict])
async def pesquisar_leitos_aghu(
    q: str = Query("", description="Código do leito ou unidade"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    termo = (q or "").strip()
    if termo:
        sql = text("""
            SELECT l.lto_id, l.unf_seq, COALESCE(u.sigla, '') AS unidade_sigla, COALESCE(u.descricao, '') AS unidade_descricao
            FROM agh.ain_leitos l
            JOIN agh.agh_unidades_funcionais u ON u.seq = l.unf_seq
            WHERE l.ind_situacao = 'A'
              AND (l.lto_id ILIKE :pat OR u.descricao ILIKE :pat OR u.sigla ILIKE :pat)
            ORDER BY l.lto_id
        """)
        params = {"pat": f"%{termo}%"}
    else:
        sql = text("""
            SELECT l.lto_id, l.unf_seq, COALESCE(u.sigla, '') AS unidade_sigla, COALESCE(u.descricao, '') AS unidade_descricao
            FROM agh.ain_leitos l
            JOIN agh.agh_unidades_funcionais u ON u.seq = l.unf_seq
            WHERE l.ind_situacao = 'A'
            ORDER BY l.lto_id
        """)
        params = {}

    res = await aghu_db.execute(sql, params)
    return [
        {
            "lto_id": (r["lto_id"] or "").strip(),
            "unf_seq": int(r["unf_seq"]),
            "unidade_sigla": (r["unidade_sigla"] or "").strip(),
            "unidade_descricao": (r["unidade_descricao"] or "").strip(),
        }
        for r in res.mappings().all()
    ]


@router.get("/aghu/pacientes/pesquisar", response_model=List[dict])
async def pesquisar_pacientes_fonetica_aghu(
    q: str = Query(..., min_length=3, description="Nome, nome social, prontuário ou código do paciente"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Pesquisa fonética/textual de pacientes no AGHU (somente leitura)."""
    _verificar_permissao_outras_solicitacoes(user_info)
    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    termo = (q or "").strip()
    if termo.isdigit():
        sql = text("""
            SELECT p.codigo AS pac_codigo, p.prontuario, p.nome, p.nome_social, p.dt_nascimento, p.nome_mae
            FROM agh.aip_pacientes p
            WHERE p.prontuario = :num OR p.codigo = :num
            LIMIT 10
        """)
        params: Dict[str, Any] = {"num": int(termo)}
    else:
        sql = text("""
            SELECT p.codigo AS pac_codigo, p.prontuario, p.nome, p.nome_social, p.dt_nascimento, p.nome_mae
            FROM agh.aip_pacientes p
            WHERE p.prontuario IS NOT NULL
              AND (p.nome ILIKE :pat OR COALESCE(p.nome_social, '') ILIKE :pat)
            ORDER BY p.nome
            LIMIT 25
        """)
        params = {"pat": f"%{termo}%"}

    res = await aghu_db.execute(sql, params)
    out: List[Dict[str, Any]] = []
    for r in res.mappings().all():
        p_info = aplicar_nome_social_dict({"nome": r["nome"], "nome_social": r["nome_social"]})
        out.append({
            "pac_codigo": int(r["pac_codigo"]),
            "prontuario": str(r["prontuario"]) if r["prontuario"] is not None else "",
            "nome": p_info.get("nome") or r["nome"] or "",
            "possui_nome_social": bool(p_info.get("possui_nome_social")),
            "dt_nascimento": r["dt_nascimento"].strftime("%Y-%m-%d") if r["dt_nascimento"] else "",
            "nome_mae": r["nome_mae"] or "",
        })
    return out


@router.post("/aghu/formulario/analisar-html", response_model=dict)
async def analisar_html_formulario_aghu(
    payload: AghuHtmlAnalisePayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Exclusivo ADMIN: analisa o código-fonte HTML do frame agendaProcedimentos.xhtml e compara com o schema ativo."""
    _verificar_somente_admin(user_info)
    if len(payload.html_content or "") > 5_000_000:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="O arquivo HTML excede o tamanho máximo permitido (5 MB).")

    schema_extraido = _extrair_schema_de_html_aghu(payload.html_content)
    schema_ativo = await _obter_schema_formulario_ativo(db)
    diff = _comparar_schemas_aghu(schema_ativo, schema_extraido)
    return {
        "filename": payload.filename or "",
        "total_campos_detectados": len(schema_extraido.get("campos") or {}),
        "diff": diff,
        "schema_extraido": schema_extraido,
    }


@router.post("/aghu/formulario/aplicar-html", response_model=dict)
async def aplicar_schema_formulario_aghu(
    payload: AghuSchemaAplicarPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Exclusivo ADMIN: persiste as atualizações de obrigatoriedade (*), descrições (?) e opções fixas extraídas do HTML do AGHU."""
    _verificar_somente_admin(user_info)
    schema_in = payload.schema_extraido or {}
    if not isinstance(schema_in.get("campos"), dict) or not schema_in["campos"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Schema extraído inválido.")

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    res = await db.execute(select(NavegacaoConfig).where(NavegacaoConfig.id == AGHU_AGENDA_SCHEMA_CONFIG_ID))
    row = res.scalar_one_or_none()
    serialized = json.dumps(schema_in, ensure_ascii=False)
    if row:
        row.config_json = serialized
        row.data_atualizacao = now_str
        row.usuario_atualizacao = username
    else:
        db.add(
            NavegacaoConfig(
                id=AGHU_AGENDA_SCHEMA_CONFIG_ID,
                config_json=serialized,
                data_atualizacao=now_str,
                usuario_atualizacao=username,
            )
        )
    await db.commit()
    return await _obter_schema_formulario_ativo(db)


@router.post("/aghu/formulario/restaurar-padrao", response_model=dict)
async def restaurar_schema_padrao_aghu(
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Exclusivo ADMIN: restaura o schema padrão extraído do AGHUx 10.65.150."""
    _verificar_somente_admin(user_info)
    res = await db.execute(select(NavegacaoConfig).where(NavegacaoConfig.id == AGHU_AGENDA_SCHEMA_CONFIG_ID))
    row = res.scalar_one_or_none()
    if row:
        await db.delete(row)
        await db.commit()
    return await _obter_schema_formulario_ativo(db)


@router.get("/aghu/paciente/{prontuario}", response_model=dict)
async def buscar_paciente_e_cirurgias_aghu(
    prontuario: str,
    incluir_cirurgias: bool = Query(False, description="Quando true, retorna procedimentos cirúrgicos agendados no AGHU para hoje ou data posterior"),
    por_codigo: bool = Query(False, description="Quando true, pesquisa pelo código interno do paciente (aip_pacientes.codigo) em vez do prontuário"),
    aghu_db: AsyncSession = Depends(get_aghu_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Consulta somente leitura no AGHU os dados cadastrais do paciente, eventual internação/leito ativo e, opcionalmente, suas cirurgias agendadas >= hoje."""
    _verificar_permissao_outras_solicitacoes(user_info)
    ident_clean = "".join(ch for ch in str(prontuario or "") if ch.isdigit())
    if not ident_clean:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Informe um número de código válido." if por_codigo else "Informe um número de prontuário válido.",
        )

    if not aghu_db:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Conexão somente leitura com o AGHU não disponível.")

    where_col = "p.codigo = :ident" if por_codigo else "p.prontuario = :ident"
    sql_pac = text(f"""
        SELECT
            p.codigo AS pac_codigo,
            p.prontuario AS prontuario,
            p.nome AS nome,
            p.nome_social AS nome_social,
            p.dt_nascimento AS dt_nascimento,
            p.nome_mae AS nome_mae
        FROM agh.aip_pacientes p
        WHERE {where_col}
        LIMIT 1
    """)
    res_pac = await aghu_db.execute(sql_pac, {"ident": int(ident_clean)})
    row_pac = res_pac.mappings().first()
    if not row_pac:
        tipo_txt = "código" if por_codigo else "prontuário"
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Paciente com {tipo_txt} {ident_clean} não encontrado no AGHU.",
        )

    pac_info = aplicar_nome_social_dict({
        "nome": row_pac["nome"],
        "nome_social": row_pac["nome_social"],
    })
    dt_nasc = row_pac["dt_nascimento"].strftime("%Y-%m-%d") if row_pac["dt_nascimento"] else ""

    # Detecta eventual internação ativa e leito atual do paciente no AGHU
    internado_ativo = False
    leito_atual = ""
    unidade_internacao = ""
    try:
        res_int = await aghu_db.execute(
            text("""
                SELECT i.lto_lto_id, COALESCE(u.sigla, '') AS unf_sigla, COALESCE(u.descricao, '') AS unf_desc
                FROM agh.ain_internacoes i
                LEFT JOIN agh.agh_unidades_funcionais u ON u.seq = i.unf_seq
                WHERE i.pac_codigo = :pac_codigo
                  AND i.ind_paciente_internado = 'S'
                ORDER BY i.dthr_internacao DESC
                LIMIT 1
            """),
            {"pac_codigo": int(row_pac["pac_codigo"])},
        )
        row_int = res_int.mappings().first()
        if row_int:
            internado_ativo = True
            leito_atual = (row_int["lto_lto_id"] or "").strip()
            unf_s = (row_int["unf_sigla"] or "").strip()
            unf_d = (row_int["unf_desc"] or "").strip()
            unidade_internacao = f"{unf_s} — {unf_d}".strip(" —")
    except Exception:
        pass

    cirurgias_agendadas: List[Dict[str, Any]] = []
    if incluir_cirurgias:
        sql_crg = text("""
            SELECT DISTINCT ON (c.seq)
                c.seq AS crg_seq,
                c.data AS data_cirurgia,
                COALESCE(c.dthr_inicio_cirg, c.dthr_prev_inicio) AS dthr_cirurgia,
                c.situacao AS situacao,
                pci.seq AS pci_seq,
                COALESCE(NULLIF(TRIM(pci.descricao), ''), 'Procedimento não informado') AS pci_descricao,
                esp.seq AS esp_seq,
                COALESCE(esp.sigla, '') AS esp_sigla,
                COALESCE(esp.nome_especialidade, '') AS esp_nome
            FROM agh.mbc_cirurgias c
            LEFT JOIN agh.mbc_proc_esp_por_cirurgias ppc
                ON ppc.crg_seq = c.seq AND ppc.situacao = 'A'
            LEFT JOIN agh.mbc_procedimento_cirurgicos pci
                ON ppc.epr_pci_seq = pci.seq
            LEFT JOIN agh.agh_especialidades esp
                ON COALESCE(ppc.epr_esp_seq, c.esp_seq) = esp.seq
            WHERE c.pac_codigo = :pac_codigo
              AND c.data::date >= CURRENT_DATE
              AND c.situacao <> 'CANC'
            ORDER BY
                c.seq,
                CASE ppc.ind_resp_proc WHEN 'DESC' THEN 1 WHEN 'NOTA' THEN 2 WHEN 'AGND' THEN 3 ELSE 4 END,
                CASE ppc.ind_principal WHEN 'S' THEN 1 ELSE 2 END
        """)
        res_crg = await aghu_db.execute(sql_crg, {"pac_codigo": int(row_pac["pac_codigo"])})
        for r in res_crg.mappings().all():
            dt_base = r["data_cirurgia"]
            dthr_ref = r["dthr_cirurgia"]
            dt_iso = dt_base.strftime("%Y-%m-%d") if dt_base else ""
            hora_str = ""
            if dthr_ref and dt_iso and dthr_ref.strftime("%Y-%m-%d") == dt_iso:
                hora_str = dthr_ref.strftime("%H:%M")
            elif dthr_ref and not dt_iso:
                hora_str = dthr_ref.strftime("%H:%M")
            st_c = _mapear_status_cirurgia_aghu(r["situacao"])
            cirurgias_agendadas.append({
                "crg_seq": int(r["crg_seq"]),
                "procedimento_id": int(r["pci_seq"]) if r["pci_seq"] is not None else None,
                "procedimento_nome": r["pci_descricao"] or "Procedimento não informado",
                "especialidade_seq": int(r["esp_seq"]) if r["esp_seq"] is not None else None,
                "especialidade_sigla": r["esp_sigla"] or "",
                "especialidade_nome": r["esp_nome"] or "",
                "data": dt_iso,
                "horario": hora_str,
                "data_hora": f"{dt_iso} {hora_str}".strip(),
                "situacao_codigo": st_c["codigo"],
                "status": st_c["label"],
            })
        cirurgias_agendadas.sort(key=lambda x: (x["data"] or "9999-99-99", x["horario"] or "99:99", x["crg_seq"]))

    return {
        "pac_codigo": int(row_pac["pac_codigo"]),
        "prontuario": str(row_pac["prontuario"]) if row_pac["prontuario"] is not None else "",
        "nome": pac_info.get("nome") or row_pac["nome"] or "",
        "possui_nome_social": bool(pac_info.get("possui_nome_social")),
        "dt_nascimento": dt_nasc,
        "nome_mae": row_pac["nome_mae"] or "",
        "internado_ativo": internado_ativo,
        "leito_atual": leito_atual,
        "unidade_internacao": unidade_internacao,
        "cirurgias_agendadas": cirurgias_agendadas,
    }


@router.get("/existentes-por-prontuario", response_model=List[dict])
async def listar_solicitacoes_existentes_por_prontuario(
    categoria: str = Query(..., description="URGENCIA ou INTERNADO"),
    prontuario: str = Query(..., description="Número do prontuário do paciente substituto"),
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """
    Consulta solicitações de inclusão (Urgência ou Internado) já existentes (PENDENTE ou APROVADA,
    sem exclusão aprovada) para um prontuário, permitindo vinculação direta na Substituição LEC
    sem exigir preenchimento duplicado nem redirecionamento.
    """
    _verificar_permissao_outras_solicitacoes(user_info)
    cat = (categoria or "").strip().upper()
    if cat not in ("URGENCIA", "INTERNADO"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Categoria deve ser URGENCIA ou INTERNADO.")

    pront = "".join(ch for ch in str(prontuario or "") if ch.isdigit()) or str(prontuario or "").strip()
    if not pront:
        return []

    stmt = (
        select(OutraSolicitacao)
        .where(
            OutraSolicitacao.categoria == cat,
            OutraSolicitacao.acao == "INCLUSAO",
            OutraSolicitacao.prontuario == pront,
            OutraSolicitacao.status.in_(["PENDENTE", "APROVADA"]),
        )
        .order_by(OutraSolicitacao.data_criacao.desc())
    )
    res = await db.execute(stmt)
    rows = res.scalars().all()
    if not rows:
        return []

    ids_rows = [r.id for r in rows]
    res_excs = await db.execute(
        select(OutraSolicitacao.solicitacao_origem_id).where(
            OutraSolicitacao.solicitacao_origem_id.in_(ids_rows),
            OutraSolicitacao.acao == "EXCLUSAO",
            OutraSolicitacao.status == "APROVADA",
        )
    )
    excluidas_ids = {x for x in res_excs.scalars().all() if x}

    out: List[Dict[str, Any]] = []
    for r in rows:
        if r.id in excluidas_ids:
            continue
        d = _parse_dados_json(r.dados_json)
        cir = d.get("cirurgia") if isinstance(d.get("cirurgia"), dict) else {}
        out.append({
            "id": r.id,
            "categoria": r.categoria,
            "categoria_label": CATEGORIAS_VALIDAS.get(r.categoria, r.categoria),
            "status": r.status,
            "prontuario": r.prontuario,
            "nome_paciente": r.nome_paciente,
            "especialidade": r.especialidade or "",
            "procedimento": r.procedimento or "",
            "data_criacao": r.data_criacao,
            "data_cirurgia": cir.get("data_cirurgia") or "",
            "hora_inicio": cir.get("hora_inicio") or "",
            "unidade_cirurgica_nome": cir.get("unidade_cirurgica_nome") or "",
            "carater_atendimento_label": cir.get("carater_atendimento_label") or "",
            "substituicao_origem_id": d.get("substituicao_origem_id") or "",
        })
    return out


@router.get("", response_model=List[dict])
async def listar_outras_solicitacoes(
    categoria: Optional[str] = Query(None, description="Filtra por URGENCIA, INTERNADO ou SUBSTITUICAO_LEC"),
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    stmt = select(OutraSolicitacao).order_by(OutraSolicitacao.data_criacao.desc())
    if categoria:
        cat_up = categoria.strip().upper()
        if cat_up not in CATEGORIAS_VALIDAS:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Categoria inválida.")
        stmt = stmt.where(OutraSolicitacao.categoria == cat_up)

    res = await db.execute(stmt)
    rows = res.scalars().all()

    exclusoes_por_origem: Dict[str, List[OutraSolicitacao]] = {}
    for r in rows:
        if r.acao == "EXCLUSAO" and r.solicitacao_origem_id:
            exclusoes_por_origem.setdefault(r.solicitacao_origem_id, []).append(r)

    return [_serializar_outra_solicitacao(r, exclusoes_por_origem) for r in rows]


@router.post("", response_model=dict)
async def criar_outra_solicitacao(
    payload: OutraSolicitacaoCreatePayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    cat = (payload.categoria or "").strip().upper()
    if cat not in CATEGORIAS_VALIDAS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Categoria inválida.")

    pront = "".join(ch for ch in str(payload.prontuario or "") if ch.isdigit()) or str(payload.prontuario or "").strip()
    if not pront:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Prontuário é obrigatório.")

    dados_dict = dict(payload.dados) if isinstance(payload.dados, dict) else {}
    esp_final = (payload.especialidade or "").strip()
    proc_final = (payload.procedimento or "").strip()
    substituicao_origem_obj: Optional[OutraSolicitacao] = None
    complementar_preexistente_obj: Optional[OutraSolicitacao] = None

    if cat == "SUBSTITUICAO_LEC":
        _validar_e_normalizar_substituicao_lec(dados_dict)
        if dados_dict.get("tipo_substituto") in ("URGENCIA", "INTERNADO") and dados_dict.get("solicitacao_complementar_id"):
            complementar_preexistente_obj = await _validar_solicitacao_complementar_preexistente(
                db=db,
                comp_id=str(dados_dict["solicitacao_complementar_id"]),
                categoria_esperada=str(dados_dict["tipo_substituto"]),
                substituto_prontuario=str(dados_dict.get("substituto_prontuario") or ""),
            )
            dados_dict["solicitacao_complementar_id"] = complementar_preexistente_obj.id
            dados_dict["solicitacao_complementar_categoria"] = complementar_preexistente_obj.categoria
            dados_dict["solicitacao_complementar_preexistente"] = True
    elif cat in ("URGENCIA", "INTERNADO"):
        schema_ativo = await _obter_schema_formulario_ativo(db)
        resumo_derivado = _validar_e_enriquecer_inclusao_aghu(cat, dados_dict, schema_ativo)
        if resumo_derivado:
            esp_final = resumo_derivado.get("especialidade") or esp_final
            proc_final = resumo_derivado.get("procedimento") or proc_final

        sub_origem_id = str(dados_dict.get("substituicao_origem_id") or "").strip()
        if sub_origem_id:
            res_sub = await db.execute(
                select(OutraSolicitacao).where(
                    OutraSolicitacao.id == sub_origem_id,
                    OutraSolicitacao.categoria == "SUBSTITUICAO_LEC",
                )
            )
            substituicao_origem_obj = res_sub.scalar_one_or_none()
            if substituicao_origem_obj:
                dados_dict["substituicao_origem_id"] = substituicao_origem_obj.id
                dados_dict["substituicao_predecessor_prontuario"] = substituicao_origem_obj.prontuario
                dados_dict["substituicao_predecessor_nome"] = substituicao_origem_obj.nome_paciente
            else:
                dados_dict.pop("substituicao_origem_id", None)

    acao = "SUBSTITUICAO" if cat == "SUBSTITUICAO_LEC" else "INCLUSAO"
    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = _obter_perfil_executor_padrao(user_info, payload.perfil_executor)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    novo_id = str(uuid.uuid4())[:8]

    obj = OutraSolicitacao(
        id=novo_id,
        categoria=cat,
        acao=acao,
        status="PENDENTE",
        prontuario=pront,
        nome_paciente=(payload.nome_paciente or "").strip() or f"Paciente #{pront}",
        especialidade=esp_final,
        procedimento=proc_final,
        usuario_solicitante=username,
        perfil_solicitante=perfil_exec,
        data_criacao=now_str,
        dados_json=json.dumps(dados_dict, ensure_ascii=False),
    )
    db.add(obj)

    if substituicao_origem_obj is not None:
        sub_dados = _parse_dados_json(substituicao_origem_obj.dados_json)
        sub_dados["solicitacao_complementar_id"] = novo_id
        sub_dados["solicitacao_complementar_categoria"] = cat
        substituicao_origem_obj.dados_json = json.dumps(sub_dados, ensure_ascii=False)

    if complementar_preexistente_obj is not None:
        comp_dados = _parse_dados_json(complementar_preexistente_obj.dados_json)
        comp_dados["substituicao_origem_id"] = novo_id
        comp_dados["substituicao_predecessor_prontuario"] = pront
        comp_dados["substituicao_predecessor_nome"] = obj.nome_paciente
        complementar_preexistente_obj.dados_json = json.dumps(comp_dados, ensure_ascii=False)

    cat_label = CATEGORIAS_VALIDAS[cat]
    tipo_hist = TIPO_HISTORICO_POR_CATEGORIA_ACAO.get((cat, acao), f"OUTRAS_{cat}")
    cod_pront_int = int(pront) if pront.isdigit() else 0

    if cat == "SUBSTITUICAO_LEC":
        sub_pront = dados_dict.get("substituto_prontuario") or "—"
        sub_nome = dados_dict.get("substituto_nome") or "—"
        tipo_sub = dados_dict.get("tipo_substituto") or "LEC"
        tipo_sub_lbl = TIPOS_SUBSTITUTO_VALIDOS.get(tipo_sub, tipo_sub)
        vinc_pre_txt = (
            f" · Vinculada à {CATEGORIAS_VALIDAS.get(complementar_preexistente_obj.categoria, complementar_preexistente_obj.categoria)} pré-existente #{complementar_preexistente_obj.id}"
            if complementar_preexistente_obj
            else ""
        )
        proc_desc = obj.procedimento or "Sem procedimento agendado no AGHU"
        esp_desc = obj.especialidade or "—"
        detalhes_hist = (
            f"[Outras Solicitações · {cat_label}] Solicitou substituição (#{novo_id}): "
            f"Substituído #{pront} ({obj.nome_paciente}) | Procedimento: {proc_desc} ({esp_desc}) "
            f"➔ Substituto #{sub_pront} ({sub_nome}) [{tipo_sub_lbl}{vinc_pre_txt}]."
        )
    else:
        cir_d = dados_dict.get("cirurgia") if isinstance(dados_dict.get("cirurgia"), dict) else {}
        carater_lbl = cir_d.get("carater_atendimento_label") or ""
        unid_lbl = cir_d.get("unidade_cirurgica_nome") or ""
        dt_lbl = f"{cir_d.get('data_cirurgia') or ''} {cir_d.get('hora_inicio') or ''}".strip()
        ref_sub_txt = f"Ref. Substituição LEC #{substituicao_origem_obj.id}" if substituicao_origem_obj else ""
        extras_hist = " · ".join([x for x in [
            ref_sub_txt,
            f"Caráter: {carater_lbl}" if carater_lbl else "",
            f"Unidade: {unid_lbl}" if unid_lbl else "",
            f"Data/Hora: {dt_lbl}" if dt_lbl else "",
        ] if x])
        detalhes_hist = (
            f"[Outras Solicitações · {cat_label}] Solicitou inclusão (#{novo_id}) para o prontuário "
            f"#{pront} ({obj.nome_paciente}) — Especialidade: {obj.especialidade or '—'} · "
            f"Procedimento: {obj.procedimento or '—'}"
            + (f" · {extras_hist}" if extras_hist else "")
            + "."
        )

    await registrar_evento_historico(
        db=db,
        tipo=tipo_hist,
        origem_menu="Outras Solicitações",
        evento_tipo="SOLICITACAO",
        detalhes=detalhes_hist,
        status="PENDENTE",
        especialidade=obj.especialidade or cat_label,
        procedimento=obj.procedimento or cat_label,
        codigo_paciente=cod_pront_int,
        nome_paciente=obj.nome_paciente,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    await db.commit()
    return _serializar_outra_solicitacao(obj)


@router.put("/{solicitacao_id}", response_model=dict)
async def editar_outra_solicitacao(
    solicitacao_id: str,
    payload: OutraSolicitacaoUpdatePayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    res = await db.execute(select(OutraSolicitacao).where(OutraSolicitacao.id == solicitacao_id))
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")
    if obj.status != "PENDENTE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Apenas solicitações pendentes (ainda não aprovadas/rejeitadas) podem ser editadas.",
        )

    if payload.prontuario is not None and payload.prontuario.strip():
        pront = "".join(ch for ch in str(payload.prontuario) if ch.isdigit()) or payload.prontuario.strip()
        obj.prontuario = pront
    if payload.nome_paciente is not None and payload.nome_paciente.strip():
        obj.nome_paciente = payload.nome_paciente.strip()
    if payload.especialidade is not None:
        obj.especialidade = payload.especialidade.strip()
    if payload.procedimento is not None:
        obj.procedimento = payload.procedimento.strip()
    if payload.dados is not None:
        dados_anteriores = _parse_dados_json(obj.dados_json)
        dados_novos = dict(payload.dados)
        if obj.categoria == "SUBSTITUICAO_LEC":
            _validar_e_normalizar_substituicao_lec(dados_novos, dados_anteriores=dados_anteriores)
            old_comp_id = str(dados_anteriores.get("solicitacao_complementar_id") or "").strip()
            new_comp_id = str(dados_novos.get("solicitacao_complementar_id") or "").strip()
            if new_comp_id and dados_novos.get("tipo_substituto") in ("URGENCIA", "INTERNADO"):
                comp_edit_obj = await _validar_solicitacao_complementar_preexistente(
                    db=db,
                    comp_id=new_comp_id,
                    categoria_esperada=str(dados_novos["tipo_substituto"]),
                    substituto_prontuario=str(dados_novos.get("substituto_prontuario") or ""),
                )
                comp_edit_dados = _parse_dados_json(comp_edit_obj.dados_json)
                comp_edit_dados["substituicao_origem_id"] = obj.id
                comp_edit_dados["substituicao_predecessor_prontuario"] = obj.prontuario
                comp_edit_dados["substituicao_predecessor_nome"] = obj.nome_paciente
                comp_edit_obj.dados_json = json.dumps(comp_edit_dados, ensure_ascii=False)
            if old_comp_id and old_comp_id != new_comp_id:
                res_old_c = await db.execute(select(OutraSolicitacao).where(OutraSolicitacao.id == old_comp_id))
                old_c_obj = res_old_c.scalar_one_or_none()
                if old_c_obj:
                    old_c_dados = _parse_dados_json(old_c_obj.dados_json)
                    if old_c_dados.get("substituicao_origem_id") == obj.id:
                        old_c_dados.pop("substituicao_origem_id", None)
                        old_c_dados.pop("substituicao_predecessor_prontuario", None)
                        old_c_dados.pop("substituicao_predecessor_nome", None)
                        old_c_obj.dados_json = json.dumps(old_c_dados, ensure_ascii=False)
        elif obj.categoria in ("URGENCIA", "INTERNADO"):
            schema_ativo = await _obter_schema_formulario_ativo(db)
            resumo_derivado = _validar_e_enriquecer_inclusao_aghu(obj.categoria, dados_novos, schema_ativo)
            if resumo_derivado:
                if resumo_derivado.get("especialidade"):
                    obj.especialidade = resumo_derivado["especialidade"]
                if resumo_derivado.get("procedimento"):
                    obj.procedimento = resumo_derivado["procedimento"]
            # Preserva vínculo com Substituição LEC se já existir no registro original
            for k_vinc in ("substituicao_origem_id", "substituicao_predecessor_prontuario", "substituicao_predecessor_nome"):
                if not dados_novos.get(k_vinc) and dados_anteriores.get(k_vinc):
                    dados_novos[k_vinc] = dados_anteriores[k_vinc]
        obj.dados_json = json.dumps(dados_novos, ensure_ascii=False)

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    obj.data_atualizacao = now_str

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = _obter_perfil_executor_padrao(user_info, payload.perfil_executor)
    cat_label = CATEGORIAS_VALIDAS.get(obj.categoria, obj.categoria)
    tipo_hist = TIPO_HISTORICO_POR_CATEGORIA_ACAO.get((obj.categoria, obj.acao), f"OUTRAS_{obj.categoria}")
    cod_pront_int = int(obj.prontuario) if str(obj.prontuario).isdigit() else 0

    await registrar_evento_historico(
        db=db,
        tipo=tipo_hist,
        origem_menu="Outras Solicitações",
        evento_tipo="ALTERACAO",
        detalhes=(
            f"[Outras Solicitações · {cat_label}] Editou a solicitação pendente #{obj.id} "
            f"do prontuário #{obj.prontuario} ({obj.nome_paciente})."
        ),
        status="PENDENTE",
        especialidade=obj.especialidade or cat_label,
        procedimento=obj.procedimento or cat_label,
        codigo_paciente=cod_pront_int,
        nome_paciente=obj.nome_paciente,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    await db.commit()
    return _serializar_outra_solicitacao(obj)


@router.post("/{solicitacao_id}/responder", response_model=dict)
async def responder_outra_solicitacao(
    solicitacao_id: str,
    payload: OutraSolicitacaoResponderPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    _verificar_permissao_outras_solicitacoes(user_info)
    res = await db.execute(select(OutraSolicitacao).where(OutraSolicitacao.id == solicitacao_id))
    obj = res.scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação não encontrada.")
    if obj.status != "PENDENTE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Esta solicitação já foi concluída.")

    decisao = (payload.decisao or "").strip().upper()
    if decisao not in ("APROVAR", "REJEITAR"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Decisão deve ser APROVAR ou REJEITAR.")

    justificativa = (payload.justificativa or "").strip()
    if decisao == "REJEITAR" and not justificativa:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Informe o motivo da rejeição.")

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = _obter_perfil_executor_padrao(user_info, payload.perfil_executor)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    obj.status = "APROVADA" if decisao == "APROVAR" else "REJEITADA"
    obj.usuario_resposta = username
    obj.perfil_resposta = perfil_exec
    obj.data_resposta = now_str
    obj.justificativa_resposta = justificativa

    cat_label = CATEGORIAS_VALIDAS.get(obj.categoria, obj.categoria)
    tipo_hist = TIPO_HISTORICO_POR_CATEGORIA_ACAO.get((obj.categoria, obj.acao), f"OUTRAS_{obj.categoria}")
    cod_pront_int = int(obj.prontuario) if str(obj.prontuario).isdigit() else 0
    verbo = "Aprovou" if decisao == "APROVAR" else "Rejeitou"
    acao_txt = "exclusão" if obj.acao == "EXCLUSAO" else ("substituição" if obj.acao == "SUBSTITUICAO" else "inclusão")

    await registrar_evento_historico(
        db=db,
        tipo=tipo_hist,
        origem_menu="Outras Solicitações",
        evento_tipo="RESPOSTA",
        detalhes=(
            f"{verbo} a solicitação #{obj.id} ({cat_label} — {acao_txt}) para o prontuário "
            f"#{obj.prontuario} ({obj.nome_paciente})."
            + (f" Justificativa: {justificativa}" if justificativa else "")
        ),
        status="APROVADO" if decisao == "APROVAR" else "REJEITADO",
        especialidade=obj.especialidade or cat_label,
        procedimento=obj.procedimento or cat_label,
        codigo_paciente=cod_pront_int,
        nome_paciente=obj.nome_paciente,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    await db.commit()
    return _serializar_outra_solicitacao(obj)


@router.post("/{solicitacao_id}/solicitar-exclusao", response_model=dict)
async def solicitar_exclusao_outra_solicitacao(
    solicitacao_id: str,
    payload: OutraSolicitacaoExclusaoPayload,
    db: AsyncSession = Depends(get_app_db_session),
    user_info: dict = Depends(auth_handler.decode_token),
):
    """Permite solicitar exclusão (gerando alerta pendente) exclusivamente para uma solicitação anteriormente APROVADA."""
    _verificar_permissao_outras_solicitacoes(user_info)
    res = await db.execute(select(OutraSolicitacao).where(OutraSolicitacao.id == solicitacao_id))
    orig = res.scalar_one_or_none()
    if not orig:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Solicitação original não encontrada.")
    if orig.acao == "EXCLUSAO":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Não é possível solicitar exclusão de uma solicitação de exclusão.")
    if orig.status != "APROVADA":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A solicitação de exclusão só é permitida para solicitações previamente aprovadas.",
        )

    res_dup = await db.execute(
        select(OutraSolicitacao).where(
            OutraSolicitacao.solicitacao_origem_id == orig.id,
            OutraSolicitacao.acao == "EXCLUSAO",
            OutraSolicitacao.status.in_(["PENDENTE", "APROVADA"]),
        )
    )
    if res_dup.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe uma solicitação de exclusão pendente ou aprovada para este registro.",
        )

    justificativa = (payload.justificativa or "").strip()
    if not justificativa:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Informe o motivo da solicitação de exclusão.")

    username = str(user_info.get("username") or user_info.get("sub") or "admin").strip()
    perfil_exec = _obter_perfil_executor_padrao(user_info, payload.perfil_executor)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    novo_id = str(uuid.uuid4())[:8]

    dados_orig = _parse_dados_json(orig.dados_json)
    dados_exc = {
        **dados_orig,
        "motivo_exclusao": justificativa,
        "solicitacao_origem_id": orig.id,
    }

    exc_obj = OutraSolicitacao(
        id=novo_id,
        categoria=orig.categoria,
        acao="EXCLUSAO",
        status="PENDENTE",
        prontuario=orig.prontuario,
        nome_paciente=orig.nome_paciente,
        especialidade=orig.especialidade,
        procedimento=orig.procedimento,
        solicitacao_origem_id=orig.id,
        usuario_solicitante=username,
        perfil_solicitante=perfil_exec,
        data_criacao=now_str,
        dados_json=json.dumps(dados_exc, ensure_ascii=False),
    )
    db.add(exc_obj)

    cat_label = CATEGORIAS_VALIDAS.get(orig.categoria, orig.categoria)
    tipo_hist = TIPO_HISTORICO_POR_CATEGORIA_ACAO.get((orig.categoria, "EXCLUSAO"), f"OUTRAS_EXCLUSAO_{orig.categoria}")
    cod_pront_int = int(orig.prontuario) if str(orig.prontuario).isdigit() else 0

    await registrar_evento_historico(
        db=db,
        tipo=tipo_hist,
        origem_menu="Outras Solicitações",
        evento_tipo="SOLICITACAO",
        detalhes=(
            f"[Outras Solicitações · {cat_label}] Solicitou exclusão (#{novo_id}) referente à solicitação aprovada "
            f"#{orig.id} do prontuário #{orig.prontuario} ({orig.nome_paciente}). Motivo: {justificativa}"
        ),
        status="PENDENTE",
        especialidade=orig.especialidade or cat_label,
        procedimento=orig.procedimento or cat_label,
        codigo_paciente=cod_pront_int,
        nome_paciente=orig.nome_paciente,
        perfil_executor=perfil_exec,
        usuario=username,
    )

    await db.commit()
    return _serializar_outra_solicitacao(exc_obj)
