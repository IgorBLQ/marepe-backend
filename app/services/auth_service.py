from fastapi import HTTPException
from supabase_auth.errors import AuthError as SupabaseAuthError

from app.schemas.auth import AuthError, DatabaseError, InvalidPhotoError, UploadError, AmbulanteResponse, ClienteResponse, BarraqueiroResponse
from app.core.logger import logger

MAX_PHOTO_BYTES = 5 * 1024 * 1024

# Extension saved in storage for each accepted content type.
PHOTO_EXTENSIONS = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


def detect_image_type(content: bytes) -> str | None:
    """Return the content type of a PNG, JPEG or WebP file from its first bytes."""
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    return None


async def read_photo(foto) -> tuple[bytes, str]:
    """Read an uploaded profile photo and return its bytes and content type.

    Only PNG, JPEG and WebP images up to MAX_PHOTO_BYTES are accepted, and
    the declared content type must match the file's first bytes.
    """
    content = bytes(await foto.read(MAX_PHOTO_BYTES + 1))
    if len(content) > MAX_PHOTO_BYTES:
        raise InvalidPhotoError("A foto deve ter no máximo 5 MB")

    content_type = detect_image_type(content)
    if content_type is None or content_type != foto.content_type:
        raise InvalidPhotoError("A foto deve ser uma imagem PNG, JPEG ou WebP")

    return content, content_type


def build_response(role: str, user_id: str, data: dict, foto_url: str | None):
    response_map = {
        "CLIENTE": lambda: ClienteResponse(
            user_id=user_id,
            nome=data["nome"],
            email=data["email"],
            role="CLIENTE"
        ),

        "AMBULANTE": lambda: AmbulanteResponse(
            user_id=user_id,
            nome=data["nome"],
            email=data["email"],
            role="AMBULANTE",
            cpf=data["cpf"],
            telefone=data["telefone"],
            foto_url=foto_url
        ),

        "BARRAQUEIRO": lambda: BarraqueiroResponse(
            user_id=user_id,
            nome=data["nome"],
            email=data["email"],
            role="BARRAQUEIRO",
            cpf=data["cpf"],
            telefone=data["telefone"],
            nome_barraca=data["nome_barraca"],
            foto_url=foto_url
        ),
    }

    try:
        return response_map[role]()
    except KeyError:
        raise AuthError(f"Role inválido: {role}")


async def signup_user(data: dict,supabase_client, foto=None):
    photo = await read_photo(foto) if foto else None

    try:
        auth_response = supabase_client.auth.sign_up({
            "email": data["email"],
            "password": data["password"],
            "options": {
                "data": {
                    "nome": data["nome"],
                    "role": data["role"]
                }
            }
        })
    except SupabaseAuthError as e:
        raise AuthError(e.message) from e

    user = auth_response.user

    if not user:
        raise AuthError("Falha ao criar usuário")

    user_id = user.id
    foto_url = None

    if photo:
        content, content_type = photo
        try:
            file_path = f"{user_id}/profile.{PHOTO_EXTENSIONS[content_type]}"

            upload_res = supabase_client.storage.from_("perfil").upload(
                file_path,
                content,
                {
                    "content-type": content_type,
                    "upsert": "true"
                }
            )

            if not upload_res:
                raise UploadError("Falha no upload da imagem")

            foto_url = supabase_client.storage.from_("perfil").get_public_url(file_path)

        except Exception as e:
            logger.exception("Profile photo upload failed")
            raise UploadError("Erro ao enviar imagem") from e

    if data["role"] != "CLIENTE":
        try:
            vendedor_data = {
                "user_id": user_id,
                "cpf": data["cpf"],
                "telefone": data["telefone"],
                "foto_url": foto_url
            }

            if data["role"] == "BARRAQUEIRO":
                vendedor_data["nome_barraca"] = data["nome_barraca"]

            supabase_client.table("vendedores").insert(vendedor_data).execute()

        except Exception as e:
            logger.exception("Insert into vendedores failed")
            raise DatabaseError("Erro ao salvar vendedor") from e

    return build_response(data["role"], user_id, data, foto_url)


def login_user(email: str, password: str, supabase_client):
    try:
        return supabase_client.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
    except Exception as e:
        raise HTTPException(
            status_code=401, detail="E-mail ou senha incorretos.")


def check_email_exists(email: str, supabase_client) -> bool:
    logger.info(f"[START] email raw={repr(email)} len={len(email)}")

    email_clean = email.strip().lower()

    logger.info(f"[NORMALIZED] email_clean={repr(email_clean)}")

    query = (
        supabase_client.table("users")
        .select("id")
        .eq("email", email_clean)
        .limit(1)
    )

    logger.info(f"[QUERY BUILT] {query}")

    response = query.execute()

    logger.info(f"[RAW RESPONSE] {response}")

    data = response.data

    logger.info(f"[DATA] {data}")

    exists = bool(data and len(data) > 0)

    logger.info(f"[EXISTS] {exists}")

    return exists

def send_recovery_email(email: str, supabase_client):
    try:
        return supabase_client.auth.reset_password_for_email(email)
    except Exception as e:
        logger.exception("Sending recovery e-mail failed")
        raise HTTPException(
            status_code=400, detail="Não foi possível enviar o código de recuperação."
        ) from e



def logout(token: str, supabase_client):
    # The client is created per request and holds no session, so the
    # user's token has to be passed to Supabase explicitly. This revokes
    # the refresh tokens; the access token stays valid until it expires.
    try:
        return supabase_client.auth.admin.sign_out(token)
    except Exception as e:
        raise HTTPException(
            status_code=400, detail=f"Não foi possível sair da conta no momento. Tente novamente. {str(e)}" )


def resend_signup_email(email: str, supabase_client):
    try:
        return supabase_client.auth.resend({
            "type": "signup",
            "email": email
        })
    except Exception as e:
        logger.exception("Resending signup e-mail failed")
        raise AuthError("Erro ao reenviar email") from e


def verify_signup_code(email: str, token: str, supabase_client):
    try:
        return supabase_client.auth.verify_otp({
            "email": email,
            "token": token,
            "type": "email"
        })
    except Exception as e:
        raise HTTPException(status_code=400, detail= f"Erro ao verificar código de email: {e}")




def verify_recovery_otp(email: str, token: str, supabase_client):
    try:
        res = supabase_client.auth.verify_otp({
            "email": email,
            "token": token,
            "type": "recovery"
        })

        if not res.session:
            raise HTTPException(
                status_code=400,
                detail="Código inválido ou expirado."
            )

        return {
            "access_token": res.session.access_token,
            "refresh_token": res.session.refresh_token
        }

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Código inválido ou expirado."
        )


def update_password(
    access_token: str,
    refresh_token: str,
    new_password: str,
    supabase_client
):
    try:
        supabase_client.auth.set_session(
            access_token,
            refresh_token
        )

        res = supabase_client.auth.update_user({
            "password": new_password
        })

        return {
            "message": "Senha atualizada com sucesso.",
            "user": res.user
        }

    except Exception as e:
        logger.exception("Password update failed")
        raise HTTPException(
            status_code=400,
            detail="Não foi possível atualizar a senha."
        ) from e