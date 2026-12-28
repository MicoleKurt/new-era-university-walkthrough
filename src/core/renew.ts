const KEY = 'neu-walk:renewed';

/**
 * The browser may show a page of some minutes ago, whose files went away when a new version was published. Fetches the new page and
 * loads it, but not twice in a minute. Returns whether it does.
 */
export async function renewPage(): Promise<boolean> {
  try {
    const last = Number(sessionStorage.getItem(KEY));
    if (Date.now() - last < 60_000) return false;
    sessionStorage.setItem(KEY, String(Date.now()));
    if (!(await fetch(location.href, { cache: 'reload' })).ok) return false;
  } catch {
    return false;
  }
  location.reload();
  return true;
}

