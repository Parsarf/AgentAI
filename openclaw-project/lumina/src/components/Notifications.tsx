import { useEffect, useState } from 'react';
import { api } from '../lib/api';
import Toggle from './ui/Toggle';
import Menu from './ui/Menu';

type Preference = { channels: string[]; zone: string; quiet: number[] | null; urgent: boolean; cadence: string };
type Snapshot = { enabled: boolean; preferences: Record<string, Preference>; items: { id: string; subject: string; link: string; body: string; created: number }[] };
const labels: Record<string, string> = { approval: 'Approvals', failure: 'Failed runs', deadline: 'Deadlines', watch: 'Changes', report: 'Reports', brief: 'Morning brief', followup: 'Follow-ups', reminder: 'Reminders' };
const times: Record<string, string> = { immediate: 'Right away', hourly: 'Hourly digest', daily: 'Daily at 8 am' };
const path = '/v1/notifications';
const clock = (minutes: number) => [Math.floor(minutes / 60), minutes % 60].map(v => String(v).padStart(2, '0')).join(':');

export default function Notifications() {
  const [data, setData] = useState<Snapshot>();
  const [kind, setKind] = useState(new URLSearchParams(window.location.search).get('kind') || 'approval');
  const [draft, setDraft] = useState<Preference>();
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    const load = () => api<Snapshot>('GET', path).then(next => {
      if (active) setData(next);
    }).catch(() => { if (active) setMessage('Could not load notifications.'); });
    void load();
    window.addEventListener('lumina-notifications', load);
    return () => { active = false; window.removeEventListener('lumina-notifications', load); };
  }, []);
  const selected = data?.preferences && Object.hasOwn(data.preferences, kind) ? kind : 'approval';
  const current = draft ?? data?.preferences?.[selected];
  if (!data?.enabled || !current) return <section className="panel card set-card" role="status">{message || (data ? 'Notifications are off for this account.' : 'Loading notification preferences…')}</section>;
  const update = (patch: Partial<Preference>) => { setDraft({ ...current, ...patch }); setMessage(''); };
  const save = async () => {
    setBusy(true);
    try {
      setData(await api<Snapshot>('POST', path, { kind: selected, settings: current }));
      setDraft(undefined); setMessage('Saved.');
    } catch { setMessage('Could not save. Check the time zone and quiet hours.'); }
    finally { setBusy(false); }
  };
  return <>
    <section className="panel card set-card notification-settings">
      <h2>Delivery preferences</h2>
      <div className="set-row">Notification type
        <Menu label="Notification type" checkable items={Object.keys(data.preferences).map(id => ({ id, label: labels[id], checked: id === selected,
          onSelect: () => { setKind(id); setMessage(''); } }))}
          trigger={({ props }) => <button type="button" className="chip" {...props} disabled={busy || !!draft}>{labels[selected]}</button>} />
      </div>
      <div className="toggle-list">
        {['in_app', 'email'].map(channel => <Toggle key={channel} label={channel === 'email' ? 'Email' : 'In Lumina'}
          hint={channel === 'email' ? 'A short subject and a link. Turn off and save to unsubscribe.' : undefined}
          disabled={busy} checked={current.channels.includes(channel)} onChange={on => update({ channels: on ? [...current.channels, channel] : current.channels.filter(c => c !== channel) })} />)}
      </div>
      <div className="set-row">Delivery time
        <Menu label="Delivery time" checkable items={Object.entries(times).map(([id, label]) => ({ id, label, checked: id === current.cadence, onSelect: () => update({ cadence: id }) }))}
          trigger={({ props }) => <button type="button" className="chip" {...props} disabled={busy}>{times[current.cadence]}</button>} />
      </div>
      <label className="set-row">Time zone<input className="input" value={current.zone} disabled={busy} onChange={e => update({ zone: e.target.value })} placeholder="America/Los_Angeles" /></label>
      <Toggle label="Quiet hours" checked={!!current.quiet} disabled={busy} onChange={on => update({ quiet: on ? [1320, 480] : null })} />
      {current.quiet?.map((minute, index) => <label key={index} className="set-row">{index ? 'Until' : 'From'}
        <input type="time" className="input" value={clock(minute)} disabled={busy} onChange={e => {
          if (!e.target.value) return;
          const [h, m] = e.target.value.split(':').map(Number);
          update({ quiet: current.quiet!.map((v, i) => i === index ? h * 60 + m : v) });
        }} /></label>)}
      <Toggle label="Deliver urgent updates immediately" hint="Even during quiet hours" checked={current.urgent} disabled={busy} onChange={urgent => update({ urgent })} />
      <div className="set-row"><button className="btn primary" type="button" disabled={busy || !draft} onClick={save}>Save changes</button>
        <button className="btn" type="button" disabled={busy || !draft} onClick={() => { setDraft(undefined); setMessage(''); }}>Discard</button>
        <span role="status">{message}</span></div>
    </section>
    <section className="panel card set-card"><h2>Recent notifications</h2>
      {data.items.length === 0 && <p className="faint">No recent notifications.</p>}
      {data.items.map(item => <a className="set-row" key={item.id} href={item.link}>{item.subject} {item.body}
        <small>{new Date(item.created * 1000).toLocaleString()}</small></a>)}
    </section>
  </>;
}
