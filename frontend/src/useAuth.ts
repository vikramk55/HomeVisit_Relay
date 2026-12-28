import { useCallback, useEffect, useRef, useState } from "react";
import type { UserManager } from "oidc-client-ts";
import { ApiClient, publicApi } from "./api";
import { oidcManager } from "./identity";
import type { Config, Principal, Role } from "./models";
import { errorMessage } from "./workspaceUtils";

const DEMO_STORAGE = "homevisit.demo.session";
export function useAuth() {
  const [config, setConfig] = useState<Config>();
  const [user, setUser] = useState<Principal>();
  const [client, setClient] = useState<ApiClient>();
  const [pending, setPending] = useState(true);
  const [error, setError] = useState("");
  const manager = useRef<UserManager | undefined>(undefined);
  const accept = useCallback(async (token: string) => {
    const api = new ApiClient(token, () => {
      sessionStorage.removeItem(DEMO_STORAGE);
      void manager.current?.removeUser().catch(() => undefined);
      setUser(undefined); setClient(undefined);
      setError("Session expired or access was revoked. Sign in again.");
    });
    const principal = await api.me();
    setClient(api);
    setUser(principal);
  }, []);
  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const mode = await publicApi.config();
        if (!active) return;
        setConfig(mode);
        if (mode.auth_mode === "demo") {
          const token = sessionStorage.getItem(DEMO_STORAGE);
          if (token) await accept(token);
        } else if (mode.oidc) {
          manager.current = oidcManager(mode.oidc);
          const result = location.pathname === "/auth/callback"
            ? await manager.current.signinRedirectCallback()
            : await manager.current.getUser();
          if (location.pathname === "/auth/callback") history.replaceState({}, "", "/");
          if (result && !result.expired) await accept(result.access_token);
        }
      } catch (exc) {
        if (active) { sessionStorage.removeItem(DEMO_STORAGE); setError(errorMessage(exc)); }
      } finally { if (active) setPending(false); }
    }
    void initialize();
    return () => { active = false; };
  }, [accept]);
  async function signIn(role?: Role) {
    setPending(true); setError("");
    try {
      if (config?.auth_mode === "demo" && role) {
        const result = await publicApi.login(role);
        sessionStorage.setItem(DEMO_STORAGE, result.access_token);
        await accept(result.access_token);
      } else if (manager.current) await manager.current.signinRedirect();
    } catch (exc) { setError(errorMessage(exc)); }
    finally { setPending(false); }
  }
  async function signOut() {
    setPending(true);
    try {
      if (config?.auth_mode === "demo") await client?.logout();
      else if (manager.current) await manager.current.signoutRedirect();
    } catch { setError("Sign-out request could not be confirmed; local session was cleared."); }
    finally {
      sessionStorage.removeItem(DEMO_STORAGE);
      if (manager.current) await manager.current.removeUser().catch(() => undefined);
      setUser(undefined); setClient(undefined); setPending(false);
    }
  }
  return { config, user, client, pending, error, signIn, signOut };
}
