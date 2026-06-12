import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { ConfigProvider, App as AntApp, theme } from 'antd';
import zhCN from 'antd/locale/zh_CN';

import AppLayout from './components/Layout';
import Dashboard from './pages/Dashboard';
import AccountManager from './pages/AccountManager';
import TaskManager from './pages/TaskManager';
import LogViewer from './pages/LogViewer';

const App: React.FC = () => {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        algorithm: theme.defaultAlgorithm,
        token: {
          colorPrimary: '#1677ff',
          borderRadius: 6,
        },
      }}
    >
      <AntApp>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<AppLayout />}>
              <Route index element={<Dashboard />} />
              <Route path="accounts" element={<AccountManager />} />
              <Route path="tasks" element={<TaskManager />} />
              <Route path="logs" element={<LogViewer />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AntApp>
    </ConfigProvider>
  );
};

export default App;
