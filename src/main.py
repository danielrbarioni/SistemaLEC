from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv()

from sqlalchemy import text
from .resources.database import DatabaseManager, Base
from .models.paciente import Paciente
from .models.solicitacao import Solicitacao
from .models.status_local import StatusLocal
from .models.refresh_token import RefreshToken
from .models.user import User
from .models.profile import Profile
from .models.diagnostico_lec import DiagnosticoLec
from .models.navegacao_config import NavegacaoConfig, NavegacaoClassificacao
from .models.outra_solicitacao import OutraSolicitacao

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting up Sistema LEC application...")

    # Initialize AGHU DB Manager and store in app.state
    aghu_dsn = os.getenv("POSTGRES_DSN")
    if aghu_dsn:
        app.state.aghu_db = DatabaseManager(aghu_dsn)
        print("AGHU PostgreSQL connection pool initialized.")
    else:
        print("WARNING: POSTGRES_DSN not found. Skipping AGHU DB initialization.")

    # Initialize App DB Manager (SQLite) and store in app.state
    app_dsn = os.getenv("SQLITE_DSN")
    if not app_dsn:
        raise ValueError("SQLITE_DSN not found in environment variables.")
    app.state.app_db = DatabaseManager(app_dsn)
    print("App SQLite connection pool initialized.")

    async with app.state.app_db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        try:
            await conn.execute(text("ALTER TABLE solicitacoes ADD COLUMN usuario TEXT;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE solicitacoes ADD COLUMN origem_menu TEXT;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE pacientes ADD COLUMN lateralidade TEXT DEFAULT 'Indefinida';"))
            await conn.execute(text("UPDATE pacientes SET lateralidade = 'Indefinida' WHERE lateralidade IS NULL;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE solicitacoes ADD COLUMN lateralidade TEXT DEFAULT 'Indefinida';"))
            await conn.execute(text("UPDATE solicitacoes SET lateralidade = 'Indefinida' WHERE lateralidade IS NULL;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE solicitacoes ADD COLUMN especialidade_anterior TEXT;"))
        except Exception:
            pass
        try:
            await conn.execute(text("ALTER TABLE solicitacoes ADD COLUMN procedimento_alvo_id TEXT;"))
        except Exception:
            pass

        # Migração segura e unificação de CIRURGIA GERAL -> GERAL
        from .helpers.database_migration_helper import migrate_cirurgia_geral_to_geral, migrate_bucomaxilofacial_medico_to_dentista, ensure_diagnosticos_lec_table
        await migrate_cirurgia_geral_to_geral(conn)
        await migrate_bucomaxilofacial_medico_to_dentista(conn)
        await ensure_diagnosticos_lec_table(conn)

    print("App SQLite tables checked/created/migrated.")

    yield

    # Shutdown
    print("Shutting down...")
    if hasattr(app.state, 'aghu_db') and app.state.aghu_db:
        await app.state.aghu_db.close_connection()
        print("AGHU PostgreSQL connection pool closed.")
    if hasattr(app.state, 'app_db') and app.state.app_db:
        await app.state.app_db.close_connection()
        print("App SQLite connection pool closed.")

from .version import VERSION, APP_NAME

app = FastAPI(
    title=APP_NAME,
    description="Aplicação Backend monolítica (API REST) em Python/FastAPI, com foco em acesso e agregação de dados heterogêneos.",
    version=VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve o frontend Vue 3 empacotado
app.mount("/assets", StaticFiles(directory="src/static/dist/assets"), name="assets")
# Outros arquivos estáticos na raiz do dist (como favicon.ico)
app.mount("/static", StaticFiles(directory="src/static/dist"), name="static")

# Placeholder para incluir os roteadores da API
from .routers import health, paciente, auth, admin, aih, bpa, material, solicitacao, perfil, usuario, categorizacao_profissional, navegacao, outras_solicitacoes
app.include_router(health.router)
app.include_router(paciente.router)
app.include_router(paciente.especialidade_router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(aih.router)
app.include_router(bpa.router)
app.include_router(material.router)
app.include_router(solicitacao.router)
app.include_router(solicitacao.pacientes_status_router)
app.include_router(perfil.router)
app.include_router(usuario.router)
app.include_router(categorizacao_profissional.router)
app.include_router(navegacao.router)
app.include_router(outras_solicitacoes.router)


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """
    Serve o arquivo index.html para todas as rotas que não são da API ou arquivos estáticos.
    Isso é necessário para que o roteamento do Vue (SPA) funcione.
    """
    # Se a rota começa com 'api', deixa o roteador do FastAPI lidar
    if full_path.startswith("api"):
        raise HTTPException(status_code=404, detail="API route not found")
    
    # Verifica se o arquivo existe na pasta dist (como favicon.svg, etc.)
    dist_file_path = os.path.join("src", "static", "dist", full_path)
    if os.path.isfile(dist_file_path):
        return FileResponse(dist_file_path, headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})
        
    index_path = os.path.join("src", "static", "dist", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})
    return {"error": "Frontend build not found"}

# Exemplo:
# from .routers import aih, bpa, material
# app.include_router(aih.router)
# app.include_router(bpa.router)
# app.include_router(material.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
