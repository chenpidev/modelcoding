import { useEffect, useState, type ReactNode } from 'react';
import { LoginGate } from './LoginGate';
import { isAuthenticated } from '../lib/auth-gate';

/**
 * 仅线上的登录门禁：问服务端 /api/app-config 要不要登录（本地不开），
 * 要的话先看 sessionStorage 里有没有本次标签页的登录状态。
 */
export const AuthGate = ({ children }: { children: ReactNode }) => {
  const [authRequired, setAuthRequired] = useState<boolean | null>(null);
  const [authed, setAuthed] = useState<boolean>(() => isAuthenticated());

  useEffect(() => {
    let cancelled = false;
    fetch('/api/app-config')
      .then((res) => (res.ok ? res.json() : null))
      .then((cfg: { authRequired?: boolean } | null) => {
        if (!cancelled) setAuthRequired(Boolean(cfg?.authRequired));
      })
      .catch(() => {
        if (!cancelled) setAuthRequired(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (authRequired === null) {
    return (
      <div className="flex h-screen items-center justify-center bg-void text-sm text-text-muted">
        加载中…
      </div>
    );
  }

  if (authRequired && !authed) {
    return <LoginGate onSuccess={() => setAuthed(true)} />;
  }

  return <>{children}</>;
};
