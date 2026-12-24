"""
Tests de integración para la API de autenticación (Task 2.4).

Cubren: login, refresh con rotación, logout, y TOTP habilitado/verificado.
"""

import pytest
from httpx import AsyncClient


class TestAuthAPI:
    """Tests de la API de autenticación."""

    @pytest.mark.asyncio
    async def test_register_and_login_success(self, client: AsyncClient):
        """Registro + login devuelve access y refresh token."""
        # Registrar usuario
        reg = await client.post(
            "/api/v1/users",
            json={"email": "authapi@test.com", "password": "password123"},
        )
        assert reg.status_code == 201

        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "authapi@test.com", "password": "password123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"  # noqa: S105

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient, test_user):
        """Login con contraseña incorrecta -> 401."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrongpass"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Login con usuario inexistente -> 401."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "noexiste@test.com", "password": "password123"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_token_rotation(self, client: AsyncClient, test_user):
        """Refresh rota el token: nuevo refresh != anterior."""
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        tokens = login_resp.json()

        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert response.status_code == 200
        new_tokens = response.json()
        assert new_tokens["refresh_token"] != tokens["refresh_token"]
        assert new_tokens["access_token"] != tokens["access_token"]

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, client: AsyncClient):
        """Refresh con token inválido -> 401."""
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "not.a.valid.token"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_rejects_rotated_token(self, client: AsyncClient, test_user):
        """Tras rotar, el refresh token anterior debe ser rechazado (401)."""
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        tokens = login_resp.json()

        # Rotar una vez
        rotate_resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert rotate_resp.status_code == 200
        new_tokens = rotate_resp.json()

        # Reutilizar el token anterior (ya rotado/revocado) -> 401
        reuse_resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert reuse_resp.status_code == 401

        # El token nuevo sigue funcionando
        rotate_resp2 = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": new_tokens["refresh_token"]},
        )
        assert rotate_resp2.status_code == 200

    @pytest.mark.asyncio
    async def test_logout_revokes_refresh_token(self, client: AsyncClient, test_user):
        """Logout revoca el refresh token; ya no puede usarse."""
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        tokens = login_resp.json()

        response = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert response.status_code == 200

        refresh_resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert refresh_resp.status_code == 401

    @pytest.mark.asyncio
    async def test_access_token_protected_endpoint(self, client: AsyncClient, auth_headers):
        """El access token permite acceder a endpoints protegidos."""
        response = await client.get("/api/v1/users/me", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["email"] == "test@example.com"

    @pytest.mark.asyncio
    async def test_access_token_expired_rejected(self, client: AsyncClient, test_user):
        """Un access token expirado es rechazado (401)."""
        from datetime import timedelta

        from app.core.security import create_access_token

        expired_token = create_access_token(test_user.id, expires_delta=timedelta(seconds=-1))
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert response.status_code == 401


class TestTOTP:
    """Tests de TOTP opcional (2FA).

    Los helpers TOTP (compute_totp, verify_totp_code, generate_totp_secret)
    se prueban a nivel de unidad en tests/unit/test_security.py.
    Aquí solo verificamos que enable_totp del servicio devuelve un secreto válido.
    """

    @pytest.mark.asyncio
    async def test_enable_totp_returns_secret(self, session):
        """enable_totp genera y guarda un secreto base32 para el usuario."""
        from app.core.security import hash_password
        from app.infrastructure.database.models import UserModel
        from app.services.auth_service import AuthService

        user = UserModel(
            email="totp@test.com",
            hashed_password=hash_password("password123"),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        service = AuthService(session)
        secret = await service.enable_totp(user.id)
        assert isinstance(secret, str)
        assert len(secret) >= 16
