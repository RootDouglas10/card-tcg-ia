import { useEffect, useMemo, useState, type CSSProperties } from "react";
import "./styles/aurora.css";
import { TCG_THEMES, type TcgId } from "./theme/tcgThemes";
import { authClient, getStoredSession, type AuthSession } from "./api/authClient";
import {
  narrativeClient,
  type AvatarCosmetic,
  type CharacterItem,
  type NarrativeProgress,
  type PlayerAvatar,
  type StoryChapter,
} from "./api/narrativeClient";
import { AvatarLayerStage } from "./components/AvatarLayerStage";
import { LoginWindow } from "./components/LoginWindow";
import { WorldTransition } from "./components/WorldTransition";
import { SwitchTcgModal } from "./components/SwitchTcgModal";
import { ArenaWindow } from "./components/ArenaWindow";

type WindowView = "login" | "loading" | "lobby" | "arena";

export default function App() {
  const [view, setView] = useState<WindowView>("login");
  const [userId, setUserId] = useState("duelist-alpha-01");
  const [tcgId, setTcgId] = useState<TcgId>("duel_monsters");

  const [progress, setProgress] = useState<NarrativeProgress | null>(null);
  const [avatar, setAvatar] = useState<PlayerAvatar | null>(null);
  const [catalog, setCatalog] = useState<AvatarCosmetic[]>([]);
  const [characters, setCharacters] = useState<CharacterItem[]>([]);
  const [chapters, setChapters] = useState<StoryChapter[]>([]);
  const [companionSpeech, setCompanionSpeech] = useState("¡Listo para el próximo duelo!");
  const [showSwitchModal, setShowSwitchModal] = useState(false);
  const [showRosterModal, setShowRosterModal] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const theme = TCG_THEMES[tcgId];
  const shellStyle = useMemo(
    () => ({ "--tcg-accent": theme.accent, "--tcg-glow": theme.glow }) as CSSProperties,
    [theme]
  );

  const loadWorldData = async (targetUser: string, targetTcg: TcgId) => {
    setError(null);
    const [p, av, chars, story] = await Promise.all([
      narrativeClient.getProgress(targetTcg, targetUser),
      narrativeClient.getAvatar(targetTcg, targetUser),
      narrativeClient.getCharacters(targetTcg, targetUser),
      narrativeClient.getStory(targetTcg, targetUser),
    ]);
    setProgress(p);
    setAvatar(av.avatar);
    setCatalog(av.catalog);
    setCharacters(chars.characters);
    setChapters(story.chapters);
    const active = chars.characters.find((c) => c.is_active_companion) ?? chars.characters[0];
    setCompanionSpeech(
      active
        ? `¡Buen duelo! Esos ${p.tomes_display_name} no se ganan solos. ¿Preparamos el mazo o revisamos las misiones?`
        : `Bienvenido a ${TCG_THEMES[targetTcg].label}.`
    );
  };

  const enterWorldWithAnimation = (nextUser: string, nextTcg: TcgId) => {
    setUserId(nextUser);
    setTcgId(nextTcg);
    setShowSwitchModal(false);
    setShowRosterModal(false);
    setView("loading");

    const minDelay = new Promise((r) => setTimeout(r, 1150));
    void Promise.all([loadWorldData(nextUser, nextTcg), minDelay])
      .then(() => setView("lobby"))
      .catch((e) => {
        setError(e instanceof Error ? e.message : "Error cargando el mundo");
        setView("lobby");
      });
  };

 useEffect(() => {
    void authClient.resolveOAuthCallbackFromUrl().then((oauthSession) => {
      if (oauthSession) {
        enterWorldWithAnimation(oauthSession.userId, oauthSession.tcgId);
        return;
      }
      const saved = getStoredSession();
      if (saved) {
        setUserId(saved.userId);
        setTcgId(saved.tcgId);
      }
    });
  }, []);

  useEffect(() => {
    document.title = `Card TCG IA · ${theme.label}`;
  }, [theme.label]);

  const handleAuthenticated = (session: AuthSession) => {
    enterWorldWithAnimation(session.userId, session.tcgId);
  };

  const handleLogout = () => {
    authClient.logout();
    setShowSwitchModal(false);
    setShowRosterModal(false);
    setProgress(null);
    setAvatar(null);
    setCharacters([]);
    setChapters([]);
    setView("login");
  };

  const activeCompanion = characters.find((c) => c.is_active_companion) ?? characters[0];

  const handleAvatarPatch = async (patch: Partial<PlayerAvatar>) => {
    const updated = await narrativeClient.updateAvatar(tcgId, userId, patch);
    setAvatar(updated);
  };

  const handlePoke = async () => {
    if (!activeCompanion) return;
    const res = await narrativeClient.interactCharacter(
      tcgId,
      activeCompanion.character_id,
      userId,
      "lobby_idle_poke"
    );
    setCompanionSpeech(res.dialogue.text);
    await loadWorldData(userId, tcgId);
  };

  const handleSelectCompanion = async (characterId: string) => {
    const res = await narrativeClient.setCompanion(tcgId, characterId, userId);
    setCompanionSpeech(res.greeting.text);
    setShowRosterModal(false);
    await loadWorldData(userId, tcgId);
  };

  const handleClaim = async (missionId: string) => {
    await narrativeClient.claimMission(tcgId, missionId, userId);
    await loadWorldData(userId, tcgId);
  };

  const handleLevelUp = async () => {
    await narrativeClient.levelUp(tcgId, userId);
    await loadWorldData(userId, tcgId);
  };

  return (
    <div className="aurora-shell" style={shellStyle}>
      <div className="aurora-wave" />
      <div className="ui-layer">
        {view === "login" && (
          <LoginWindow
            initialUserId={userId}
            selectedTcg={tcgId}
            onSelectTcg={setTcgId}
            onAuthenticated={handleAuthenticated}
          />
        )}

        {view === "loading" && <WorldTransition tcgId={tcgId} userId={userId} />}

        {view === "arena" && (
          <ArenaWindow
            tcgId={tcgId}
            userId={userId}
            progress={progress}
            companion={activeCompanion}
            onExitArena={() => setView("lobby")}
          />
        )}

        {view === "lobby" && (
          <>
            <header className="glass-panel lobby-topbar">
              <div className="lobby-brand">
                <div className="ai-orb-wrap">
                  <div className="ai-orb-ring" />
                  <div className="ai-orb-core">IA</div>
                </div>
                <div>
                  <div className="brand-kicker">CARD TCG IA · {theme.label.toUpperCase()}</div>
                  <div className="lobby-user-sub">
                    {userId} · {progress?.current_rank_name ?? "Duelista"}
                  </div>
                </div>
              </div>

              {progress && (
                <div className="topbar-stats">
                  <div className="xp-ring">
                    <span>NV</span>
                    <strong>{progress.current_level}</strong>
                  </div>
                  <div className="xp-bar-block">
                    <div className="xp-bar-labels">
                      <span>
                        {progress.xp_in_current_level} / {progress.xp_required_for_next_level} XP
                      </span>
                      <span style={{ color: theme.accent }}>{Math.round(progress.progress_percent)}%</span>
                    </div>
                    <div className="xp-track">
                      <div className="xp-fill" style={{ width: `${Math.min(100, progress.progress_percent)}%` }} />
                    </div>
                  </div>
                  <div className="tomes-box">
                    <div>{progress.tomes_display_name}</div>
                    <div className="tomes-val">
                      {progress.tomes_balance} / {progress.tomes_required_for_next_level} TOMOS
                    </div>
                  </div>
                </div>
              )}

              <div className="session-actions">
                <button type="button" className="btn-accent" onClick={() => setShowSwitchModal(true)}>
                  Escoger otro TCG
                </button>
                <button type="button" className="btn-ghost" onClick={handleLogout}>
                  Cerrar sesión
                </button>
              </div>
            </header>

            {error && (
              <div className="glass-panel" style={{ borderColor: "#ef4444", color: "#fecaca" }}>
                {error}
              </div>
            )}

            <main className="lobby-three-col">
              <div>
                {avatar && (
                  <AvatarLayerStage
                    avatar={avatar}
                    catalog={catalog}
                    onPatch={(p) => void handleAvatarPatch(p)}
                  />
                )}
              </div>

              <section className="glass-panel companion-panel">
                <div className="panel-header">
                  <div>
                    <div className="panel-title">
                      ACOMPAÑANTE ACTIVO: {activeCompanion?.display_name.toUpperCase() ?? "CARGANDO"}
                    </div>
                    <div className="panel-subtitle">
                      {activeCompanion?.title ?? ""} · Carta: {activeCompanion?.signature_card_name ?? "-"}
                    </div>
                  </div>
                </div>

                <div className="companion-stage">
                  <div className="companion-bubble">"{companionSpeech}"</div>
                  <div className="companion-portrait-card">
                    <div className="companion-monogram">
                      {(activeCompanion?.display_name ?? "IA").slice(0, 2).toUpperCase()}
                    </div>
                    <div className="companion-role-tag">{activeCompanion?.narrative_role ?? "Guía"}</div>
                  </div>
                </div>

                <div className="affinity-box">
                  <div className="xp-bar-labels">
                    <span>AFINIDAD · {activeCompanion?.affinity_points ?? 0} AP</span>
                    <span style={{ color: theme.accent }}>CONFIANZA</span>
                  </div>
                  <div className="xp-track">
                    <div
                      className="xp-fill"
                      style={{ width: `${Math.min(100, ((activeCompanion?.affinity_points ?? 0) % 100) || 18)}%` }}
                    />
                  </div>
                </div>

                <div className="companion-actions">
                  <button
                    type="button"
                    className="btn-primary-cta"
                    style={{ background: theme.accent }}
                    onClick={() => void handlePoke()}
                  >
                    Interactuar (Poke) [+5 AP]
                  </button>
                  <button type="button" className="btn-ghost" onClick={() => setShowRosterModal(true)}>
                    Cambiar de Compañero
                  </button>
                </div>
              </section>

              <section className="glass-panel campaign-panel">
                <div className="panel-header">
                  <div>
                    <div className="panel-title">CAMPAÑA DE HISTORIA & MISIONES</div>
                    <div className="panel-subtitle">6 Capítulos · Estado: {progress?.status ?? "IN_PROGRESS"}</div>
                  </div>
                </div>

                <div className="chapters-scroll">
                  {chapters.map((cap) => (
                    <div key={cap.chapter_number} className={`chapter-card ${cap.unlocked ? "is-open" : "is-locked"}`}>
                      <div className="chapter-top">
                        <strong>
                          Cap. {cap.chapter_number}: {cap.title}
                        </strong>
                        <span className="chapter-state">
                          {cap.completed ? "COMPLETO ✓" : cap.unlocked ? "ACTIVO" : `NV.${cap.min_level}`}
                        </span>
                      </div>
                      <div className="chapter-summary">{cap.summary}</div>
                      {cap.unlocked &&
                        cap.missions.map((m) => (
                          <div key={m.mission_id} className="mission-row">
                            <span>
                              {m.title} ({m.current_count}/{m.target_count})
                            </span>
                            <button
                              type="button"
                              className={m.completed && !m.claimed ? "btn-accent" : "btn-ghost"}
                              disabled={!m.completed || m.claimed}
                              onClick={() => void handleClaim(m.mission_id)}
                            >
                              {m.claimed ? "Reclamada" : m.completed ? "Reclamar" : "En curso"}
                            </button>
                          </div>
                        ))}
                    </div>
                  ))}
                </div>

                <div className="campaign-footer">
                  <button
                    type="button"
                    className="btn-primary-cta"
                    style={{ background: theme.accent }}
                    onClick={() => setView("arena")}
                  >
                    INGRESAR A LA ARENA DE DUELO
                  </button>
                  {progress?.status === "READY_FOR_RANK_UP" && (
                    <button type="button" className="btn-accent" onClick={() => void handleLevelUp()}>
                      Subir de Rango
                    </button>
                  )}
                </div>
              </section>
            </main>
          </>
        )}

        {showSwitchModal && (
          <SwitchTcgModal
            currentTcg={tcgId}
            onSelectNewTcg={(next) => enterWorldWithAnimation(userId, next)}
            onClose={() => setShowSwitchModal(false)}
          />
        )}

        {showRosterModal && (
          <div className="modal-backdrop" onClick={() => setShowRosterModal(false)}>
            <div className="glass-panel modal-card" onClick={(e) => e.stopPropagation()}>
              <div className="panel-header">
                <div className="panel-title">Roster de {theme.label} (6 Personajes)</div>
                <button type="button" className="btn-ghost" onClick={() => setShowRosterModal(false)}>
                  ✕
                </button>
              </div>
              <div className="roster-list">
                {characters.map((ch) => (
                  <div key={ch.character_id} className={`roster-card ${ch.is_active_companion ? "is-active" : ""}`}>
                    <div>
                      <div className="roster-name">
                        {ch.display_name} <span className="roster-role">· {ch.title}</span>
                      </div>
                      <div className="roster-meta">
                        Afinidad {ch.affinity_points} · Carta: {ch.signature_card_name}
                      </div>
                    </div>
                    <button
                      type="button"
                      className={ch.is_active_companion ? "btn-accent" : "btn-ghost"}
                      disabled={!ch.unlocked}
                      onClick={() => void handleSelectCompanion(ch.character_id)}
                    >
                      {ch.is_active_companion ? "Activo" : ch.unlocked ? "Elegir" : `Nv.${ch.unlock_level}`}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}