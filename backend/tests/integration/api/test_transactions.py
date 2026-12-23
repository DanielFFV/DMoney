"""
Tests de integración para endpoints de transacciones.
"""

from datetime import UTC, datetime

import pytest
from httpx import AsyncClient


class TestTransactionsAPI:
    """Tests de la API de transacciones."""
    
    @pytest.mark.asyncio
    async def test_create_transaction_success(self, client: AsyncClient, auth_headers: dict):
        """Crear transacción válida."""
        response = await client.post(
            "/api/v1/transactions",
            json={
                "gmail_message_id": "msg-001",
                "content_hash": "abc123",
                "comercio": "Supermercado",
                "monto_cop": 50000,
                "fecha_hora": datetime.now(UTC).isoformat(),
                "cuotas": 1,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["comercio"] == "Supermercado"
        assert data["monto_cop"] == 50000
        assert data["id"] is not None
    
    @pytest.mark.asyncio
    async def test_create_transaction_duplicate_gmail_id(self, client: AsyncClient, auth_headers: dict):
        """Idempotencia por gmail_message_id."""
        payload = {
            "gmail_message_id": "msg-002",
            "content_hash": "abc124",
            "comercio": "Tienda",
            "monto_cop": 30000,
            "fecha_hora": datetime.now(UTC).isoformat(),
        }
        # Primera creación
        r1 = await client.post("/api/v1/transactions", json=payload, headers=auth_headers)
        assert r1.status_code == 201
        
        # Segunda con mismo gmail_message_id -> 409
        r2 = await client.post("/api/v1/transactions", json=payload, headers=auth_headers)
        assert r2.status_code == 409
        assert "gmail_message_id" in r2.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_create_transaction_duplicate_content_hash(self, client: AsyncClient, auth_headers: dict):
        """Idempotencia por content_hash."""
        payload1 = {
            "gmail_message_id": "msg-003",
            "content_hash": "hash-dup",
            "comercio": "Tienda A",
            "monto_cop": 10000,
            "fecha_hora": datetime.now(UTC).isoformat(),
        }
        payload2 = {
            "gmail_message_id": "msg-004",
            "content_hash": "hash-dup",  # Mismo hash
            "comercio": "Tienda B",
            "monto_cop": 20000,
            "fecha_hora": datetime.now(UTC).isoformat(),
        }
        r1 = await client.post("/api/v1/transactions", json=payload1, headers=auth_headers)
        assert r1.status_code == 201
        
        r2 = await client.post("/api/v1/transactions", json=payload2, headers=auth_headers)
        assert r2.status_code == 409
        assert "content_hash" in r2.json()["detail"]
    
    @pytest.mark.asyncio
    async def test_create_transaction_invalid_monto(self, client: AsyncClient, auth_headers: dict):
        """Validación: monto debe ser > 0."""
        response = await client.post(
            "/api/v1/transactions",
            json={
                "gmail_message_id": "msg-005",
                "content_hash": "abc125",
                "comercio": "Test",
                "monto_cop": 0,  # Inválido
                "fecha_hora": datetime.now(UTC).isoformat(),
            },
            headers=auth_headers,
        )
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_create_transaction_invalid_comercio(self, client: AsyncClient, auth_headers: dict):
        """Validación: comercio longitud mínima."""
        response = await client.post(
            "/api/v1/transactions",
            json={
                "gmail_message_id": "msg-006",
                "content_hash": "abc126",
                "comercio": "A",  # Muy corto
                "monto_cop": 10000,
                "fecha_hora": datetime.now(UTC).isoformat(),
            },
            headers=auth_headers,
        )
        assert response.status_code == 422
    
    @pytest.mark.asyncio
    async def test_list_transactions(self, client: AsyncClient, auth_headers: dict):
        """Listar transacciones con paginación."""
        # Crear varias
        for i in range(5):
            await client.post(
                "/api/v1/transactions",
                json={
                    "gmail_message_id": f"msg-list-{i}",
                    "content_hash": f"hash-{i}",
                    "comercio": f"Tienda {i}",
                    "monto_cop": 10000 * (i + 1),
                    "fecha_hora": datetime.now(UTC).isoformat(),
                },
                headers=auth_headers,
            )
        
        response = await client.get("/api/v1/transactions?limit=3&offset=0", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        assert data["total"] == 5
        assert data["limit"] == 3
        assert data["offset"] == 0
    
    @pytest.mark.asyncio
    async def test_get_transaction(self, client: AsyncClient, auth_headers: dict):
        """Obtener transacción por ID."""
        create_resp = await client.post(
            "/api/v1/transactions",
            json={
                "gmail_message_id": "msg-get-001",
                "content_hash": "hash-get",
                "comercio": "Test Get",
                "monto_cop": 25000,
                "fecha_hora": datetime.now(UTC).isoformat(),
            },
            headers=auth_headers,
        )
        tx_id = create_resp.json()["id"]
        
        response = await client.get(f"/api/v1/transactions/{tx_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == tx_id
    
    @pytest.mark.asyncio
    async def test_get_transaction_not_found(self, client: AsyncClient, auth_headers: dict):
        """GET transacción inexistente -> 404."""
        response = await client.get("/api/v1/transactions/99999", headers=auth_headers)
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_update_transaction(self, client: AsyncClient, auth_headers: dict):
        """Actualizar transacción."""
        create_resp = await client.post(
            "/api/v1/transactions",
            json={
                "gmail_message_id": "msg-upd-001",
                "content_hash": "hash-upd",
                "comercio": "Original",
                "monto_cop": 10000,
                "fecha_hora": datetime.now(UTC).isoformat(),
            },
            headers=auth_headers,
        )
        tx_id = create_resp.json()["id"]
        
        response = await client.patch(
            f"/api/v1/transactions/{tx_id}",
            json={"comercio": "Actualizado", "monto_cop": 15000},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["comercio"] == "Actualizado"
        assert response.json()["monto_cop"] == 15000
    
    @pytest.mark.asyncio
    async def test_delete_transaction(self, client: AsyncClient, auth_headers: dict):
        """Eliminar transacción."""
        create_resp = await client.post(
            "/api/v1/transactions",
            json={
                "gmail_message_id": "msg-del-001",
                "content_hash": "hash-del",
                "comercio": "Para borrar",
                "monto_cop": 5000,
                "fecha_hora": datetime.now(UTC).isoformat(),
            },
            headers=auth_headers,
        )
        tx_id = create_resp.json()["id"]
        
        response = await client.delete(f"/api/v1/transactions/{tx_id}", headers=auth_headers)
        assert response.status_code == 204
        
        # Verificar que ya no existe
        get_resp = await client.get(f"/api/v1/transactions/{tx_id}", headers=auth_headers)
        assert get_resp.status_code == 404
    
    @pytest.mark.asyncio
    async def test_unauthorized_without_token(self, client: AsyncClient):
        """Sin token -> 401."""
        response = await client.get("/api/v1/transactions")
        assert response.status_code == 401


class TestAuthAPI:
    """Tests de autenticación."""
    
    @pytest.mark.asyncio
    async def test_register_user(self, client: AsyncClient):
        """Registro de usuario."""
        response = await client.post(
            "/api/v1/auth/login",  # Login no existe para usuarios nuevos, usamos register
            json={"email": "newuser@test.com", "password": "password123"},
        )
        # El endpoint de register es POST /api/v1/users
        response = await client.post(
            "/api/v1/users",
            json={"email": "newuser@test.com", "password": "password123"},
        )
        assert response.status_code == 201
        assert response.json()["email"] == "newuser@test.com"
    
    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, test_user):
        """Login exitoso."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient, test_user):
        """Login con contraseña incorrecta -> 401."""
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrongpass"},
        )
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_refresh_token(self, client: AsyncClient, test_user):
        """Refresh token rotation."""
        # Login
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )
        tokens = login_resp.json()
        
        # Refresh
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert response.status_code == 200
        new_tokens = response.json()
        # Refresh token debe rotar (nuevo refresh token)
        assert new_tokens["refresh_token"] != tokens["refresh_token"]
        # Nuevo access token debe ser válido
        assert "access_token" in new_tokens
    
    @pytest.mark.asyncio
    async def test_logout(self, client: AsyncClient, test_user):
        """Logout revoca refresh token."""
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
        
        # Intentar usar refresh token revocado
        refresh_resp = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert refresh_resp.status_code == 401