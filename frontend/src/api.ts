import type { Advice, Audit, Command, CommandResult, Config, Nurse, Principal, Role, VisitCase } from "./models";

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, token?: string, body?: unknown, method = "GET", signal?: AbortSignal): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (token) headers.Authorization = "Bearer " + token;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch("/api" + path, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal,
    cache: "no-store", credentials: "omit",
  });
  if (!response.ok) {
    const result: unknown = await response.json().catch(() => null);
    const detail = result && typeof result === "object" && "detail" in result && typeof result.detail === "string"
      ? result.detail : "The request could not be completed.";
    throw new ApiError(response.status, detail);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export const publicApi = {
  config: () => request<Config>("/config"),
  login: (role: Role) => request<{ access_token: string; user: Principal }>("/auth/dev/login", undefined, { role }, "POST"),
};

export class ApiClient {
  constructor(private readonly token: string, private readonly onUnauthorized: () => void = () => undefined) {}
  private async call<T>(path: string, body?: unknown, method = "GET", signal?: AbortSignal): Promise<T> {
    try {
      return await request<T>(path, this.token, body, method, signal);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) this.onUnauthorized();
      throw error;
    }
  }
  me = () => this.call<Principal>("/auth/me");
  logout = () => this.call<void>("/auth/logout", undefined, "POST");
  cases = (signal?: AbortSignal) => this.call<VisitCase[]>("/cases", undefined, "GET", signal);
  roster = (signal?: AbortSignal) => this.call<Nurse[]>("/roster", undefined, "GET", signal);
  audit = (id: string, signal?: AbortSignal) => this.call<Audit[]>("/cases/" + encodeURIComponent(id) + "/audit", undefined, "GET", signal);
  command = (id: string, command: Command) => this.call<CommandResult>("/cases/" + encodeURIComponent(id) + "/commands", command, "POST");
  advice = (id: string, version: number) => this.call<Advice>("/cases/" + encodeURIComponent(id) + "/advice", { expected_version: version }, "POST");
  reset = () => this.call<{ status: string }>("/reset", undefined, "POST");
}
