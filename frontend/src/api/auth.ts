/**
 * FastAPI authentication API calls (Task 2.4).
 *
 * Wraps the /api/v1/auth endpoints: login, refresh, logout, verify.
 */

import { apiClient } from "./client";
import { AUTH } from "./endpoints";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RefreshRequest {
  refresh_token: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface VerifyResponse {
  valid: boolean;
}

export interface LogoutResponse {
  message: string;
}

/** Usuario devuelto por /api/v1/users/me. */
export interface UserResponse {
  id: number;
  email: string;
  is_active: boolean;
  created_at: string;
}

/** Autentica usuario y devuelve par access + refresh token. */
export async function login(data: LoginRequest): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>(AUTH.LOGIN, data);
  return res.data;
}

/** Rota el refresh token: devuelve un par nuevo y revoca el usado. */
export async function refresh(data: RefreshRequest): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>(AUTH.REFRESH, data);
  return res.data;
}

/** Revoca el refresh token (logout). */
export async function logout(data: RefreshRequest): Promise<LogoutResponse> {
  const res = await apiClient.post<LogoutResponse>(AUTH.LOGOUT, data);
  return res.data;
}

/** Verifica que el token de acceso vigente siga siendo válido. */
export async function verify(): Promise<VerifyResponse> {
  const res = await apiClient.get<VerifyResponse>(AUTH.VERIFY);
  return res.data;
}

/** Obtiene la información del usuario autenticado desde /api/v1/users/me. */
export async function getCurrentUser(): Promise<UserResponse> {
  const res = await apiClient.get<UserResponse>(AUTH.ME);
  return res.data;
}
