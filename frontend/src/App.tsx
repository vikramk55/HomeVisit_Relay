import { Login } from "./Login";
import { Shell } from "./Shell";
import { useAuth } from "./useAuth";

export function App() {
  const auth = useAuth();
  if (!auth.user || !auth.client || !auth.config) {
    return <Login config={auth.config} pending={auth.pending} error={auth.error} onSignIn={role => void auth.signIn(role)}/>;
  }
  return <Shell key={auth.user.id} user={auth.user} api={auth.client} config={auth.config} onLogout={() => void auth.signOut()}/>;
}
