import axios, { AxiosInstance, InternalAxiosRequestConfig } from "axios";

/**
 * Axios HTTP client used by the FinControl frontend.
 *
 * - baseURL is read from VITE_API_URL (configured in vite-env.d.ts).
 * - Request interceptor injects the Bearer auth token from localStorage.
 * - Response interceptor clears the token and redirects to login on 401.
 */

const baseURL = import.meta.env.VITE_API_URL;

export const apiClient: AxiosInstance = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem("access_token");
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("access_token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  },
);
