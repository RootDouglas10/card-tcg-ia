import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import "./styles/aurora.css";
import { TCG_THEMES, type TcgId } from "./theme/tcgThemes";
import {
  narrativeClient,
  type AvatarCosmetic,
  type CharacterItem,
  type NarrativeProgress,
  type PlayerAvatar,
  type StoryChapter,
} from "./api/narrativeClient";
import { mountBoardCanvas, type BoardController } from "./engine/BoardRenderer";
import { AvatarLayerStage } from "./components/AvatarLayerStage";
import { SlideToConfirm } from "./components/SlideToConfirm";

type TabId = "lobby" | "story" | "arena";

const USER_ID = "duelist-alpha-01";

function hexToNumber(hex: string): number {
  return parseInt(hex.replace("#", ""), 16);
}

export default function App() {
  const [tcgId, setTcgId] = useState<TcgId>("duel_monsters");
  const [tab, setTab] = useState<TabId>("lobby");
  const [progress, setProgress] = useState<NarrativeProgress | null>(null);
  const [avatar, setAvatar] = useState<PlayerAvatar | null>(null);
  const [catalog, setCatalog] = useState<AvatarCosmetic[]>([]);
  const [characters, setCharacters] = useState<CharacterItem[]>([]);
  const [chapters, setChapters] = useState<StoryChapter[]>([]);
  const [aiLine, setAiLine] = useState("Sincronizando enlace con el Códice...");
  const [chainCount, setChainCount] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const boardRef = useRef<HTMLDivElement | null>(null);
  const controllerRef = useRef<BoardController | null>(null);

  const theme = TCG_THEMES[tcgId];
  const shellStyle = useMemo(
    () =>
      ({
        "--tcg-accent": theme.accent,
        "--tcg-glow": theme.glow,
      }) as CSSProperties,
    [theme]
  );

  const loadAll = async (targetTcg: TcgId) => {
    setError(null);
    try {
      const [p, av, chars, story] = await Promise.all([
        narrativeClient.getProgress(targetTcg, USER_ID),
        narrativeClient.getAvatar(targetTcg, USER_ID),
        narrativeClient.getCharacters(targetTcg, USER_ID),
        narrativeClient.getStory(targetTcg, USER_ID),
      ]);
      setProgress(p);
      setAvatar(av.avatar);
      setCatalog(av.catalog);
      setCharacters(chars.characters);
      setChapters(story.chapters);
      const active = chars.characters.find((c) => c.is_active_companion);
      setAiLine(
        active
          ? `${active.display_name} (${active.title}): Listo para ${theme.label}.`
          : `Asistente de ${theme.tomesLabel} en línea.`
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error cargando narrativa");
    }
  };

  useEffect(() => {
    void loadAll(tcgId);
  }, [tcgId]);

  useEffect(() => {
    if (tab !== "arena" || !boardRef.current) return;
    let cancelled = false;
    void mountBoardCanvas(boardRef.current, tcgId, hexToNumber(theme.accent)).then((ctrl) => {
      if (cancelled) {
        ctrl.destroy();
        return;
      }
      controllerRef.current = ctrl;
    });
    return () => {
      cancelled = true;
      controllerRef.current?.destroy();
      controllerRef.current = null;
    };
  }, [tab, tcgId, theme.accent]);

  const handleAvatarPatch = async (patch: Partial<PlayerAvatar>) => {
    const updated = await narrativeClient.updateAvatar(tcgId, USER_ID, patch);
    setAvatar(updated);
  };

  const handlePoke = async (characterId: string) => {
    const res = await narrativeClient.interactCharacter(tcgId, characterId, USER_ID, "lobby_idle_poke");
    setAiLine(`${res.dialogue.text} (Afinidad: ${res.affinity_points})`);
    await loadAll(tcgId);
  };

  const handleCompanion = async (characterId: string) => {
    const res = await narrativeClient.setCompanion(tcgId, characterId, USER_ID);
    setAiLine(res.greeting.text);
    await loadAll(tcgId);
  };

  const handleClaim = async (missionId: string) => {
    await narrativeClient.claimMission(tcgId, missionId, USER_ID);
    await loadAll(tcgId);
  };

  const handleLevelUp = async () => {
    await narrativeClient.levelUp(tcgId, USER_ID);
    await loadAll(tcgId);
  };

  const pushChain = () => {
    const next = chainCount + 1;
    setChainCount(next);
    controllerRef.current?.setChainPulse(true, next);
    controllerRef.current?.triggerActionFlash("Cadena");
    setAiLine(`Pulso de cadena detectado (Eslabón x${next}). ¿Deseas encadenar respuesta?`);
  };

  return (
    <div className="aurora-shell" style={shellStyle}>
      <div className="aurora-wave" />
      <div className="ui-layer">
        <header className="glass-panel" style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <div className="ai-orb-wrap">
              <div className="ai-orb-ring" />
              <div className="ai-orb-core">IA</div>
            </div>
            <div>
              <div style={{ fontSize: 18, fontWeight: 800 }}>Card TCG IA · Nexus</div>
              <div style={{ fontSize: 13, color: "#cbd5e1" }}>{aiLine}</div>
            </div>
          </div>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {(Object.keys(TCG_THEMES) as TcgId[]).map((id) => (
              <button
                key={id}
                type="button"
                onClick={() => setTcgId(id)}
                style={{
                  padding: "8px 12px",
                  borderRadius: 10,
                  border: `1px solid ${id === tcgId ? theme.accent : "rgba(148,163,184,0.3)"}`,
                  background: id === tcgId ? theme.glow : "rgba(15,23,42,0.7)",
                  color: "#f8fafc",
                  fontWeight: 700,
                  cursor: "pointer",
                }}
              >
                {TCG_THEMES[id].label}
              </button>
            ))}
          </div>
        </header>

        <nav style={{ display: "flex", gap: 8 }}>
          {(
            [
              ["lobby", "Lobby & Avatar"],
              ["story", "Campaña (6 Capítulos)"],
              ["arena", "Arena PixiJS"],
            ] as Array<[TabId, string]>
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              style={{
                padding: "9px 14px",
                borderRadius: 10,
                border: "1px solid var(--border-subtle)",
                background: tab === id ? "rgba(30,41,59,0.95)" : "rgba(15,23,42,0.55)",
                color: tab === id ? theme.accent : "#cbd5e1",
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              {label}
            </button>
          ))}
        </nav>

        {error && (
          <div className="glass-panel" style={{ borderColor: "#ef4444", color: "#fecaca" }}>
            {error}
          </div>
        )}

        {progress && (
          <section className="glass-panel" style={{ display: "grid", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
              <strong>
                Nv.{progress.current_level}/{progress.max_level} · {progress.current_rank_name}
              </strong>
              <span>
                {progress.tomes_display_name}: <strong>{progress.tomes_balance}</strong> /{" "}
                {progress.tomes_required_for_next_level} · Estado: <strong>{progress.status}</strong>
              </span>
            </div>
            <div style={{ height: 10, borderRadius: 999, background: "#0f172a", overflow: "hidden" }}>
              <div
                style={{
                  width: `${Math.min(100, progress.progress_percent)}%`,
                  height: "100%",
                  background: theme.accent,
                }}
              />
            </div>
            {progress.status === "READY_FOR_RANK_UP" && (
              <button
                type="button"
                onClick={() => void handleLevelUp()}
                style={{
                  justifySelf: "start",
                  padding: "8px 14px",
                  borderRadius: 10,
                  border: "none",
                  background: theme.accent,
                  color: "#050811",
                  fontWeight: 800,
                  cursor: "pointer",
                }}
              >
                Subir de Rango
              </button>
            )}
          </section>
        )}

        {tab === "lobby" && (
  <div className="lobby-grid">
    {avatar && (
      <AvatarLayerStage
        avatar={avatar}
        catalog={catalog}
        onPatch={(p) => void handleAvatarPatch(p)}
      />
    )}

    <section className="glass-panel roster-panel">
      <div className="panel-header">
        <div>
          <div className="panel-title">Roster Original (6 Personajes)</div>
          <div className="panel-subtitle">Elige compañero o interactúa para subir afinidad</div>
        </div>
        <span className="badge-pill">{characters.filter((c) => c.unlocked).length}/6 Activos</span>
      </div>

      <div className="roster-list">
        {characters.map((ch) => (
          <div
            key={ch.character_id}
            className={`roster-card ${ch.is_active_companion ? "is-active" : ""}`}
          >
            <div>
              <div className="roster-name">
                {ch.display_name} <span className="roster-role">· {ch.title}</span>
              </div>
              <div className="roster-meta">
                Afinidad {ch.affinity_points} · Carta: {ch.signature_card_name}
              </div>
            </div>
            <div className="roster-actions">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => void handlePoke(ch.character_id)}
                disabled={!ch.unlocked}
              >
                Poke
              </button>
              <button
                type="button"
                className={ch.is_active_companion ? "btn-accent" : "btn-ghost"}
                onClick={() => void handleCompanion(ch.character_id)}
                disabled={!ch.unlocked}
              >
                {ch.is_active_companion ? "Activo" : "Elegir"}
              </button>
            </div>
          </div>
        ))}
      </div>
    </section>
  </div>
)}

        {tab === "story" && (
          <div style={{ display: "grid", gap: 12 }}>
            {chapters.map((cap) => (
              <section key={cap.chapter_number} className="glass-panel" style={{ display: "grid", gap: 8 }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <strong>
                    Capítulo {cap.chapter_number}: {cap.title}
                  </strong>
                  <span style={{ fontSize: 12, color: cap.unlocked ? theme.accent : "#94a3b8" }}>
                    {cap.completed ? "Completado" : cap.unlocked ? "Activo" : `Req. Nv.${cap.min_level}`}
                  </span>
                </div>
                <div style={{ fontSize: 13, color: "#cbd5e1" }}>{cap.summary}</div>
                {cap.missions.map((m) => (
                  <div
                    key={m.mission_id}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: 10,
                      borderRadius: 10,
                      background: "rgba(15,23,42,0.7)",
                    }}
                  >
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 700 }}>{m.title}</div>
                      <div style={{ fontSize: 11, color: "#94a3b8" }}>
                        {m.current_count}/{m.target_count} · +{m.xp_reward} XP · +{m.tomes_reward} Tomos
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={!m.completed || m.claimed}
                      onClick={() => void handleClaim(m.mission_id)}
                    >
                      {m.claimed ? "Reclamada" : m.completed ? "Reclamar" : "En curso"}
                    </button>
                  </div>
                ))}
              </section>
            ))}
          </div>
        )}

        {tab === "arena" && (
          <section className="glass-panel" style={{ display: "grid", gap: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
              <div>
                <strong>Arena · {theme.label}</strong>
                <div style={{ fontSize: 12, color: "#94a3b8" }}>{theme.zonesSummary}</div>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                <button type="button" onClick={pushChain}>
                  Simular Cadena (+1)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setChainCount(0);
                    controllerRef.current?.setChainPulse(false, 0);
                    controllerRef.current?.triggerActionFlash("Resolver");
                  }}
                >
                  Resolver
                </button>
                <div style={{ width: 230 }}>
                  <SlideToConfirm
                    onConfirm={() => {
                      setChainCount(0);
                      controllerRef.current?.setChainPulse(false, 0);
                      setAiLine("Duelo finalizado por rendición deslizante. Volviendo al análisis.");
                    }}
                  />
                </div>
              </div>
            </div>
            <div ref={boardRef} style={{ width: "100%", minHeight: 310 }} />
          </section>
        )}
      </div>
    </div>
  );
}