import axios from 'axios';
import type {
  Account, AccountCreate,
  Task, TaskCreate,
  LogListResponse, GrabLog,
} from '../types';

const http = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

// === 账号 API ===

export const accountApi = {
  list: (status?: string) =>
    http.get<Account[]>('/accounts', { params: { status } }).then(r => r.data),

  get: (id: number) =>
    http.get<Account>(`/accounts/${id}`).then(r => r.data),

  create: (data: AccountCreate) =>
    http.post<Account>('/accounts', data).then(r => r.data),

  update: (id: number, data: Partial<AccountCreate>) =>
    http.put<Account>(`/accounts/${id}`, data).then(r => r.data),

  delete: (id: number) =>
    http.delete(`/accounts/${id}`).then(r => r.data),

  verify: (id: number) =>
    http.post(`/accounts/${id}/verify`).then(r => r.data),

  logout: (id: number) =>
    http.post(`/accounts/${id}/logout`).then(r => r.data),
};

// === 任务 API ===

export const taskApi = {
  list: (params?: { status?: string; account_id?: number }) =>
    http.get<Task[]>('/tasks', { params }).then(r => r.data),

  get: (id: number) =>
    http.get<Task>(`/tasks/${id}`).then(r => r.data),

  create: (data: TaskCreate) =>
    http.post<Task>('/tasks', data).then(r => r.data),

  update: (id: number, data: Partial<TaskCreate & { status?: string }>) =>
    http.put<Task>(`/tasks/${id}`, data).then(r => r.data),

  delete: (id: number) =>
    http.delete(`/tasks/${id}`).then(r => r.data),

  trigger: (id: number) =>
    http.post(`/tasks/${id}/trigger`).then(r => r.data),
};

// === 日志 API ===

export const logApi = {
  list: (params?: { task_id?: number; account_id?: number; status?: string; page?: number; page_size?: number }) =>
    http.get<LogListResponse>('/logs', { params }).then(r => r.data),

  get: (id: number) =>
    http.get<GrabLog>(`/logs/${id}`).then(r => r.data),

  clear: (task_id?: number) =>
    http.delete('/logs', { params: { task_id } }).then(r => r.data),
};
