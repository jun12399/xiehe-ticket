import React, { useEffect, useState, useCallback } from 'react';
import {
  Card, Table, Button, Modal, Form, Input, Space, Tag, Popconfirm, message, Typography
} from 'antd';
import { PlusOutlined, ReloadOutlined, LoginOutlined, LogoutOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { accountApi } from '../services/api';
import type { Account, AccountCreate, AccountStatus } from '../types';

const { Text } = Typography;

const statusConfig: Record<AccountStatus, { color: string; text: string }> = {
  active: { color: 'green', text: '已登录' },
  inactive: { color: 'default', text: '未登录' },
  expired: { color: 'orange', text: '已过期' },
  logging_in: { color: 'processing', text: '登录中...' },
};

const AccountManager: React.FC = () => {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [form] = Form.useForm();

  const loadAccounts = useCallback(async () => {
    setLoading(true);
    try {
      const data = await accountApi.list();
      setAccounts(data);
    } catch (e: any) {
      message.error('加载账号失败: ' + (e?.message || '未知错误'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  const handleCreate = async () => {
    try {
      const values = await form.validateFields();
      await accountApi.create(values as AccountCreate);
      message.success('账号添加成功');
      setModalVisible(false);
      form.resetFields();
      loadAccounts();
    } catch (e: any) {
      if (e.errorFields) return; // 表单验证错误
      message.error('添加失败: ' + (e?.response?.data?.detail || e?.message || '未知错误'));
    }
  };

  const handleVerify = async (id: number) => {
    try {
      message.loading({ content: '正在登录验证...', key: 'verify' });
      await accountApi.verify(id);
      message.success({ content: '登录成功！', key: 'verify' });
      loadAccounts();
    } catch (e: any) {
      message.error({ content: '登录失败: ' + (e?.response?.data?.detail || e?.message || '未知错误'), key: 'verify' });
    }
  };

  const handleLogout = async (id: number) => {
    try {
      await accountApi.logout(id);
      message.success('已登出');
      loadAccounts();
    } catch (e: any) {
      message.error('登出失败');
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await accountApi.delete(id);
      message.success('账号已删除');
      loadAccounts();
    } catch (e: any) {
      message.error('删除失败');
    }
  };

  const columns: ColumnsType<Account> = [
    {
      title: 'ID',
      dataIndex: 'id',
      width: 60,
    },
    {
      title: '手机号',
      dataIndex: 'phone',
      render: (phone: string) => <Text strong>{phone}</Text>,
    },
    {
      title: '患者姓名',
      dataIndex: 'patient_name',
      render: (name: string | null) => name || <Text type="secondary">未设置</Text>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      render: (status: AccountStatus) => {
        const cfg = statusConfig[status] || { color: 'default', text: status };
        return <Tag color={cfg.color}>{cfg.text}</Tag>;
      },
    },
    {
      title: '会话有效期',
      dataIndex: 'session_expire_at',
      render: (time: string | null) =>
        time ? new Date(time).toLocaleString('zh-CN') : <Text type="secondary">-</Text>,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'actions',
      width: 280,
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            size="small"
            icon={<LoginOutlined />}
            onClick={() => handleVerify(record.id)}
            loading={record.status === 'logging_in'}
            disabled={record.status === 'logging_in'}
          >
            登录验证
          </Button>
          <Button
            type="link"
            size="small"
            icon={<LogoutOutlined />}
            onClick={() => handleLogout(record.id)}
            disabled={record.status !== 'active'}
          >
            登出
          </Button>
          <Popconfirm
            title="确定删除此账号？"
            description="删除后相关任务也将失效"
            onConfirm={() => handleDelete(record.id)}
            okText="确认删除"
            cancelText="取消"
          >
            <Button type="link" size="small" danger>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Card
        title="🔑 账号管理"
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadAccounts}>刷新</Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalVisible(true)}>
              添加账号
            </Button>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={accounts}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 20 }}
          locale={{ emptyText: '暂无账号，请点击"添加账号"按钮' }}
        />
      </Card>

      <Modal
        title="添加账号"
        open={modalVisible}
        onOk={handleCreate}
        onCancel={() => {
          setModalVisible(false);
          form.resetFields();
        }}
        okText="确认添加"
        cancelText="取消"
        destroyOnClose
      >
        <Form form={form} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item
            name="phone"
            label="手机号"
            rules={[
              { required: true, message: '请输入手机号' },
              { pattern: /^1[3-9]\d{9}$/, message: '请输入有效的手机号' },
            ]}
          >
            <Input placeholder="请输入协和APP注册手机号" maxLength={11} />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password placeholder="请输入协和APP登录密码" />
          </Form.Item>
          <Form.Item name="patient_name" label="患者姓名">
            <Input placeholder="可选，用于挂号的患者姓名" />
          </Form.Item>
          <Form.Item name="patient_id_card" label="患者身份证号">
            <Input placeholder="可选" maxLength={18} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default AccountManager;
