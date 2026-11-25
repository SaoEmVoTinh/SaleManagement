import axios from 'axios';

export const TOKEN_KEY = 'retail_access_token';
export const AUTH_EXPIRED_EVENT = 'retail-auth-expired';

export const api = axios.create({ baseURL: '/api/v1' });

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      sessionStorage.removeItem(TOKEN_KEY);
      window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
    }
    return Promise.reject(error);
  },
);

interface ErrorPayload {
  detail?: string | { msg?: string }[];
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<ErrorPayload>(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => item.msg ?? 'Dữ liệu không hợp lệ').join(', ');
    }
    if (!error.response) return 'Không kết nối được API. Kiểm tra backend tại cổng 8000.';
    return `Yêu cầu thất bại (${error.response.status}).`;
  }
  return error instanceof Error ? error.message : 'Đã xảy ra lỗi không xác định.';
}

export function formatCurrency(value: number | string): string {
  const amount = Number(value);
  return `${Number.isFinite(amount) ? amount.toLocaleString('vi-VN') : '0'} ₫`;
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return '—';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString('vi-VN');
}
