import { UserManager, WebStorageStateStore } from "oidc-client-ts";
import type { Config } from "./models";

export function oidcManager(config: NonNullable<Config["oidc"]>): UserManager {
  return new UserManager({
    ...config,
    redirect_uri: window.location.origin + "/auth/callback",
    post_logout_redirect_uri: window.location.origin,
    response_type: "code",
    automaticSilentRenew: false,
    loadUserInfo: false,
    userStore: new WebStorageStateStore({ store: window.sessionStorage }),
    stateStore: new WebStorageStateStore({ store: window.sessionStorage }),
  });
}
