export function isProfileUsername(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0 &&
    Array.from(value).length <= 50 && !/[\/\\\u0000-\u001f\u007f]/.test(value) && value !== '.' && value !== '..';
}

export function profileHref(username: string) {
  return { pathname: '/users/[username]' as const, params: { username } };
}

export function profileUrl(username: string) {
  return `https://forma.oryvanta.xyz/users/${encodeURIComponent(username)}`;
}
