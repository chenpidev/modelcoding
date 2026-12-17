import { useState, type FormEvent } from 'react';
import { ArrowRight, Eye, EyeOff, Key, User } from '@/lib/lucide-icons';
import { AUTH_PASSWORD, AUTH_USERNAME, login } from '../lib/auth-gate';

interface LoginGateProps {
  onSuccess: () => void;
}

/**
 * 登录页（仅线上启用）：账号 admin / 密码 123456 的演示门禁，
 * 样子参考 spacetaskscheduler 的登录页，配色沿用 ModelCoding 的深色主题。
 */
export const LoginGate = ({ onSuccess }: LoginGateProps) => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');
    if (!login(username, password)) {
      setError('账号或密码错误，请检查后重新输入。');
      return;
    }
    onSuccess();
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-void px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="mb-4 flex items-center justify-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-gradient-to-br from-accent to-node-interface text-xs font-bold text-white shadow-glow">
            MC
          </div>
          <span className="text-base font-semibold tracking-tight text-text-primary">ModelCoding</span>
        </div>

        <div className="rounded-2xl border border-border-subtle bg-surface p-7 shadow-2xl">
          <div className="mb-6">
            <div className="mb-1 text-[10px] font-medium tracking-[0.2em] text-accent uppercase">
              ModelCoding
            </div>
            <h1 className="text-lg font-semibold text-text-primary">登录 ModelCoding</h1>
            <p className="mt-1 text-xs text-text-muted">
              请输入账号和密码，进入 SysML v2 模型追溯工作台
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <label className="block">
              <span className="mb-1.5 block text-xs text-text-secondary">账号</span>
              <span className="relative block">
                <User className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-text-muted" />
                <input
                  name="username"
                  type="text"
                  autoComplete="username"
                  autoFocus
                  placeholder="请输入账号"
                  value={username}
                  onChange={(e) => {
                    setUsername(e.target.value);
                    setError('');
                  }}
                  className="w-full rounded-lg border border-border-subtle bg-elevated py-2 pr-3 pl-9 text-sm text-text-primary placeholder:text-text-muted focus:border-accent focus:outline-none"
                />
              </span>
            </label>

            <label className="block">
              <span className="mb-1.5 block text-xs text-text-secondary">密码</span>
              <span className="relative block">
                <Key className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-text-muted" />
                <input
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="请输入密码"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    setError('');
                  }}
                  className="w-full rounded-lg border border-border-subtle bg-elevated py-2 pr-10 pl-9 text-sm text-text-primary placeholder:text-text-muted focus:border-accent focus:outline-none"
                />
                <button
                  type="button"
                  aria-label={showPassword ? '隐藏密码' : '显示密码'}
                  title={showPassword ? '隐藏密码' : '显示密码'}
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute top-1/2 right-2 -translate-y-1/2 rounded p-1 text-text-muted transition-colors hover:bg-hover hover:text-text-primary"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </span>
            </label>

            {error && (
              <p role="alert" className="text-xs text-red-400">
                {error}
              </p>
            )}

            <button
              type="submit"
              className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-gradient-to-r from-accent to-accent-dim px-4 py-2.5 text-sm font-medium text-white shadow-glow transition-all hover:-translate-y-0.5 hover:shadow-lg"
            >
              登录
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-5 rounded-lg border border-border-subtle bg-elevated px-3 py-2 text-[11px] leading-relaxed text-text-muted">
            默认体验账号：<span className="font-mono text-text-secondary">{AUTH_USERNAME}</span> ／ 密码：
            <span className="font-mono text-text-secondary">{AUTH_PASSWORD}</span>
            <br />
            登录状态只保存在当前标签页，关闭标签页后失效。
          </div>
        </div>

        <p className="mt-4 text-center text-[10px] text-text-muted">
          仅供学习研究 · 非商业使用 · 基于 GitNexus 1.6.12 改造。前端登录门禁仅用于演示环境，不是生产级身份认证。
        </p>
      </div>
    </div>
  );
};
