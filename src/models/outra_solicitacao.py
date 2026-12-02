from sqlalchemy import Column, String, Text
from ..resources.database import Base


class OutraSolicitacao(Base):
    __tablename__ = "outras_solicitacoes"

    id = Column(String, primary_key=True, index=True)
    categoria = Column(String, nullable=False, index=True)  # URGENCIA | INTERNADO | SUBSTITUICAO_LEC
    acao = Column(String, nullable=False, default="INCLUSAO")  # INCLUSAO | SUBSTITUICAO | EXCLUSAO
    status = Column(String, nullable=False, default="PENDENTE", index=True)  # PENDENTE | APROVADA | REJEITADA | CANCELADA

    prontuario = Column(String, nullable=False, index=True)
    nome_paciente = Column(String, nullable=False)
    especialidade = Column(String, nullable=True)
    procedimento = Column(String, nullable=True)

    # Para solicitações de EXCLUSAO vinculadas a uma solicitação anteriormente APROVADA
    solicitacao_origem_id = Column(String, nullable=True, index=True)

    # Metadados de criação e edição
    usuario_solicitante = Column(String, nullable=True)
    perfil_solicitante = Column(String, nullable=True)
    data_criacao = Column(String, nullable=False)
    data_atualizacao = Column(String, nullable=True)

    # Metadados de resposta (Aprovar / Rejeitar)
    usuario_resposta = Column(String, nullable=True)
    perfil_resposta = Column(String, nullable=True)
    data_resposta = Column(String, nullable=True)
    justificativa_resposta = Column(Text, nullable=True)

    # Payload estruturado extensível (campos de Urgência/Internado ou Predecessor/Procedimento/Substituto da Substituição LEC)
    dados_json = Column(Text, nullable=False, default="{}")
