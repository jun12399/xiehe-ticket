import React, { useEffect, useState, useCallback } from 'react';
import { Card, Col, Row, Statistic, List, Tag, Typography, Spin } from 'antd';
import {
  UserOutlined,
  ScheduleOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons';
import { accountApi, taskApi, logApi } from '../services/api';
import type { Account, Task, GrabLog } from '../types';
import TaskStatusBadge from '../components/TaskStatusBadge';

const { Text } = Typography;

const Dashboard: React.FC = () => {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [recentLogs, setRecentLogs] = useState<GrabLog[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    try {
      const [accData, taskData, logData] = await Promise.all([
        accountApi.list(),
        taskApi.list(),
        logApi.list({ page: 1, page_size: 10 }),
      ]);
      setAccounts(accData);
      setTasks(taskData);
      setRecentLogs(logData.items);
    } catch (e) {
      console.error('加载数据失败:', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    // 每30秒刷新
    const timer = setInterval(loadData, 30000);
    return () => clearInterval(timer);
  }, [loadData]);

  const activeAccounts = accounts.filter(a => a.status === 'active').length;
  const successTasks = tasks.filter(t => t.status === 'success').length;
  const failedTasks = tasks.filter(t => t.status === 'failed').length;
  const runningTasks = tasks.filter(t => t.status === 'running').length;

  const logStatusColor: Record<string, string> = {
    info: 'blue',
    success: 'green',
    warning: 'orange',
    error: 'red',
    captcha_required: 'purple',
  };

  if (loading) {
    return <Spin size="large" style={{ display: 'block', margin: '100px auto' }} />;
  }

  return (
    <div>
      <Row gutter={16}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="活跃账号"
              value={activeAccounts}
              suffix={`/ ${accounts.length}`}
              prefix={<UserOutlined />}
              valueStyle={{ color: '#1677ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="总任务数"
              value={tasks.length}
              prefix={<ScheduleOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="成功次数"
              value={successTasks}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="失败次数"
              value={failedTasks}
              prefix={<CloseCircleOutlined />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: 24 }}>
        <Col xs={24} md={12}>
          <Card title="📋 任务状态" bodyStyle={{ padding: 0 }}>
            {tasks.length === 0 ? (
              <div style={{ padding: 24, textAlign: 'center', color: '#999' }}>
                暂无任务，请先在「任务管理」中创建
              </div>
            ) : (
              <List
                dataSource={tasks.slice(0, 8)}
                renderItem={(task) => (
                  <List.Item style={{ padding: '12px 24px' }}>
                    <List.Item.Meta
                      title={task.name}
                      description={
                        <Text type="secondary">
                          {task.dept_name && `科室: ${task.dept_name}`}
                          {task.doctor_name && ` | 医生: ${task.doctor_name}`}
                          {task.target_date && ` | ${task.target_date}`}
                        </Text>
                      }
                    />
                    <TaskStatusBadge status={task.status} />
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
        <Col xs={24} md={12}>
          <Card title="📜 最近日志" bodyStyle={{ padding: 0 }}>
            {recentLogs.length === 0 ? (
              <div style={{ padding: 24, textAlign: 'center', color: '#999' }}>
                暂无日志
              </div>
            ) : (
              <List
                dataSource={recentLogs}
                renderItem={(log) => (
                  <List.Item style={{ padding: '8px 24px' }}>
                    <List.Item.Meta
                      title={
                        <Text ellipsis style={{ maxWidth: '100%' }}>
                          <Tag color={logStatusColor[log.status] || 'default'}>
                            {log.status}
                          </Tag>
                          {log.message}
                        </Text>
                      }
                      description={
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          {new Date(log.created_at).toLocaleString('zh-CN')}
                        </Text>
                      }
                    />
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
      </Row>

      {runningTasks > 0 && (
        <Card style={{ marginTop: 24 }} title="⚡ 运行中的任务">
          <List
            dataSource={tasks.filter(t => t.status === 'running')}
            renderItem={(task) => (
              <List.Item>
                <List.Item.Meta
                  title={task.name}
                  description={`Cron: ${task.schedule_cron}`}
                />
                <Tag color="processing">运行中</Tag>
              </List.Item>
            )}
          />
        </Card>
      )}
    </div>
  );
};

export default Dashboard;
