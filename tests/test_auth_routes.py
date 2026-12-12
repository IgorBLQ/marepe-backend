from types import SimpleNamespace

import pytest
from supabase_auth.errors import AuthApiError

from tests.conftest import USER_ID

CLIENTE = {"email": "ana@example.com", "password": "senha-segura", "nome": "Ana", "role": "CLIENTE"}
AMBULANTE = {**CLIENTE, "role": "AMBULANTE", "cpf": "12345678900", "telefone": "81999990000"}
BARRAQUEIRO = {**AMBULANTE, "role": "BARRAQUEIRO", "nome_barraca": "Barraca da Ana"}

# Smallest byte sequences that start like real image files.
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"rest-of-image"
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"rest-of-image"
WEBP_BYTES = b"RIFF\x00\x00\x00\x00WEBP" + b"rest-of-image"
MAX_PHOTO_BYTES = 5 * 1024 * 1024


@pytest.fixture
def signup_ok(supabase):
    """Supabase creates the user with id USER_ID."""
    supabase.auth.sign_up.return_value = SimpleNamespace(user=SimpleNamespace(id=USER_ID))


# --- /auth/signup -----------------------------------------------------------


def test_signup_cliente_creates_auth_user_only(client, supabase, signup_ok):
    response = client.post("/auth/signup", data=CLIENTE)

    assert response.status_code == 201
    assert response.json() == {
        "user_id": USER_ID, "nome": "Ana", "email": "ana@example.com", "role": "CLIENTE",
    }
    supabase.auth.sign_up.assert_called_once_with({
        "email": "ana@example.com",
        "password": "senha-segura",
        "options": {"data": {"nome": "Ana", "role": "CLIENTE"}},
    })
    supabase.table.assert_not_called()


def test_signup_ambulante_saves_vendedor_row(client, supabase, signup_ok):
    response = client.post("/auth/signup", data=AMBULANTE)

    assert response.status_code == 201
    assert response.json()["role"] == "AMBULANTE"
    assert response.json()["foto_url"] is None
    supabase.table.assert_called_once_with("vendedores")
    supabase.table.return_value.insert.assert_called_once_with({
        "user_id": USER_ID, "cpf": "12345678900", "telefone": "81999990000", "foto_url": None,
    })


def test_signup_barraqueiro_uploads_photo_and_saves_barraca(client, supabase, signup_ok):
    bucket = supabase.storage.from_.return_value
    bucket.get_public_url.return_value = "https://cdn.example.com/profile.png"

    response = client.post(
        "/auth/signup",
        data=BARRAQUEIRO,
        files={"foto": ("me.png", PNG_BYTES, "image/png")},
    )

    assert response.status_code == 201
    assert response.json()["foto_url"] == "https://cdn.example.com/profile.png"
    assert response.json()["nome_barraca"] == "Barraca da Ana"
    supabase.storage.from_.assert_called_with("perfil")
    path, content, options = bucket.upload.call_args.args
    assert path == f"{USER_ID}/profile.png"
    assert content == PNG_BYTES
    assert options["content-type"] == "image/png"
    saved = supabase.table.return_value.insert.call_args.args[0]
    assert saved["nome_barraca"] == "Barraca da Ana"
    assert saved["foto_url"] == "https://cdn.example.com/profile.png"


@pytest.mark.parametrize("content, content_type, extension", [
    (PNG_BYTES, "image/png", "png"),
    (JPEG_BYTES, "image/jpeg", "jpg"),
    (WEBP_BYTES, "image/webp", "webp"),
], ids=["png", "jpeg", "webp"])
def test_signup_names_photo_after_its_image_type(
    client, supabase, signup_ok, content, content_type, extension
):
    supabase.storage.from_.return_value.get_public_url.return_value = "https://cdn.example.com/p"

    response = client.post(
        "/auth/signup",
        data=AMBULANTE,
        files={"foto": ("../../outro-usuario/foto.exe", content, content_type)},
    )

    assert response.status_code == 201
    path = supabase.storage.from_.return_value.upload.call_args.args[0]
    assert path == f"{USER_ID}/profile.{extension}"


@pytest.mark.parametrize("filename, content, content_type", [
    ("doc.pdf", b"%PDF-1.7", "application/pdf"),
    ("script.png", b"<script>alert(1)</script>", "image/png"),
    ("me.png", JPEG_BYTES, "image/png"),
    ("huge.png", PNG_BYTES + b"0" * MAX_PHOTO_BYTES, "image/png"),
], ids=["not-an-image", "fake-png", "type-mismatch", "too-large"])
def test_signup_rejects_invalid_photo_before_creating_user(
    client, supabase, filename, content, content_type
):
    response = client.post(
        "/auth/signup", data=AMBULANTE, files={"foto": (filename, content, content_type)}
    )

    assert response.status_code == 400
    supabase.auth.sign_up.assert_not_called()
    supabase.storage.from_.return_value.upload.assert_not_called()


@pytest.mark.parametrize("extra", [{"cpf": "1"}, {"telefone": "1"}, {"nome_barraca": "x"}])
def test_signup_cliente_rejects_vendedor_fields(client, supabase, extra):
    response = client.post("/auth/signup", data={**CLIENTE, **extra})

    assert response.status_code == 400
    supabase.auth.sign_up.assert_not_called()


@pytest.mark.parametrize("missing", ["cpf", "telefone"])
def test_signup_ambulante_requires_cpf_and_telefone(client, supabase, missing):
    data = {k: v for k, v in AMBULANTE.items() if k != missing}

    response = client.post("/auth/signup", data=data)

    assert response.status_code == 400
    supabase.auth.sign_up.assert_not_called()


@pytest.mark.parametrize("missing", ["cpf", "telefone", "nome_barraca"])
def test_signup_barraqueiro_requires_all_fields(client, supabase, missing):
    data = {k: v for k, v in BARRAQUEIRO.items() if k != missing}

    response = client.post("/auth/signup", data=data)

    assert response.status_code == 400
    supabase.auth.sign_up.assert_not_called()


def test_signup_rejects_password_shorter_than_8_characters(client, supabase):
    response = client.post("/auth/signup", data={**CLIENTE, "password": "1234567"})

    assert response.status_code == 422
    supabase.auth.sign_up.assert_not_called()


def test_signup_rejects_unknown_role(client, supabase):
    response = client.post("/auth/signup", data={**CLIENTE, "role": "ADMIN"})

    assert response.status_code == 422
    supabase.auth.sign_up.assert_not_called()


def test_signup_fails_when_supabase_returns_no_user(client, supabase):
    supabase.auth.sign_up.return_value = SimpleNamespace(user=None)

    response = client.post("/auth/signup", data=CLIENTE)

    assert response.status_code == 400
    assert response.json() == {"detail": "Falha ao criar usuário"}


def test_signup_with_registered_email_returns_400(client, supabase):
    supabase.auth.sign_up.side_effect = AuthApiError(
        "User already registered", 422, "user_already_exists"
    )

    response = client.post("/auth/signup", data=CLIENTE)

    assert response.status_code == 400
    assert response.json() == {"detail": "User already registered"}


def test_signup_reports_database_error(client, supabase, signup_ok):
    supabase.table.return_value.insert.return_value.execute.side_effect = Exception("db down")

    response = client.post("/auth/signup", data=AMBULANTE)

    assert response.status_code == 500
    assert response.json()["detail"].startswith("Erro ao salvar vendedor")


def test_signup_reports_upload_error(client, supabase, signup_ok):
    supabase.storage.from_.return_value.upload.side_effect = Exception("bucket missing")

    response = client.post(
        "/auth/signup", data=AMBULANTE, files={"foto": ("me.jpg", JPEG_BYTES, "image/jpeg")}
    )

    assert response.status_code == 500
    assert response.json()["detail"].startswith("Erro ao enviar imagem")
    supabase.table.assert_not_called()


# --- /auth/login --------------------------------------------------------------


def test_login_returns_supabase_session(client, supabase):
    supabase.auth.sign_in_with_password.return_value = {"access_token": "abc"}

    response = client.post("/auth/login", json={"email": "ana@example.com", "password": "pw"})

    assert response.status_code == 200
    assert response.json() == {"access_token": "abc"}
    supabase.auth.sign_in_with_password.assert_called_once_with(
        {"email": "ana@example.com", "password": "pw"}
    )


def test_login_with_wrong_password_returns_401(client, supabase):
    supabase.auth.sign_in_with_password.side_effect = Exception("Invalid login credentials")

    response = client.post("/auth/login", json={"email": "ana@example.com", "password": "pw"})

    assert response.status_code == 401
    assert response.json() == {"detail": "E-mail ou senha incorretos."}


def test_login_rejects_invalid_email(client, supabase):
    response = client.post("/auth/login", json={"email": "not-an-email", "password": "pw"})

    assert response.status_code == 422
    supabase.auth.sign_in_with_password.assert_not_called()


# --- e-mail verification --------------------------------------------------------


def test_signup_otp_verifies_email_code(client, supabase):
    response = client.post("/auth/signup-otp", json={"email": "ana@example.com", "token": "123456"})

    assert response.status_code == 200
    supabase.auth.verify_otp.assert_called_once_with(
        {"email": "ana@example.com", "token": "123456", "type": "email"}
    )


def test_signup_otp_with_wrong_code_returns_400(client, supabase):
    supabase.auth.verify_otp.side_effect = Exception("Token has expired or is invalid")

    response = client.post("/auth/signup-otp", json={"email": "ana@example.com", "token": "000000"})

    assert response.status_code == 400


def test_resend_signup_sends_code_again(client, supabase):
    response = client.post("/auth/resend-signup", json={"email": "ana@example.com"})

    assert response.status_code == 200
    supabase.auth.resend.assert_called_once_with({"type": "signup", "email": "ana@example.com"})


def test_resend_signup_failure_returns_400(client, supabase):
    supabase.auth.resend.side_effect = Exception("rate limit")

    response = client.post("/auth/resend-signup", json={"email": "ana@example.com"})

    assert response.status_code == 400


@pytest.mark.parametrize("rows, exists", [([{"id": 1}], True), ([], False)])
def test_check_email_reports_whether_user_exists(client, supabase, rows, exists):
    query = supabase.table.return_value.select.return_value.eq.return_value.limit.return_value
    query.execute.return_value = SimpleNamespace(data=rows)

    response = client.post("/auth/check-email", json={"email": "Ana@Example.com"})

    assert response.status_code == 200
    assert response.json()["exists"] is exists
    supabase.table.assert_called_once_with("users")
    supabase.table.return_value.select.return_value.eq.assert_called_once_with(
        "email", "ana@example.com"
    )


# --- password recovery ----------------------------------------------------------


def test_forgot_password_sends_recovery_email(client, supabase):
    response = client.post("/auth/forgot-password", json={"email": "ana@example.com"})

    assert response.status_code == 200
    supabase.auth.reset_password_for_email.assert_called_once_with("ana@example.com")


def test_forgot_password_failure_returns_400(client, supabase):
    supabase.auth.reset_password_for_email.side_effect = Exception("rate limit")

    response = client.post("/auth/forgot-password", json={"email": "ana@example.com"})

    assert response.status_code == 400


def test_verify_recovery_otp_returns_session_tokens(client, supabase):
    supabase.auth.verify_otp.return_value = SimpleNamespace(
        session=SimpleNamespace(access_token="access", refresh_token="refresh")
    )

    response = client.post(
        "/auth/verify-recovery-otp", json={"email": "ana@example.com", "token": "123456"}
    )

    assert response.status_code == 200
    assert response.json() == {"access_token": "access", "refresh_token": "refresh"}
    supabase.auth.verify_otp.assert_called_once_with(
        {"email": "ana@example.com", "token": "123456", "type": "recovery"}
    )


def test_verify_recovery_otp_without_session_returns_400(client, supabase):
    supabase.auth.verify_otp.return_value = SimpleNamespace(session=None)

    response = client.post(
        "/auth/verify-recovery-otp", json={"email": "ana@example.com", "token": "123456"}
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Código inválido ou expirado."}


def test_reset_password_updates_password_of_session_user(client, supabase):
    body = {"access_token": "access", "refresh_token": "refresh", "new_password": "nova-senha-123"}

    response = client.post("/auth/reset-password", json=body)

    assert response.status_code == 200
    supabase.auth.set_session.assert_called_once_with("access", "refresh")
    supabase.auth.update_user.assert_called_once_with({"password": "nova-senha-123"})


def test_reset_password_rejects_short_password(client, supabase):
    body = {"access_token": "access", "refresh_token": "refresh", "new_password": "curta"}

    response = client.post("/auth/reset-password", json=body)

    assert response.status_code == 422
    supabase.auth.update_user.assert_not_called()


def test_reset_password_failure_returns_400(client, supabase):
    supabase.auth.set_session.side_effect = Exception("session expired")
    body = {"access_token": "access", "refresh_token": "refresh", "new_password": "nova-senha-123"}

    response = client.post("/auth/reset-password", json=body)

    assert response.status_code == 400
    supabase.auth.update_user.assert_not_called()


def test_logout_returns_confirmation(client, supabase):
    response = client.post("/auth/logout", headers={"Authorization": "Bearer user-token"})

    assert response.status_code == 200
    assert response.json() == {"message": "Sessão encerrada com sucesso."}


def test_logout_revokes_the_session_of_the_token(client, supabase):
    client.post("/auth/logout", headers={"Authorization": "Bearer user-token"})

    supabase.auth.admin.sign_out.assert_called_once_with("user-token")


def test_logout_requires_token(client, supabase):
    response = client.post("/auth/logout")

    assert response.status_code == 401
