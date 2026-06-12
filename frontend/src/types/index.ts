// === 账号相关 ===
export type AccountStatus = 'active' | 'inactive' | 'expired' | 'logging_in';

export interface Account {
  id: number;
  phone: string;
  patient_name: string | null;
  patient_id_card: string | null;
  status: AccountStatus;
  session_expire_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AccountCreate {
  phone: string;
  password: string;
  patient_name?: string;
  patient_id_card?: string;
}

// === 任务相关 ===
export type TaskStatus = 'pending' | 'running' | 'success' | 'failed' | 'paused' | 'waiting_captcha';

export interface Task {
  id: number;
  account_id: number;
  name: string;
  dept_name: string | null;
  doctor_name: string | null;
  target_date: string | null;
  time_slot: string | null;
  schedule_cron: string;
  time_range_start: string | null;
  time_range_end: string | null;
  retry_count: number;
  retry_interval: number;
  poll_interval: number;
  status: TaskStatus;
  last_run_at: string | null;
  next_run_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCreate {
  account_id: number;
  name: string;
  dept_name?: string;
  doctor_name?: string;
  target_date?: string;
  time_slot?: string;
  schedule_cron: string;
  time_range_start?: string;
  time_range_end?: string;
  retry_count: number;
  retry_interval: number;
  poll_interval: number;
}

// === 日志相关 ===
export type LogStatus = 'info' | 'success' | 'warning' | 'error' | 'captcha_required';

export interface GrabLog {
  id: number;
  task_id: number;
  account_id: number;
  status: LogStatus;
  message: string | null;
  screenshot_path: string | null;
  created_at: string;
}

export interface LogListResponse {
  total: number;
  items: GrabLog[];
}

// === WebSocket消息 ===
export interface WSMessage {
  type: 'task_update' | 'new_log' | 'notification' | 'captcha_request';
  task_id?: number;
  status?: string;
  level?: string;
  message?: string;
  data?: any;
}
