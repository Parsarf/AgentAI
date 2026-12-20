import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import Menu from './ui/Menu';

const providers = { asana_board: 'Asana', github_issues: 'GitHub Issues' };
type Provider = keyof typeof providers;
type Connection = { id: string; service: Provider; identity: string };
export default function Boards() {
  const [provider, choose] = useState<Provider>('asana_board');
  const [connections, set] = useState<Connection[]>([]);
  const [note, tell] = useState('');
  const [busy, wait] = useState(false);
  const [report, show] = useState('');
  const load = () => api('GET', '/v1/integrations').then(r => set((r.connections || []).filter((c: Connection) => Object.hasOwn(providers, c.service))));
  useEffect(() => { void load().catch(() => tell('Could not load boards.')); }, []);
  return <section className="panel card set-card">
    <h2>Project boards</h2>
    <form className="set-card" onSubmit={async e => {
      e.preventDefault();
      const form = e.currentTarget;
      const values = new FormData(form);
      const token = form.elements.namedItem('token') as HTMLInputElement;
      token.value = '';
      wait(true);
      try {
        await api('POST', '/v1/boards/link', { provider, board: values.get('board'), token: values.get('token'), zone: Intl.DateTimeFormat().resolvedOptions().timeZone });
        tell('Connected for reading. Manage permissions in Access.'); form.reset(); await load();
      } catch { tell('Could not connect. Check the project and token permissions.'); }
      finally { wait(false); }
    }}>
      <Menu label="Board provider" checkable items={(Object.keys(providers) as Provider[]).map(id => ({ id, label: providers[id], checked: id === provider, onSelect: () => choose(id) }))}
        trigger={({ props }) => <button type="button" className="chip" {...props} disabled={busy}>{providers[provider]}</button>} />
      <label>{provider === 'asana_board' ? 'Project ID' : 'Repository (owner/name)'}<input className="input" key={provider} name="board" required /></label>
      <label>Access token<input className="input" key={provider + '-token'} type="password" autoComplete="off" name="token" required /></label>
      <p className="faint">Use a token limited to the selected project or repository. Reconnecting replaces the previous connection and clears its local history.</p>
      <button type="submit" className="btn" disabled={busy}>Connect for reading</button>
    </form>
    {connections.map(c => <div className="set-row" key={c.id}>{providers[c.service]} · {c.identity}
      <button className="btn" type="button" disabled={busy} onClick={async () => {
        wait(true); tell(''); show('');
        try {
          const result = await api('POST', '/v1/boards/status', { connection: c.id, board: c.identity, operation: 'report' });
          show(result.message || 'No tasks.');
        } catch { tell('Could not refresh this project. Check its permissions.'); }
        finally { wait(false); }
      }}>Status report</button></div>)}
    <p role="status">{busy ? 'Working…' : note}</p>
    {report && <div>{report.split('\n').map((line, i) => <p key={i}>{line}</p>)}</div>}
  </section>;
}
