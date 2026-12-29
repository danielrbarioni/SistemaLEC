from sqlalchemy import Column, String, Text
from ..resources.database import Base


class SuporteSolicitacao(Base):
    __tablename__ = "suporte_solicitacoes"

    id = Column(String, primary_key=True, index=True)
    perfil_origem_id = Column(String, nullable=False, index=True)
    perfil_origem_nome = Column(String, nullable=False)
    perfil_origem_tipo = Column(String, nullable=False)
    especialidade_origem = Column(String, nullable=True)
    usuario_solicitante = Column(String, nullable=False)
    perfil_destino = Column(String, nullable=False, index=True)  # ADMIN | GESTAO_LEC
    mensagem = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="PENDENTE", index=True)  # PENDENTE | ATENDIDA | NAO_ATENDIDA
    data_criacao = Column(String, nullable=False)
    usuario_resposta = Column(String, nullable=True)
    perfil_resposta = Column(String, nullable=True)
    data_resposta = Column(String, nullable=True)
    comentario_resposta = Column(Text, nullable=True)
    transferencias_json = Column(Text, nullable=True)
    historico_solicitacao_id = Column(String, nullable=True)
