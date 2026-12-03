import os
from datetime import datetime, timezone
from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ..auth.auth import auth_handler
from ..version import (
    VERSION,
    APP_NAME,
    SYSTEM_TITLE,
    LAST_UPDATE,
    ORGANIZATION,
    DEPARTMENT,
)

router = APIRouter(prefix="/api", tags=["Health & Monitoring"])


@router.get(
    "/health",
    summary="Health Check Endpoint",
    description="Verifica a saúde do servidor FastAPI, versão, usuários ativos na janela de 15 minutos e conexões ativas com os bancos de dados.",
)
async def health_check(request: Request):
    """
    Retorna o estado de saúde da aplicação, versão, usuários ativos nos últimos 15 minutos
    e testa conexões de banco com 'SELECT 1'.
    - healthy (HTTP 200): app_db conectado e aghu_postgres conectado (ou provedor AGHU desativado).
    - degraded (HTTP 503): app_db conectado, porém aghu_postgres indisponível/não configurado.
    - unhealthy (HTTP 503): app_db falhou ou não inicializado.
    """
    db_status = {}
    app_db_ok = True
    aghu_db_ok = False

    # 1. Checar banco principal / local (app_db)
    try:
        if hasattr(request.app.state, "app_db") and request.app.state.app_db:
            async with request.app.state.app_db.async_session_maker() as session:
                await session.execute(text("SELECT 1"))
            db_status["app_db"] = "connected"
        else:
            db_status["app_db"] = "not_initialized"
            app_db_ok = False
    except Exception as e:
        db_status["app_db"] = f"error: {str(e)}"
        app_db_ok = False

    # 2. Checar banco secundário (AGHU / PostgreSQL, se existir no projeto)
    if hasattr(request.app.state, "aghu_db") and request.app.state.aghu_db:
        try:
            async with request.app.state.aghu_db.async_session_maker() as session:
                await session.execute(text("SELECT 1"))
            db_status["aghu_postgres"] = "connected"
            aghu_db_ok = True
        except Exception as e:
            db_status["aghu_postgres"] = f"error: {str(e)}"
    else:
        db_status["aghu_postgres"] = "disabled_or_not_configured"

    # 3. Avaliar status geral considerando PACIENTE_PROVIDER_TYPE
    aghu_required = os.getenv("PACIENTE_PROVIDER_TYPE", "POSTGRES").strip().upper() == "POSTGRES"
    if not app_db_ok:
        overall_status = "unhealthy"
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif aghu_required and not aghu_db_ok:
        overall_status = "degraded"
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        overall_status = "healthy"
        status_code = status.HTTP_200_OK

    # 4. Contar usuários ativos na janela deslizante dos últimos 15 minutos
    active_users = 0
    try:
        active_users = auth_handler.get_active_users_count()
    except Exception:
        active_users = 0

    response_payload = {
        "status": overall_status,
        "app_name": APP_NAME,
        "system_title": SYSTEM_TITLE,
        "version": VERSION,
        "last_update": LAST_UPDATE,
        "organization": ORGANIZATION,
        "department": DEPARTMENT,
        "active_users": active_users,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "databases": db_status,
    }

    return JSONResponse(content=response_payload, status_code=status_code)
