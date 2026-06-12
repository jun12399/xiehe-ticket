import React from 'react';
import { Tag } from 'antd';
import type { TaskStatus } from '../types';

const statusConfig: Record<TaskStatus, { color: string; text: string }> = {
  pending: { color: 'default', text: '等待中' },
  running: { color: 'processing', text: '运行中' },
  success: { color: 'success', text: '已成功' },
  failed: { color: 'error', text: '失败' },
  paused: { color: 'warning', text: '已暂停' },
  waiting_captcha: { color: 'purple', text: '等待验证码' },
};

interface Props {
  status: TaskStatus;
}

const TaskStatusBadge: React.FC<Props> = ({ status }) => {
  const config = statusConfig[status] || { color: 'default', text: status };
  return <Tag color={config.color}>{config.text}</Tag>;
};

export default TaskStatusBadge;
