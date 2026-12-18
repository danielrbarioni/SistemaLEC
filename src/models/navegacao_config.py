from sqlalchemy import Column, Integer, String, Text
from ..resources.database import Base


class NavegacaoConfig(Base):
    __tablename__ = "navegacao_config"

    id = Column(String, primary_key=True, index=True)
    config_json = Column(Text, nullable=False)
    data_atualizacao = Column(String, nullable=True)
    usuario_atualizacao = Column(String, nullable=True)


class NavegacaoClassificacao(Base):
    __tablename__ = "navegacao_classificacoes"

    id = Column(String, primary_key=True, index=True)  # f"{pac_codigo}:{tabela_origem}"
    pac_codigo = Column(Integer, nullable=False, index=True)
    prontuario = Column(String, nullable=False, index=True)
    tabela_origem = Column(String, nullable=False, index=True)  # T1_2, T2, T3_2, T4
    numero_consulta_ref = Column(Integer, nullable=True)
    data_consulta_ref = Column(String, nullable=True)
    grade_sigla_ref = Column(String, nullable=True)
    status_consulta_ref = Column(String, nullable=True)
    classificacao = Column(String, nullable=False)
    requer_acao = Column(Integer, nullable=False, default=0)
    acao_realizada = Column(Integer, nullable=False, default=0)
    usuario_classificacao = Column(String, nullable=True)
    data_classificacao = Column(String, nullable=True)
    usuario_acao = Column(String, nullable=True)
    data_acao = Column(String, nullable=True)
    substatus_reagendamento = Column(String, nullable=True)  # FUTURO | IMEDIATO | SOLICITADO (para REAGENDAR_EPO / REAGENDAR_APA)
    data_reagendamento_pendente = Column(String, nullable=True)  # data/hora em que foi solicitado o reagendamento imediato
    especialidade_indicada = Column(String, nullable=True)  # especialidade cirúrgica opcional indicada ao enviar para 2. Reagendamento imediato


class NavegacaoObservacao(Base):
    __tablename__ = "navegacao_observacoes"

    id = Column(String, primary_key=True, index=True)
    pac_codigo = Column(Integer, nullable=False, index=True)
    prontuario = Column(String, nullable=False, index=True)
    tabela_origem = Column(String, nullable=False, index=True)  # T1_1, T1_2, T2, T3_1, T3_2, T4
    numero_consulta_ref = Column(Integer, nullable=True)
    data_consulta_ref = Column(String, nullable=True)
    texto = Column(Text, nullable=False)
    status = Column(String, nullable=False, index=True, default="VIGENTE")  # VIGENTE | ENCERRADA
    usuario_criacao = Column(String, nullable=True)
    perfil_criacao = Column(String, nullable=True)
    data_criacao = Column(String, nullable=False, index=True)
    data_encerramento = Column(String, nullable=True)
    usuario_encerramento = Column(String, nullable=True)
    motivo_encerramento = Column(String, nullable=True)


class NavegacaoEstadoPaciente(Base):
    __tablename__ = "navegacao_estado_paciente"

    pac_codigo = Column(Integer, primary_key=True, index=True)
    prontuario = Column(String, nullable=False, index=True)
    tabela_atual = Column(String, nullable=False, index=True)  # T1_1, T1_2, T2, T3_1, T3_2, T4
    numero_consulta = Column(Integer, nullable=True)
    data_consulta = Column(String, nullable=True)
    grade_sigla = Column(String, nullable=True)
    status_consulta = Column(String, nullable=True)
    atualizado_em = Column(String, nullable=False)


class NavegacaoTransicaoAghu(Base):
    __tablename__ = "navegacao_transicoes_aghu"

    id = Column(String, primary_key=True, index=True)
    pac_codigo = Column(Integer, nullable=False, index=True)
    prontuario = Column(String, nullable=False, index=True)
    tabela_origem = Column(String, nullable=True)
    tabela_destino = Column(String, nullable=False)
    numero_consulta = Column(Integer, nullable=True)
    data_consulta = Column(String, nullable=True)
    grade_sigla = Column(String, nullable=True)
    grade_nome = Column(String, nullable=True)
    status_consulta = Column(String, nullable=True)
    data_deteccao = Column(String, nullable=False, index=True)
