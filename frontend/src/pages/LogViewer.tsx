import React, { useEffect, useState, useCallback } from 'react';
import {
  Card, Table, Select, Space, Button, Tag, Popconfirm, message, Typography
} from 'antd';
import { ReloadOutlined, DeleteOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { logApi } from '../services/api';
import type { GrabLog, LogStatus } from '../types';

const { Text } = Typography;
const { Option } = Select;

const logStatusConfig: Record<LogStatus, { color: string; text: string }> = {
  info: { color: 'blue', text: '信息' },
  success: { color: 'green', text: '成功' },
  warning: { color: 'orange', text: '警告' },
  error: { color: 'red', text: '错误' },
  captcha_required: { color: 'purple', text: '验证码' },
};

const LogViewer: React.FC = () => {
  const [logs, setLogs] = useState<GrabLog[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [filterStatus, setFilterStatus] = useState<LogStatus | ''>('');

  const loadLogs = useCallback(async () => {
    setLoading(true);
    try {
      const params: any = { page, page_size: pageSize };
      if (filterStatus) params.status = filterStatus;
      const data = await logApi.list(params);
      setLogs(data.items);
      setTotal(data.total);
    } catch (e: any) {
      message.error('加载日志失败');
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, filterStatus]);

  useEffect(() => {
    loadLogs();
    // 每10秒自动刷新
    const timer = setInterval(loadLogs, 10000);
    return () => clearInterval(timer);
  }, [loadLogs]);

  const handleClear = async () => {
    try {
      await logApi.clear();
      message.success('日志已清空');
      loadLogs();
    } catch (e: any) {
      message.error('清空失败');
    }
  };

  const columns: ColumnsType<GrabLog> = [
    {
      title: 'ID',
      dataIndex: 'id',
      width: 60,
    },
    {
      title: '任务ID',
      dataIndex: 'task_id',
      width: 70,
    },
    {
      title: '账号ID',
      dataIndex: 'account_id',
      width: 70,
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 90,
      render: (status: LogStatus) => {
        const cfg = logStatusConfig[status] || { color: 'default', text: status };
        return <Tag color={cfg.color}>{cfg.text}</Tag>;
      },
    },
    {
      title: '消息',
      dataIndex: 'message',
      render: (msg: string | null) => (
        <Text
          ellipsis={{ tooltip: msg || '' }}
          style={{ maxWidth: 500 }}
        >
          {msg || '-'}
        </Text>
      ),
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      width: 180,
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
      sorter: (a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
      defaultSortOrder: 'descend',
    },
  ];

  return (
    <div>
      <Card
        title="📜 运行日志"
        extra={
          <Space>
            <Select
              placeholder="筛选状态"
              value={filterStatus || undefined}
              onChange={(val) => { setFilterStatus(val || ''); setPage(1); }}
              allowClear
              style={{ width: 120 }}
            >
              {Object.entries(logStatusConfig).map(([key, cfg]) => (
                <Option key={key} value={key}>{cfg.text}</Option>
              ))}
            </Select>
            <Button icon={<ReloadOutlined />} onClick={loadLogs}>刷新</Button>
            <Popconfirm
              title="确定清空所有日志？"
              description="此操作不可恢复"
              onConfirm={handleClear}
              okText="确认清空"
              cancelText="取消"
            >
              <Button icon={<DeleteOutlined />} danger>清空日志</Button>
            </Popconfirm>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={logs}
          rowKey="id"
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            onChange: (p) => setPage(p),
            showTotal: (t) => `共 ${t} 条日志`,
            showSizeChanger: false,
          }}
          locale={{ emptyText: '暂无日志记录' }}
        />
      </Card>
    </div>
  );
};

export default LogViewer;
