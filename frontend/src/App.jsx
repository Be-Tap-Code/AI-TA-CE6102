import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";
import Composer from "./components/Composer";
import Message from "./components/Message";
import { Banner, Icon, IconButton, SegmentedControl, Spinner, useToast } from "./components/ui";
import useTheme from "./hooks/useTheme";
import { LANGS, STRINGS, loadLang, saveLang } from "./i18n";

function HealthDot({ health, t }) {
  const llmOn = health?.llm === "online";
  return (
    <span className="inline-flex items-center gap-1.5 text-footnote text-label-2" title={JSON.stringify(health)}>
      <span className={`h-2 w-2 rounded-full ${health ? (llmOn ? "bg-success" : "bg-danger") : "bg-label-4"}`} />
      <span className="hidden sm:inline">{llmOn ? t.online : t.offline}</span>
    </span>
  );
}

export default function App() {
  const [lang, setLang] = useState(loadLang);
  const t = STRINGS[lang];
  const { isDark, toggleTheme } = useTheme();
  const toast = useToast();

  const [threads, setThreads] = useState([]);
  const [thread, setThread] = useState(null);
  const [stage, setStage] = useState("task");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(null);
  const [health, setHealth] = useState(null);
  const [degraded, setDegraded] = useState(null);
  const [webSuggestion, setWebSuggestion] = useState(null); // {message} when the KB had nothing relevant
  const [sidebar, setSidebar] = useState(false);
  const bottom = useRef(null);

  const refreshThreads = useCallback(() => api.listThreads().then(setThreads).catch(() => {}), []);

  useEffect(() => {
    document.documentElement.lang = lang;
    saveLang(lang);
  }, [lang]);

  useEffect(() => {
    refreshThreads();
    const poll = () => api.health().then(setHealth).catch(() => setHealth({ llm: "offline" }));
    poll();
    const id = setInterval(poll, 60000);
    return () => clearInterval(id);
  }, [refreshThreads]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [thread?.messages?.length, status]);

  const openThread = async (id) => {
    const data = await api.getThread(id);
    setThread(data);
    const last = data.messages[data.messages.length - 1];
    if (last) setStage(last.stage);
    setSidebar(false);
  };

  // the student's last real question (a "More hints" turn has no text of its own)
  const lastQuestion = () => {
    const msgs = thread?.messages || [];
    for (let i = msgs.length - 1; i >= 0; i--) {
      const m = msgs[i];
      if (m.role === "user" && !/^[(（]/.test(m.content)) return m.content;
    }
    return "";
  };

  const newThread = () => {
    setThread(null);
    setStage("task");
    setSidebar(false);
  };

  const send = async (action, message, web = false) => {
    setBusy(true);
    setStatus(web ? "searchingWeb" : "retrieving");
    setDegraded(null);
    setWebSuggestion(null);
    try {
      let current = thread;
      if (!current) {
        current = await api.createThread(lang);
        setThread(current);
      }
      const optimistic = {
        id: `tmp-${Date.now()}`,
        role: "user",
        content: message || t.moreHints,
        stage,
        tier: current.tier,
      };
      setThread((th) => ({ ...(th || current), messages: [...((th || current).messages || []), optimistic] }));
      await api.turn(current.id, { action, message, stage, lang, web }, (event, data) => {
        if (event === "state") setThread((th) => ({ ...th, tier: data.tier, question_no: data.question_no }));
        else if (event === "sources") {
          setDegraded(data.degraded);
          setStatus(web ? "searchingWeb" : "generating");
        } else if (event === "web_sources") setStatus("generating");
        else if (event === "thinking") setStatus("thinking");
        else if (event === "critic") setStatus("critic");
        else if (event === "rewrite") setStatus("rewrite");
        else if (event === "web_error") toast.error(`${t.webError}: ${data.message}`);
        else if (event === "retry") setStatus("retry");
        else if (event === "answer" && data.suggest_web) setWebSuggestion({ message: message || lastQuestion() });
        else if (event === "error") toast.error(`${t.error}: ${data.message}`);
      });
      const fresh = await api.getThread(current.id);
      setThread(fresh);
      refreshThreads();
    } catch (err) {
      toast.error(`${t.error}: ${err.message}`);
    } finally {
      setBusy(false);
      setStatus(null);
    }
  };

  const verifyLog = async () => {
    try {
      const r = await api.verifyLog();
      r.ok ? toast.success(t.logOk(r.records)) : toast.error(`${t.logBad} ${r.message}`);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const messages = thread?.messages || [];
  const tier = thread?.tier || 1;
  let lastQ = 0;

  return (
    <div className="flex h-dvh overflow-hidden bg-bg text-label">
      {/* sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-72 flex-col border-r border-separator bg-surface-2 transition-transform md:static md:translate-x-0 ${
          sidebar ? "translate-x-0 shadow-xl" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-4 pb-2 pt-4">
          <div>
            <div className="text-headline font-semibold">{t.appTitle}</div>
            <div className="text-caption text-label-3">CE6102 · AI CUP 2026</div>
          </div>
          <IconButton icon="plus" label={t.newChat} variant="tinted" onClick={newThread} />
        </div>
        <div className="px-4 pb-1 pt-3 text-caption font-medium uppercase tracking-wide text-label-3">{t.threads}</div>
        <nav className="flex-1 overflow-y-auto px-2 pb-2">
          {threads.length === 0 && <div className="px-2 py-3 text-footnote text-label-3">{t.noThreads}</div>}
          {threads.map((th) => (
            <button
              key={th.id}
              type="button"
              onClick={() => openThread(th.id)}
              className={`block w-full truncate rounded-lg px-3 py-2 text-left text-subhead ${
                thread?.id === th.id ? "bg-accent-tint text-accent-text" : "text-label hover:bg-fill"
              }`}
            >
              {th.title || `#${th.id}`}
            </button>
          ))}
        </nav>
        <div className="flex gap-2 border-t border-separator p-3">
          <a
            href={api.exportLogUrl(thread?.id)}
            className="flex-1 rounded-lg bg-fill px-2 py-1.5 text-center text-footnote text-label hover:bg-fill-2"
          >
            {t.exportLog}
          </a>
          <button
            type="button"
            onClick={verifyLog}
            className="flex-1 rounded-lg bg-fill px-2 py-1.5 text-footnote text-label hover:bg-fill-2"
          >
            {t.verifyLog}
          </button>
        </div>
      </aside>
      {sidebar && <div className="fixed inset-0 z-20 bg-black/30 md:hidden" onClick={() => setSidebar(false)} />}

      {/* main */}
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-separator bg-bg/90 px-3 py-2 backdrop-blur sm:px-6">
          <IconButton icon="sidebar" label={t.threads} className="md:hidden" onClick={() => setSidebar(true)} />
          <div className="min-w-0 flex-1 truncate text-footnote text-label-2">{t.tagline}</div>
          <HealthDot health={health} t={t} />
          <SegmentedControl
            size="sm"
            aria-label="Language"
            options={LANGS.map((l) => ({ value: l.value, label: l.label }))}
            value={lang}
            onChange={setLang}
          />
          <IconButton icon={isDark ? "sun" : "moon"} label={t.theme} onClick={toggleTheme} />
        </header>

        <div className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl space-y-5 px-3 py-6 sm:px-6">
            {messages.length === 0 && (
              <div className="py-10 text-center">
                <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-tint text-accent-text">
                  <Icon name="lightbulb" size={26} />
                </div>
                <h1 className="text-title-2 font-semibold">{t.emptyTitle}</h1>
                <p className="mx-auto mt-2 max-w-md text-body text-label-2">{t.emptyBody}</p>
                <div className="mt-6 flex flex-col items-center gap-2">
                  {t.examples.map((ex) => (
                    <button
                      key={ex}
                      type="button"
                      disabled={busy}
                      onClick={() => send("new_question", ex)}
                      className="rounded-full bg-surface px-4 py-2 text-subhead text-label-2 shadow-xs hover:text-label"
                    >
                      {ex}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m) => {
              const divider = m.role === "user" && m.question_no && m.question_no !== lastQ && lastQ !== 0;
              if (m.role === "user" && m.question_no) lastQ = m.question_no;
              return (
                <div key={m.id}>
                  {divider && (
                    <div className="mb-5 flex items-center gap-3 text-caption text-label-3">
                      <div className="h-px flex-1 bg-separator" />
                      {t.question(m.question_no)}
                      <div className="h-px flex-1 bg-separator" />
                    </div>
                  )}
                  <Message msg={m} t={t} />
                </div>
              );
            })}
            {status && (
              <div className="flex items-center gap-2 pl-11 text-footnote text-label-3">
                <Spinner size={14} /> {t.status[status]}
              </div>
            )}
            {degraded && !busy && (
              <Banner tone="warning" className="text-footnote">
                {t.degraded}
              </Banner>
            )}
            {webSuggestion && !busy && (
              <Banner
                tone="info"
                icon="globe"
                className="text-footnote"
                action={
                  <button
                    type="button"
                    className="shrink-0 font-semibold underline"
                    onClick={() => send("ask", webSuggestion.message, true)}
                  >
                    {t.webSearchNow}
                  </button>
                }
              >
                {t.webSuggest}
              </Banner>
            )}
            <div ref={bottom} />
          </div>
        </div>

        <Composer
          t={t}
          busy={busy}
          tier={tier}
          hasQuestion={messages.length > 0}
          stage={stage}
          setStage={setStage}
          onSend={send}
          webAvailable={health?.web === "available"}
        />
      </main>
    </div>
  );
}
