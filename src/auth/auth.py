import os
import jwt
import time
from ldap3 import Server, Connection, ALL, SUBTREE, SIMPLE
import re
import secrets
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
import sqlite3
import hashlib

from ..resources.database import get_app_db_session
from ..models.refresh_token import RefreshToken

load_dotenv()

def verify_password(password: str, hashed: str) -> bool:
    """
    Verifica se a senha coincide com o hash PBKDF2.
    """
    try:
        salt, key_hex = hashed.split(":")
        pbkdf2 = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return pbkdf2.hex() == key_hex
    except Exception:
        return False

# --- Configurações --- 
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_EXP_HOURS = int(os.getenv("JWT_EXP_HOURS", 24))
REFRESH_TOKEN_EXP_DAYS = int(os.getenv("REFRESH_TOKEN_EXP_DAYS", 30))
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")

# --- Interface e Implementações de Provedor de Autenticação ---

class AuthProviderInterface(ABC):
    """Interface para provedores de autenticação."""
    @abstractmethod
    def authenticate_user(self, username, password) -> dict:
        pass

class MockAuthProvider(AuthProviderInterface):
    """Provedor de autenticação mock para desenvolvimento offline."""
    def authenticate_user(self, username, password) -> dict:
        print("--- Using Mock Authentication ---")
        if username == "admin" and password == "admin":
            print(f"Authentication successful for mock user: {username}")
            # O nome do grupo que o frontend usa para identificar administradores
            admin_group = "GLO-SEC-HCPE-SETISD"
            return {
                "username": "admin",
                "displayName": ["Mock Admin"],
                "groups": [admin_group, "Users"],
                "email": "admin@mock.com"
            }
        else:
            print(f"Authentication failed for mock user: {username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail="Invalid mock credentials"
            )

class ActiveDirectoryAuthProvider(AuthProviderInterface):
    """Provedor de autenticação real usando LDAP/Active Directory (ldap3)."""
    def __init__(self):
        self.ad_url = os.getenv("AD_URL")
        self.ad_basedn = os.getenv("AD_BASEDN")
        self.ad_bind_user = os.getenv("AD_BIND_USER")
        self.ad_bind_password = os.getenv("AD_BIND_PASSWORD")
        if not self.ad_url or not self.ad_basedn:
            raise RuntimeError("Active Directory is not configured. Check .env file.")

    def authenticate_user(self, username, password) -> dict:
        print(f"--- Starting AD Authentication (ldap3) for user: {username} ---")
        try:
            server = Server(self.ad_url, get_info=ALL)
            user_bind_dn = f"EBSERHNET\\{username}"
            
            # Autenticação inicial (Bind)
            conn = Connection(server, user=user_bind_dn, password=password, authentication=SIMPLE, check_names=True, raise_exceptions=True)
            conn.bind()

            # Se chegamos aqui, o bind foi bem sucedido.
            # Agora buscamos informações do usuário e seus grupos.
            search_conn = conn
            if self.ad_bind_user and self.ad_bind_password:
                try:
                    # Opcional: usar um usuário de serviço para buscas se o usuário logado tiver restrições
                    service_conn = Connection(server, user=self.ad_bind_user, password=self.ad_bind_password, authentication=SIMPLE, check_names=True, raise_exceptions=True)
                    service_conn.bind()
                    search_conn = service_conn
                except Exception as e:
                    print(f"WARNING: Failed to bind service account {self.ad_bind_user}: {e}. Falling back to user connection for search.")
                    search_conn = conn

            search_filter = f"(&(objectClass=user)(sAMAccountName={username}))"
            search_conn.search(self.ad_basedn, search_filter, search_scope=SUBTREE, attributes=['*'])

            if not search_conn.entries:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User found during bind but search returned no data.")

            user_entry = search_conn.entries[0]
            user_info = {"username": username}
            groups = []

            # Extração de atributos selecionados para evitar problemas de serialização (como datetime)
            allowed_attrs = {
                'displayName': 'displayName',
                'mail': 'email',
                'title': 'title',
                'department': 'department',
                'employeeNumber': 'employeeNumber',
                'givenName': 'givenName',
                'userPrincipalName': 'userPrincipalName'
            }
            
            for attr_name in user_entry.entry_attributes:
                value = user_entry[attr_name].value
                attr_lower = attr_name.lower()
                
                if attr_lower == 'memberof':
                    raw_groups = value if isinstance(value, list) else [value]
                    for group_dn in raw_groups:
                        match = re.match(r'CN=([^,]+)', group_dn)
                        if match:
                            groups.append(match.group(1))
                    user_info['groups'] = groups
                elif attr_name in allowed_attrs:
                    # Garante que o valor seja SEMPRE uma lista de strings para o frontend
                    if isinstance(value, list):
                        user_info[allowed_attrs[attr_name]] = [str(v) for v in value]
                    else:
                        user_info[allowed_attrs[attr_name]] = [str(value)] if value is not None else []

            # Garante que groups sempre exista
            if 'groups' not in user_info:
                user_info['groups'] = []

            # Limpeza das conexões
            if search_conn != conn:
                search_conn.unbind()
            conn.unbind()
            
            print(f"--- AD Authentication successful for user: {username}. ---")
            return user_info

        except Exception as e:
            # Tratamento de erros específicos do ldap3 ou genéricos
            import traceback
            print("--- AD Authentication failed with exception: ---")
            traceback.print_exc()
            error_str = str(e)
            if "invalidCredentials" in error_str:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
            elif "server not available" in error_str.lower():
                raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="AD server is down or unreachable")
            else:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"AD error: {e}")

# --- AuthHandler Principal ---

ACTIVE_USER_WINDOW_SECONDS = 15 * 60


class AuthHandler:
    def __init__(self):
        self._active_users: dict[str, float] = {}
        # Lógica de troca: decide qual provedor usar na inicialização
        if os.getenv("AD_URL"):
            print("INFO: Using Active Directory authentication.")
            self.provider: AuthProviderInterface = ActiveDirectoryAuthProvider()
        else:
            print("WARNING: AD environment variables not found. Using Mock authentication.")
            self.provider: AuthProviderInterface = MockAuthProvider()

    def register_user_activity(self, username: str | None) -> None:
        """Registra ou atualiza o timestamp da última atividade do usuário em memória."""
        if not username:
            return
        key = str(username).strip().lower()
        if key:
            self._active_users[key] = time.monotonic()

    def remove_user_activity(self, username: str | None) -> None:
        """Remove imediatamente o usuário do rastreador de atividade (ex.: logout)."""
        if not username:
            return
        key = str(username).strip().lower()
        if key:
            self._active_users.pop(key, None)

    def get_active_users_count(self, window_seconds: int = ACTIVE_USER_WINDOW_SECONDS) -> int:
        """Expurga registros inativos além da janela deslizante e retorna o total de usuários ativos."""
        now = time.monotonic()
        cutoff = now - window_seconds
        expired_users = [user for user, ts in self._active_users.items() if ts < cutoff]
        for user in expired_users:
            self._active_users.pop(user, None)
        return len(self._active_users)

    def extract_username_from_token(self, token: str | None) -> str | None:
        """Extrai o username de um JWT sem registrar nova atividade (útil no logout)."""
        if not token or not JWT_SECRET:
            return None
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"verify_exp": False})
            return payload.get("username") or payload.get("sub")
        except jwt.InvalidTokenError:
            return None

    def authenticate_user(self, username, password):
        # 1. Permitir login local do admin legado (Mock bypass)
        if username == "admin" and password == "admin":
            print("INFO: Local admin login detected (Mock bypass).")
            user_data = {
                "username": "admin",
                "displayName": ["Mock Admin"],
                "groups": ["GLO-SEC-HCPE-SETISD", "Users"],
                "email": "admin@mock.com"
            }
        else:
            # Autentica via AD / Mock
            user_data = self.provider.authenticate_user(username, password)

        # 2. Enriquecer o perfil usando o SQLite se o usuário estiver cadastrado localmente
        print(f"DEBUG: user_data before enrichment = {user_data}")
        if user_data:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            root_dir = os.path.dirname(os.path.dirname(current_dir))
            db_path = os.path.join(root_dir, "data", "app.db")
            print(f"DEBUG: Checking if database exists at {db_path}: {os.path.exists(db_path)}")
            if os.path.exists(db_path):
                try:
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        SELECT u.id, u.nome, u.perfil_id, u.funcao, p.nome as perfil_nome, p.tipo, p.especialidade 
                        FROM usuarios u
                        JOIN perfis p ON u.perfil_id = p.id
                        WHERE LOWER(u.username) = LOWER(?)
                        ORDER BY u.id ASC
                        """,
                        (user_data["username"],)
                    )
                    rows = cursor.fetchall()
                    conn.close()
                    
                    if rows:
                        available_profiles = []
                        for r in rows:
                            available_profiles.append({
                                "usuario_id": r[0],
                                "nome": r[1],
                                "perfil_id": r[2],
                                "funcao": r[3],
                                "perfil_nome": r[4],
                                "tipo": r[5],
                                "especialidade": r[6]
                            })
                        
                        user_data["available_profiles"] = available_profiles
                        # Prioriza ADMIN > GESTAO_LEC > primeiro perfil
                        admin_prof = next((p for p in available_profiles if p["tipo"] == "ADMIN"), None)
                        gestao_prof = next((p for p in available_profiles if p["tipo"] == "GESTAO_LEC"), None)
                        active_prof = admin_prof or gestao_prof or available_profiles[0]

                        groups = []
                        if active_prof["tipo"] == "ADMIN":
                            groups = ["GLO-SEC-HCPE-SETISD", "Users"]
                        elif active_prof["tipo"] == "GESTAO_LEC":
                            groups = ["GESTAO_LEC", "Users"]
                        elif active_prof["tipo"] == "EPO_GENERALISTA":
                            groups = ["EPO_GENERALISTA", "Users"]
                        elif active_prof["tipo"] in ["NENHUM", "OBSERVADOR", "BLOCO_CIRURGICO"]:
                            groups = ["NENHUM", "Users"]
                        else:
                            groups = ["ESPECIALIDADE", "Users"]

                        user_data["displayName"] = [active_prof["nome"]]
                        user_data["groups"] = groups
                        user_data["perfil_id"] = active_prof["perfil_id"]
                        user_data["perfil_tipo"] = active_prof["tipo"]
                        user_data["especialidade"] = active_prof["especialidade"]
                        user_data["funcao"] = active_prof["funcao"]
                        print(f"INFO: Local profile enrichment successful for user: {user_data['username']} ({len(available_profiles)} perfis)")
                    else:
                        # Fallback seguro para usuários Ebserh/AD não cadastrados na tabela usuarios: atribui perfil NENHUM
                        user_data["available_profiles"] = [{
                            "usuario_id": 0,
                            "nome": user_data.get("username", ""),
                            "perfil_id": "NENHUM",
                            "funcao": None,
                            "perfil_nome": "NENHUM",
                            "tipo": "NENHUM",
                            "especialidade": None
                        }]
                        user_data["groups"] = ["NENHUM", "Users"]
                        user_data["perfil_id"] = "NENHUM"
                        user_data["perfil_tipo"] = "NENHUM"
                        user_data["especialidade"] = None
                        print(f"INFO: No local profile found for {user_data['username']}. Defaulting to NENHUM profile.")
                except Exception as e:
                    print(f"Error enriching user from SQLite: {e}")
                    user_data["available_profiles"] = []
                    user_data["groups"] = ["NENHUM", "Users"]
                    user_data["perfil_id"] = "NENHUM"
                    user_data["perfil_tipo"] = "NENHUM"
                    user_data["especialidade"] = None

                    
        print(f"DEBUG: final user_data = {user_data}")
        return user_data

    def create_access_token(self, data: dict, expires_delta: timedelta | None = None):
        to_encode = data.copy()
        if 'username' in to_encode:
            to_encode['sub'] = to_encode['username']
        
        # Use o tempo Unix (timestamp) para garantir serialização JSON
        expire = datetime.utcnow() + (expires_delta or timedelta(hours=JWT_EXP_HOURS))
        to_encode.update({"exp": int(expire.timestamp())})
        
        if not JWT_SECRET:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="JWT_SECRET not configured")
        return jwt.encode(to_encode, JWT_SECRET, algorithm="HS256")

    async def create_refresh_token(self, user_id: str, groups: list, db: AsyncSession) -> str:
        refresh_token_string = secrets.token_urlsafe(64)
        expires_at = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXP_DAYS)
        new_refresh_token = RefreshToken(user_id=user_id, token=refresh_token_string, groups=groups, expires_at=expires_at)
        db.add(new_refresh_token)
        await db.commit()
        return refresh_token_string

    async def verify_refresh_token(self, refresh_token: str, db: AsyncSession):
        stmt = select(RefreshToken).where(RefreshToken.token == refresh_token)
        result = await db.execute(stmt)
        token_obj = result.scalar_one_or_none()
        if not token_obj or token_obj.expires_at < datetime.utcnow():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
        return token_obj

    async def invalidate_refresh_token(self, refresh_token: str, db: AsyncSession):
        stmt = delete(RefreshToken).where(RefreshToken.token == refresh_token)
        await db.execute(stmt)
        await db.commit()

    def decode_token(self, token: str = Depends(oauth2_scheme)):
        try:
            if not JWT_SECRET:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="JWT_SECRET not configured")
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            self.register_user_activity(payload.get("username") or payload.get("sub"))
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# Instância única que será usada em toda a aplicação
auth_handler = AuthHandler()