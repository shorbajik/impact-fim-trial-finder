/* IMPACT-FIM Trial Finder: hosted mode (GitHub Pages + Supabase).
   On claude.ai the page uses claude.ai's own sign-in, database and Claude.
   Elsewhere, when config.js has Supabase settings, this file supplies the same
   small interface (window.claude.use('db'|'sample'|'user'|'downloads')) backed by Supabase. */
(function () {
  const cfg = window.FIM_CONFIG || {};
  if (window.claude || !cfg.supabaseUrl || !cfg.supabaseAnonKey) return;

  const err = (code, message) => Object.assign(new Error(message || code), { code });
  let sb, session = null, role = null, myName = '';

  const ready = (async () => {
    const { createClient } = await import(cfg.supabaseLib || 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm');
    sb = createClient(cfg.supabaseUrl, cfg.supabaseAnonKey, { auth: { persistSession: true, detectSessionInUrl: true } });
    ({ data: { session } } = await sb.auth.getSession());
    if (session) {
      const r = await sb.rpc('my_role');
      role = r.data || null;
      const email = session.user.email;
      const m = await sb.from('members').select('name').eq('email', email).maybeSingle();
      myName = m.data?.name || email;
    }
    sb.auth.onAuthStateChange((ev) => { if (ev === 'SIGNED_OUT') location.reload(); });
  })();

  const email = () => session?.user?.email || null;
  const writer = () => ['owner', 'editor', 'contributor'].includes(role);
  const split = (path) => { const i = path.indexOf('/'); return [path.slice(0, i), path.slice(i + 1)]; };
  const snapDoc = (id, data) => ({ id, exists: data != null, data: () => data });
  const fail = (e) => { throw err(e.code === '42501' ? 'invalid_argument' : (e.code || 'error'), e.message); };

  /* ---------- db: the Firestore-like calls the page makes ---------- */
  const db = {
    collection(coll) {
      return {
        onSnapshot(next, onError) {
          (async () => {
            const queue = []; let loaded = false;
            const emit = (changes) => next({ metadata: { fromCache: false }, docChanges: () => changes });
            sb.channel('docs-' + coll)
              .on('postgres_changes', { event: '*', schema: 'public', table: 'docs', filter: 'coll=eq.' + coll }, (p) => {
                const ch = p.eventType === 'DELETE'
                  ? { type: 'removed', doc: snapDoc(p.old.id, null) }
                  : { type: 'modified', doc: snapDoc(p.new.id, p.new.data) };
                loaded ? emit([ch]) : queue.push(ch);
              })
              .subscribe();
            const rows = [];
            for (let from = 0; ; from += 1000) {
              const { data, error } = await sb.from('docs').select('id,data').eq('coll', coll).range(from, from + 999);
              if (error) return onError && onError(err(error.code || 'unavailable', error.message));
              rows.push(...data);
              if (data.length < 1000) break;
            }
            emit(rows.map((r) => ({ type: 'added', doc: snapDoc(r.id, r.data) })));
            loaded = true;
            if (queue.length) emit(queue.splice(0));
          })();
          return () => {};
        },
      };
    },
    doc(path) {
      const [coll, id] = split(path);
      return {
        async get() {
          const { data, error } = await sb.from('docs').select('data').eq('coll', coll).eq('id', id).maybeSingle();
          if (error) fail(error);
          return snapDoc(id, data ? data.data : null);
        },
        async set(data) {
          if (!writer()) throw err('invalid_argument');
          const { error } = await sb.from('docs').upsert({ coll, id, data, updated_at: new Date().toISOString(), updated_by: email() });
          if (error) fail(error);
        },
        async update(patch) {
          if (!writer()) throw err('invalid_argument');
          const { error } = await sb.rpc('doc_merge', { c: coll, i: id, patch });
          if (error) fail(error);
        },
      };
    },
  };

  /* ---------- Claude, through the "claude" Edge Function ---------- */
  const sample = {
    async json(prompt, opts = {}) {
      const { data: { session: s } } = await sb.auth.getSession();
      const r = await fetch(cfg.supabaseUrl + '/functions/v1/claude', {
        method: 'POST', signal: opts.signal,
        headers: { 'Content-Type': 'application/json', apikey: cfg.supabaseAnonKey, Authorization: 'Bearer ' + (s?.access_token || '') },
        body: JSON.stringify({ prompt, tier: opts.modelTier || 'default' }),
      });
      const out = await r.json().catch(() => ({}));
      if (!r.ok) throw err('claude_' + r.status, out.error || 'Claude request failed');
      const text = String(out.text || '').replace(/^\s*```(?:json)?\s*|\s*```\s*$/g, '');
      try { return JSON.parse(text); } catch {}
      const a = text.indexOf('{'), b = text.lastIndexOf('}');
      if (a >= 0 && b > a) return JSON.parse(text.slice(a, b + 1));
      throw err('bad_json', 'Claude did not return JSON');
    },
  };

  /* ---------- who is signed in ---------- */
  const user = {
    async id() { return email(); },
    async isOwner() { return role === 'owner'; },
    async canEdit() { return role === 'owner' || role === 'editor'; },
    async can(what) { return what === 'data.write' ? writer() : !!role; },
    async me() { return { name: myName }; },
    async profiles(ids) {
      const { data } = await sb.from('members').select('email,name').in('email', ids);
      return Object.fromEntries((data || []).map((m) => [m.email, { name: m.name || m.email }]));
    },
  };

  const downloads = {
    async save({ filename, data }) {
      const blob = data instanceof Blob ? data : new Blob([data], { type: 'text/csv;charset=utf-8' });
      const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: filename });
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    },
  };

  const caps = { db, sample, user, downloads };
  window.claude = {
    async use(name) {
      await ready;
      if (!session || !role) return name === 'user' ? user : null; // not signed in, or not on the team list
      return caps[name] || null;
    },
  };

  /* ---------- sign-in box (magic link by email) ---------- */
  window.FIM_HOSTED = {
    async accountBox(el) {
      await ready;
      if (session && !role) {
        el.innerHTML = `<span><b>${email()}</b><br><span class="role">Not on the team list. <a href="#" id="fimOut">Sign out</a></span></span>`;
        el.querySelector('#fimOut').onclick = (e) => { e.preventDefault(); sb.auth.signOut(); };
        return 'Your email is not on the team list yet. Ask the owner to add it.';
      }
      el.innerHTML = `<form id="fimIn" style="display:flex;gap:6px;align-items:center">
        <input type="email" required placeholder="you@university.edu" aria-label="Email" style="padding:6px 8px;border-radius:6px;border:1px solid #9ab;min-width:190px">
        <button style="padding:6px 10px;border-radius:6px;border:0;background:#c2185b;color:#fff;font-weight:700;cursor:pointer">Email me a sign-in link</button></form>`;
      el.querySelector('#fimIn').onsubmit = async (e) => {
        e.preventDefault();
        const addr = e.target.querySelector('input').value.trim();
        const { error } = await sb.auth.signInWithOtp({ email: addr, options: { emailRedirectTo: location.href.split('#')[0], shouldCreateUser: true } });
        el.textContent = error ? 'Could not send the link: ' + error.message : 'Check your email for the sign-in link.';
      };
      return 'Sign in with your email to see the team’s extracted data.';
    },
    signOutLink(el) {
      const a = Object.assign(document.createElement('a'), { href: '#', textContent: 'Sign out' });
      a.style.cssText = 'margin-left:10px;font-size:12px;color:inherit';
      a.onclick = (e) => { e.preventDefault(); sb.auth.signOut(); };
      el.appendChild(a);
    },
  };
})();
