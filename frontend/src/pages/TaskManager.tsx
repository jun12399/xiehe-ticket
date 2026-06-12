import React, { useEffect, useState, useCallback } from 'react';
import {
  Card, Table, Button, Modal, Form, Input, Select,
  InputNumber, Space, Tag, Popconfirm, message, Typography
} from 'antd';
import {
  PlusOutlined, ReloadOutlined, PlayCircleOutlined,
  PauseCircleOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { taskApi, accountApi } from '../services/api';
import type { Task, TaskCreate, TaskStatus, Account } from '../types';
import TaskStatusBadge from '../components/TaskStatusBadge';

const { Text } = Typography;

const timeSlotOptions = [
  { value: '上午', label: '上午' },
  { value: '下午', label: '下午' },
  { value: '全天', label: '全天' },
];

const TaskManager: React.FC = () => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [form] = Form.useForm();

  const loadTasks = useCallback(async () => {
    setLoading(true);
    try {
      const [taskData, accData] = await Promise.all([
        taskApi.list(),
        accountApi.list('active'),
      ]);
      setTasks(taskData);
      setAccounts(accData);
    } catch (e: any) {
      message.error('加载失败: ' + (e?.message || '未知错误'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const handleCreate = async () => {
    try {
      const values = await form.validateFields();
      if (editingTask) {
        await taskApi.update(editingTask.id, values);
        message.success('任务已更新');
      } else {
        await taskApi.create(values as TaskCreate);
        message.success('任务创建成功');
      }
      setModalVisible(false);
      setEditingTask(null);
      form.resetFields();
      loadTasks();
    } catch (e: any) {
      if (e.errorFields) return;
      message.error('操作失败: ' + (e?.response?.data?.detail || e?.message || '未知错误'));
    }
  };

  const handleEdit = (task: Task) => {
    setEditingTask(task);
    form.setFieldsValue(task);
    setModalVisible(true);
  };

  const handleTrigger = async (id: number) => {
    try {
      message.loading({ content: '正在触发任务...', key: 'trigger' });
      await taskApi.trigger(id);
      message.success({ content: '任务已手动触发，请查看日志', key: 'trigger' });
      loadTasks();
    } catch (e: any) {
      message.error({ content: '触发失败: ' + (e?.response?.data?.detail || e?.message || '未知错误'), key: 'trigger' });
    }
  };

  const handleTogglePause = async (task: Task) => {
    try {
      if (task.status === 'paused') {
        await taskApi.update(task.id, { status: 'pending' });
        message.success('任务已恢复');
      } else {
        await taskApi.update(task.id, { status: 'paused' });
        message.success('任务已暂停');
      }
      loadTasks();
    } catch (e: any) {
      message.error('操作失败');
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await taskApi.delete(id);
      message.success('任务已删除');
      loadTasks();
    } catch (e: any) {
      message.error('删除失败');
    }
  };

  const columns: ColumnsType<Task> = [
    {
      title: 'ID',
      dataIndex: 'id',
      width: 50,
    },
    {
      title: '任务名称',
      dataIndex: 'name',
      render: (name: string) => <Text strong>{name}</Text>,
    },
    {
      title: '账号',
      dataIndex: 'account_id',
      width: 120,
      render: (id: number) => {
        const acc = accounts.find(a => a.id === id);
        return acc ? <Tag color="blue">{acc.phone}</Tag> : <Tag>ID: {id}</Tag>;
      },
    },
    {
      title: '目标科室',
      dataIndex: 'dept_name',
      render: (name: string | null) => name || <Text type="secondary">未指定</Text>,
    },
    {
      title: '目标医生',
      dataIndex: 'doctor_name',
      render: (name: string | null) => name || <Text type="secondary">未指定</Text>,
    },
    {
      title: '日期/时段',
      key: 'datetime',
      width: 160,
      render: (_, record) => (
        <Text>
          {record.target_date || '-'} {record.time_slot || ''}
        </Text>
      ),
    },
    {
      title: 'Cron',
      dataIndex: 'schedule_cron',
      width: 120,
      render: (cron: string) => <Text code>{cron}</Text>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 110,
      render: (status: TaskStatus) => <TaskStatusBadge status={status} />,
    },
    {
      title: '上次运行',
      dataIndex: 'last_run_at',
      width: 160,
      render: (time: string | null) =>
        time ? new Date(time).toLocaleString('zh-CN') : <Text type="secondary">-</Text>,
    },
    {
      title: '操作',
      key: 'actions',
      width: 240,
      fixed: 'right',
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            size="small"
            icon={<PlayCircleOutlined />}
            onClick={() => handleTrigger(record.id)}
            disabled={record.status === 'running'}
          >
            手动触发
          </Button>
          <Button
            type="link"
            size="small"
            icon={<PauseCircleOutlined />}
            onClick={() => handleTogglePause(record)}
            disabled={record.status === 'running'}
          >
            {record.status === 'paused' ? '恢复' : '暂停'}
          </Button>
          <Button type="link" size="small" onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm
            title="确定删除此任务？"
            onConfirm={() => handleDelete(record.id)}
            okText="确认删除"
            cancelText="取消"
          >
            <Button type="link" size="small" danger>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="📋 任务管理"
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadTasks}>刷新</Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => {
              setEditingTask(null);
              form.resetFields();
              setModalVisible(true);
            }}>
              创建任务
            </Button>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={tasks}
          rowKey="id"
          loading={loading}
          scroll={{ x: 1200 }}
          pagination={{ pageSize: 20 }}
          locale={{ emptyText: '暂无任务，请点击"创建任务"按钮' }}
        />
      </Card>

      <Modal
        title={editingTask ? '编辑任务' : '创建任务'}
        open={modalVisible}
        onOk={handleCreate}
        onCancel={() => {
          setModalVisible(false);
          setEditingTask(null);
          form.resetFields();
        }}
        okText={editingTask ? '保存修改' : '创建'}
        cancelText="取消"
        width={600}
        destroyOnClose
      >
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item
            name="name"
            label="任务名称"
            rules={[{ required: true, message: '请输入任务名称' }]}
          >
            <Input placeholder="例如：抢心内科专家号" />
          </Form.Item>

          <Form.Item
            name="account_id"
            label="关联账号"
            rules={[{ required: true, message: '请选择账号' }]}
          >
            <Select
              placeholder="选择已登录的账号"
              options={accounts.map(a => ({
                value: a.id,
                label: `${a.phone} ${a.patient_name ? `(${a.patient_name})` : ''}`,
              }))}
            />
          </Form.Item>

          <Space style={{ width: '100%' }} size="middle">
            <Form.Item name="dept_name" label="目标科室">
              <Input placeholder="如：心内科" style={{ width: 200 }} />
            </Form.Item>
            <Form.Item name="doctor_name" label="目标医生">
              <Input placeholder="如：张医生" style={{ width: 200 }} />
            </Form.Item>
          </Space>

          <Space style={{ width: '100%' }} size="middle">
            <Form.Item name="target_date" label="目标日期">
              <Input placeholder="YYYY-MM-DD" style={{ width: 200 }} />
            </Form.Item>
            <Form.Item name="time_slot" label="时段">
              <Select
                placeholder="选择时段"
                options={timeSlotOptions}
                style={{ width: 150 }}
                allowClear
              />
            </Form.Item>
          </Space>

          <Form.Item
            name="schedule_cron"
            label="Cron 调度表达式"
            rules={[{ required: true, message: '请输入cron表达式' }]}
            help="格式: 分 时 日 月 周。例如 0 7 * * 1-5 表示工作日早上7点; 0 15 * * * 表示每天下午3点"
          >
            <Input placeholder="0 7 * * 1-5" />
          </Form.Item>

          <Space style={{ width: '100%' }} size="middle">
            <Form.Item name="time_range_start" label="放号开始">
              <Input placeholder="HH:MM" style={{ width: 150 }} />
            </Form.Item>
            <Form.Item name="time_range_end" label="放号结束">
              <Input placeholder="HH:MM" style={{ width: 150 }} />
            </Form.Item>
          </Space>

          <Space style={{ width: '100%' }} size="middle">
            <Form.Item name="retry_count" label="最大重试" initialValue={3}>
              <InputNumber min={1} max={20} style={{ width: 100 }} />
            </Form.Item>
            <Form.Item name="retry_interval" label="重试间隔(秒)" initialValue={5}>
              <InputNumber min={1} max={60} style={{ width: 120 }} />
            </Form.Item>
            <Form.Item name="poll_interval" label="轮询间隔(秒)" initialValue={2}>
              <InputNumber min={1} max={30} style={{ width: 120 }} />
            </Form.Item>
          </Space>
        </Form>
      </Modal>
    </div>
  );
};

export default TaskManager;
