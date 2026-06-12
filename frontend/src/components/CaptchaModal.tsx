import React, { useState } from 'react';
import { Modal, Input, Space, Typography, Image, message } from 'antd';
import { KeyOutlined } from '@ant-design/icons';

const { Text } = Typography;

interface CaptchaModalProps {
  visible: boolean;
  captchaType: 'sms' | 'image';
  phone?: string;
  screenshotUrl?: string;
  onSubmit: (code: string) => void;
  onCancel: () => void;
}

const CaptchaModal: React.FC<CaptchaModalProps> = ({
  visible,
  captchaType,
  phone,
  screenshotUrl,
  onSubmit,
  onCancel,
}) => {
  const [code, setCode] = useState('');

  const handleOk = () => {
    if (!code.trim()) {
      message.warning('请输入验证码');
      return;
    }
    onSubmit(code.trim());
    setCode('');
  };

  const handleCancel = () => {
    setCode('');
    onCancel();
  };

  return (
    <Modal
      title={
        <Space>
          <KeyOutlined />
          <span>
            {captchaType === 'sms' ? '短信验证码' : '图形验证码'}
          </span>
        </Space>
      }
      open={visible}
      onOk={handleOk}
      onCancel={handleCancel}
      okText="提交验证码"
      cancelText="取消"
      destroyOnClose
    >
      <Space direction="vertical" style={{ width: '100%' }}>
        {captchaType === 'sms' && phone && (
          <Text>验证码已发送至 <Text strong>{phone}</Text></Text>
        )}

        {captchaType === 'image' && screenshotUrl && (
          <div style={{ textAlign: 'center' }}>
            <Image
              src={screenshotUrl}
              alt="验证码"
              style={{ maxWidth: 300, maxHeight: 150 }}
              fallback="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
            />
          </div>
        )}

        <Input
          placeholder={captchaType === 'sms' ? '请输入短信验证码' : '请输入图形验证码'}
          value={code}
          onChange={(e) => setCode(e.target.value)}
          onPressEnter={handleOk}
          maxLength={10}
          autoFocus
          prefix={<KeyOutlined />}
        />
      </Space>
    </Modal>
  );
};

export default CaptchaModal;
