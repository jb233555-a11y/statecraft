import React, {useEffect, useState} from "react";

async function request(token, action, fields = {}) {
    const response = await fetch('/api/email', {
        method: 'POST',
        headers: {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'},
        body: JSON.stringify({action, ...fields})
    });
    if (!response.ok) throw new Error(String(response.status));
    return response.json();
}

export default function PhaseEmail({token}) {
    const [status, setStatus] = useState(null);
    const [pending, setPending] = useState(false);
    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState('');
    useEffect(() => {
        let mounted = true;
        if (token && typeof fetch === 'function') {
            request(token, 'status').then(result => {
                if (mounted) setStatus(result);
            }).catch(() => {});
        }
        return () => { mounted = false; };
    }, [token]);
    if (!status || (!status.available && !status.active)) return null;
    const action = status.active ? 'disable' : pending ? 'verify' : 'request';
    async function submit(event) {
        event.preventDefault();
        const fields = Object.fromEntries(new FormData(event.currentTarget));
        setBusy(true);
        try {
            const result = await request(token, action, fields);
            setStatus({...status, ...result});
            setPending(!!result.sent);
            setMessage(result.sent ? 'Check your inbox. Your code expires in 10 minutes.'
                : result.active ? 'Email alerts enabled.' : 'Email alerts turned off.');
        } catch (error) {
            setMessage(error.message === '429' ? 'Please wait a minute before trying again.'
                : error.message !== '400' ? 'Could not confirm changes. Please try again.'
                : pending ? 'Invalid or expired code.' : 'Check your email address.');
        } finally {
            setBusy(false);
        }
    }
    return <details className="mb-3">
        <summary>Multiplayer phase emails · {status.active ? 'On' : 'Off'}</summary>
        <p>Get an email when a multiplayer game you play enters a new phase.</p>
        <form onSubmit={submit}>
            {!status.active && (pending ?
                <input key="code" aria-label="Verification code" name="code" inputMode="numeric"
                       pattern="[0-9]{6}" required placeholder="Six-digit code"/> :
                <input key="email" aria-label="Email address" type="email" name="email" required placeholder="Email address"/>)}
            <button disabled={busy} type="submit">{status.active ? 'Turn off' : pending ? 'Verify and enable' : 'Send code'}</button>
            {pending && <button disabled={busy} type="button" onClick={() => {
                setPending(false);
                setMessage('');
            }}>Start over</button>}
        </form>
        <p role="status">{message}</p>
    </details>;
}
