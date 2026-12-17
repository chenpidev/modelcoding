/**
 * ModelCoding 前端登录门禁（仅演示环境）。
 *
 * 模仿 spacetaskscheduler 的简化做法：账号密码写在前端里，登录状态放
 * sessionStorage，关闭标签页即失效。它只是一层演示用的访问门禁，
 * 不能当作生产级身份认证。
 *
 * 是否启用由服务端 /api/app-config 的 authRequired 决定：本地（run.ps1）
 * 不开；线上 systemd 设了 MODELCODING_AUTH=1 才显示登录页。
 */

export const AUTH_SESSION_KEY = 'modelcoding-auth-session';
export const AUTH_USERNAME = 'admin';
export const AUTH_PASSWORD = '123456';

const AUTHENTICATED_VALUE = 'authenticated';

export const isAuthenticated = (): boolean => {
  try {
    return window.sessionStorage.getItem(AUTH_SESSION_KEY) === AUTHENTICATED_VALUE;
  } catch {
    return false;
  }
};

export const login = (username: string, password: string): boolean => {
  const valid =
    String(username ?? '').trim() === AUTH_USERNAME && String(password ?? '') === AUTH_PASSWORD;
  if (!valid) return false;
  try {
    window.sessionStorage.setItem(AUTH_SESSION_KEY, AUTHENTICATED_VALUE);
  } catch {
    // sessionStorage 不可用时也放行（只在当前内存里有效）
  }
  return true;
};

export const clearAuthentication = (): void => {
  try {
    window.sessionStorage.removeItem(AUTH_SESSION_KEY);
  } catch {
    // ignore
  }
};
