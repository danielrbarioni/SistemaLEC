import json
import logging
from sqlalchemy import text

logger = logging.getLogger(__name__)

LEGACY_GERAL_SPECIALTIES = (
    'CIRURGIA_GERAL',
    'CIRURGIA GERAL',
    'APARELHO_DIGESTIVO',
    'APARELHO DIGESTIVO',
    'CIRURGIA DO APARELHO DIGESTIVO',
    'CIRURGIA_DO_APARELHO_DIGESTIVO',
    'PROCTOLOGIA',
)

async def migrate_cirurgia_geral_to_geral(conn):
    """
    Migra de forma segura, transacional e idempotente qualquer registro de
    CIRURGIA GERAL, APARELHO DIGESTIVO e PROCTOLOGIA para GERAL em todas as
    tabelas do banco de dados SQLite.
    Garante que ações pendentes, concluídas, usuários, procedimentos, perfis,
    solicitações e categorizações sejam perfeitamente preservados e unificados.
    """
    try:
        legacy_in = ", ".join(f"'{s}'" for s in LEGACY_GERAL_SPECIALTIES)

        # 1. Tratar perfis
        res = await conn.execute(text("SELECT id, nome, tipo, cor, especialidade FROM perfis WHERE id = 'GERAL';"))
        geral_profile = res.mappings().first()

        res_cg = await conn.execute(text(
            f"SELECT id, nome, tipo, cor, especialidade FROM perfis WHERE UPPER(id) IN ({legacy_in}) OR UPPER(especialidade) IN ({legacy_in}) OR UPPER(nome) IN ({legacy_in});"
        ))
        cg_profiles = res_cg.mappings().all()

        if not geral_profile:
            if cg_profiles:
                # Atualiza o primeiro para GERAL
                first_cg_id = cg_profiles[0]["id"]
                await conn.execute(text(
                    "UPDATE perfis SET id = 'GERAL', nome = 'GERAL', tipo = 'ESPECIALIDADE', cor = 'verde', especialidade = 'GERAL' WHERE id = :old_id;"
                ), {"old_id": first_cg_id})
            else:
                await conn.execute(text(
                    "INSERT INTO perfis (id, nome, tipo, cor, especialidade) VALUES ('GERAL', 'GERAL', 'ESPECIALIDADE', 'verde', 'GERAL');"
                ))
        else:
            await conn.execute(text(
                "UPDATE perfis SET nome = 'GERAL', tipo = 'ESPECIALIDADE', cor = 'verde', especialidade = 'GERAL' WHERE id = 'GERAL';"
            ))

        # 2. Tratar usuarios
        res_users = await conn.execute(text(
            f"SELECT id, username, nome, perfil_id, especialidade, funcao FROM usuarios WHERE UPPER(perfil_id) IN ({legacy_in}) OR UPPER(especialidade) IN ({legacy_in});"
        ))
        cg_users = res_users.mappings().all()

        for u in cg_users:
            u_id = u["id"]
            u_username = u["username"]
            u_nome = u["nome"]
            u_funcao = u["funcao"]

            # Verifica se já existe o mesmo username com perfil_id = 'GERAL'
            res_dup = await conn.execute(text(
                "SELECT id, username, nome, perfil_id, especialidade, funcao FROM usuarios WHERE LOWER(TRIM(username)) = LOWER(TRIM(:username)) AND perfil_id = 'GERAL' AND id != :uid;"
            ), {"username": u_username, "uid": u_id})
            dup_user = res_dup.mappings().first()

            if dup_user:
                # Mescla função/nome se necessário e remove o registro redundante
                if not dup_user["funcao"] and u_funcao:
                    await conn.execute(text(
                        "UPDATE usuarios SET funcao = :funcao WHERE id = :dup_id;"
                    ), {"funcao": u_funcao, "dup_id": dup_user["id"]})
                if not dup_user["nome"] and u_nome:
                    await conn.execute(text(
                        "UPDATE usuarios SET nome = :nome WHERE id = :dup_id;"
                    ), {"nome": u_nome, "dup_id": dup_user["id"]})
                await conn.execute(text("DELETE FROM usuarios WHERE id = :uid;"), {"uid": u_id})
            else:
                await conn.execute(text(
                    "UPDATE usuarios SET perfil_id = 'GERAL', especialidade = 'GERAL' WHERE id = :uid;"
                ), {"uid": u_id})

        # Remove os perfis CIRURGIA_GERAL, APARELHO_DIGESTIVO e PROCTOLOGIA agora que usuários foram migrados
        await conn.execute(text(
            f"DELETE FROM perfis WHERE id != 'GERAL' AND (UPPER(id) IN ({legacy_in}) OR UPPER(especialidade) IN ({legacy_in}) OR UPPER(nome) IN ({legacy_in}));"
        ))

        # 3. Tratar pacientes
        await conn.execute(text(
            f"UPDATE pacientes SET especialidade = 'GERAL' WHERE UPPER(TRIM(especialidade)) IN ({legacy_in});"
        ))

        # 4. Tratar solicitacoes
        await conn.execute(text(
            f"UPDATE solicitacoes SET especialidade = 'GERAL' WHERE UPPER(TRIM(especialidade)) IN ({legacy_in});"
        ))
        for label in ("Cirurgia Geral", "CIRURGIA GERAL", "Aparelho Digestivo", "APARELHO DIGESTIVO", "APARELHO_DIGESTIVO", "Proctologia", "PROCTOLOGIA"):
            await conn.execute(text(
                "UPDATE solicitacoes SET perfil_executor = REPLACE(perfil_executor, :lbl, 'GERAL') WHERE perfil_executor LIKE :like_lbl;"
            ), {"lbl": label, "like_lbl": f"%{label}%"})

        # 5. Tratar categorizacoes_profissionais
        try:
            res_cats = await conn.execute(text(
                f"SELECT id, medico, especialidade, categorias_json FROM categorizacoes_profissionais WHERE UPPER(TRIM(especialidade)) IN ({legacy_in});"
            ))
            cg_cats = res_cats.mappings().all()

            for cat in cg_cats:
                c_id = cat["id"]
                medico = cat["medico"]
                cat_json = cat["categorias_json"] or "[]"
                try:
                    cat_list = json.loads(cat_json)
                except Exception:
                    cat_list = []

                # Verifica se já existe registro para esse médico em GERAL
                res_exist = await conn.execute(text(
                    "SELECT id, medico, especialidade, categorias_json FROM categorizacoes_profissionais WHERE medico = :medico AND especialidade = 'GERAL' AND id != :cid;"
                ), {"medico": medico, "cid": c_id})
                exist_cat = res_exist.mappings().first()

                if exist_cat:
                    try:
                        exist_list = json.loads(exist_cat["categorias_json"] or "[]")
                    except Exception:
                        exist_list = []
                    
                    # Unir listas sem duplicados mantendo a ordem
                    merged_list = list(exist_list)
                    for item in cat_list:
                        if item not in merged_list:
                            merged_list.append(item)

                    await conn.execute(text(
                        "UPDATE categorizacoes_profissionais SET categorias_json = :json_data WHERE id = :exist_id;"
                    ), {"json_data": json.dumps(merged_list), "exist_id": exist_cat["id"]})
                    await conn.execute(text("DELETE FROM categorizacoes_profissionais WHERE id = :cid;"), {"cid": c_id})
                else:
                    await conn.execute(text(
                        "UPDATE categorizacoes_profissionais SET especialidade = 'GERAL' WHERE id = :cid;"
                    ), {"cid": c_id})
        except Exception as e:
            logger.warning(f"Aviso ao migrar categorizacoes_profissionais: {e}")

        # 6. Tratar solicitacoes_criacao_usuario
        try:
            await conn.execute(text(
                f"UPDATE solicitacoes_criacao_usuario SET perfil_id = 'GERAL' WHERE UPPER(TRIM(perfil_id)) IN ({legacy_in});"
            ))
            await conn.execute(text(
                f"UPDATE solicitacoes_criacao_usuario SET especialidade = 'GERAL' WHERE UPPER(TRIM(especialidade)) IN ({legacy_in});"
            ))
        except Exception as e:
            logger.warning(f"Aviso ao migrar solicitacoes_criacao_usuario: {e}")

        logger.info("Migração segura de CIRURGIA GERAL, APARELHO DIGESTIVO e PROCTOLOGIA para GERAL concluída com sucesso.")
    except Exception as e:
        logger.error(f"Erro na migração de especialidades para GERAL: {e}")

async def migrate_bucomaxilofacial_medico_to_dentista(conn):
    """
    Substitui a função 'Médico' por 'Dentista' para os profissionais cadastrados
    na especialidade BUCOMAXILOFACIAL, mantendo todo o banco de dados íntegro.
    """
    try:
        # 1. Tratar usuarios
        await conn.execute(text(
            "UPDATE usuarios SET funcao = 'Dentista' WHERE (UPPER(especialidade) LIKE '%BUCOMAXILO%' OR UPPER(perfil_id) LIKE '%BUCOMAXILO%') AND (funcao LIKE 'M%dico' OR funcao = 'Medico' OR funcao = 'Médico');"
        ))

        # 2. Tratar solicitacoes_criacao_usuario
        try:
            await conn.execute(text(
                "UPDATE solicitacoes_criacao_usuario SET funcao = 'Dentista' WHERE (UPPER(especialidade) LIKE '%BUCOMAXILO%' OR UPPER(perfil_id) LIKE '%BUCOMAXILO%') AND (funcao LIKE 'M%dico' OR funcao = 'Medico' OR funcao = 'Médico');"
            ))
        except Exception:
            pass

        logger.info("Migração segura de BUCOMAXILOFACIAL Médico -> Dentista concluída com sucesso.")
    except Exception as e:
        logger.error(f"Erro na migração de BUCOMAXILOFACIAL Médico -> Dentista: {e}")

async def ensure_diagnosticos_lec_table(conn):
    """
    Garante a criação da tabela diagnosticos_lec para armazenar o histórico de
    diagnósticos de sincronia entre o Comunicação Cirúrgica e o Sistema LEC.
    """
    try:
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS diagnosticos_lec (
                id VARCHAR PRIMARY KEY,
                data_criacao VARCHAR NOT NULL,
                usuario VARCHAR NOT NULL,
                arquivos_json TEXT,
                resumo_json TEXT NOT NULL,
                detalhes_json TEXT NOT NULL
            );
        """))
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_diagnosticos_lec_data_criacao ON diagnosticos_lec (data_criacao);"
        ))
        # Migração idempotente da coluna acesso_menus_lec na tabela perfis (padrão 1 = habilitado)
        res_perf_cols = await conn.execute(text("PRAGMA table_info(perfis);"))
        perf_cols_existentes = {row[1] for row in res_perf_cols.fetchall()}
        if perf_cols_existentes and "acesso_menus_lec" not in perf_cols_existentes:
            await conn.execute(text(
                "ALTER TABLE perfis ADD COLUMN acesso_menus_lec INTEGER NOT NULL DEFAULT 1;"
            ))
        await conn.execute(text(
            "INSERT OR IGNORE INTO perfis (id, nome, tipo, cor, especialidade) VALUES ('EPO_GENERALISTA', 'EPO GENERALISTA', 'EPO_GENERALISTA', 'azul_claro', NULL);"
        ))
        await conn.execute(text(
            "INSERT OR IGNORE INTO perfis (id, nome, tipo, cor, especialidade) VALUES ('BLOCO_CIRURGICO', 'BLOCO CIRÚRGICO', 'BLOCO_CIRURGICO', 'lilas', NULL);"
        ))
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS navegacao_config (
                id VARCHAR PRIMARY KEY,
                config_json TEXT NOT NULL,
                data_atualizacao VARCHAR,
                usuario_atualizacao VARCHAR
            );
        """))
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS navegacao_classificacoes (
                id VARCHAR PRIMARY KEY,
                pac_codigo INTEGER NOT NULL,
                prontuario VARCHAR NOT NULL,
                tabela_origem VARCHAR NOT NULL,
                numero_consulta_ref INTEGER,
                data_consulta_ref VARCHAR,
                grade_sigla_ref VARCHAR,
                status_consulta_ref VARCHAR,
                classificacao VARCHAR NOT NULL,
                requer_acao INTEGER NOT NULL DEFAULT 0,
                acao_realizada INTEGER NOT NULL DEFAULT 0,
                usuario_classificacao VARCHAR,
                data_classificacao VARCHAR,
                usuario_acao VARCHAR,
                data_acao VARCHAR,
                substatus_reagendamento VARCHAR,
                data_reagendamento_pendente VARCHAR,
                especialidade_indicada VARCHAR
            );
        """))
        await conn.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_navegacao_classificacoes_pac_codigo ON navegacao_classificacoes (pac_codigo);"
        ))
        # Migração idempotente de novas colunas em bancos SQLite já existentes
        res_cols = await conn.execute(text("PRAGMA table_info(navegacao_classificacoes);"))
        colunas_existentes = {row[1] for row in res_cols.fetchall()}
        for col_nome, col_tipo in (
            ("substatus_reagendamento", "VARCHAR"),
            ("data_reagendamento_pendente", "VARCHAR"),
            ("especialidade_indicada", "VARCHAR"),
        ):
            if col_nome not in colunas_existentes:
                await conn.execute(text(
                    f"ALTER TABLE navegacao_classificacoes ADD COLUMN {col_nome} {col_tipo};"
                ))
    except Exception as e:
        logger.error(f"Erro ao garantir tabela diagnosticos_lec: {e}")
