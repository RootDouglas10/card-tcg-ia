import { useEffect, useRef, useState } from "react";
import { TCG_THEMES, type TcgId } from "../theme/tcgThemes";
import type { CharacterItem, NarrativeProgress } from "../api/narrativeClient";
import { mountBoardCanvas, type BoardController } from "../engine/BoardRenderer";
import { SlideToConfirm } from "./SlideToConfirm";

interface Props {
  tcgId: TcgId;
  userId: string;
  progress: NarrativeProgress | null;
  companion: CharacterItem | undefined;
  onExitArena: () => void;
}

type DockPanel = "none" | "emotes" | "hint" | "concede" | "settings" | "logs";

function hexToNumber(hex: string): number {
  return parseInt(hex.replace("#", ""), 16);
}

export function ArenaWindow({ tcgId, userId, progress, companion, onExitArena }: Props) {
  const theme = TCG_THEMES[tcgId];
  const boardRef = useRef<HTMLDivElement | null>(null);
  const controllerRef = useRef<BoardController | null>(null);

  const [playerLp, setPlayerLp] = useState(8000);
  const [rivalLp, setRivalLp] = useState(8000);
  const [chainCount, setChainCount] = useState(0);
  const [activeDock, setActiveDock] = useState<DockPanel>("none");
  const [dialogue, setDialogue] = useState(
    companion
      ? `¡En guardia! Si activamos ${companion.signature_card_name} en el momento justo, tomaremos el control.`
      : "Sistema de duelo sincronizado. Analizando campo."
  );
  const [logs, setLogs] = useState<string[]>([
    `[INICIO] Arena ${theme.label} lista.`,
    `[COMPAÑERO] ${companion?.display_name ?? "Asistente IA"} en línea.`,
  ]);

  const pushLog = (msg: string) => setLogs((prev) => [msg, ...prev].slice(0, 12));

  useEffect(() => {
    if (!boardRef.current) return;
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
  }, [tcgId, theme.accent]);

  const triggerChain = () => {
    const next = chainCount + 1;
    setChainCount(next);
    controllerRef.current?.setChainPulse(true, next);
    controllerRef.current?.triggerActionFlash("Cadena");
    setDialogue(`¡Eslabón de cadena x${next} activado! Puedes encadenar una respuesta ahora.`);
    pushLog(`[CADENA] Eslabón x${next} abierto.`);
  };

  const resolveChain = () => {
    setChainCount(0);
    setRivalLp((lp) => Math.max(0, lp - 1200));
    controllerRef.current?.setChainPulse(false, 0);
    controllerRef.current?.triggerActionFlash("Resolución");
    setDialogue("¡Impacto directo! -1,200 LP al rival.");
    pushLog("[RESOLVER] Daño infligido: 1,200 LP al rival.");
  };

  return (
    <div className="arena-window">
      {/* HUD Superior Rival */}
      <header className="glass-panel arena-topbar">
        <div className="hud-fighter">
          <div className="hud-avatar rival">R</div>
          <div>
            <div className="hud-name">KAIZEN_ASTRAL [NV.30]</div>
            <div className="hud-rank">MONARCA ASTRAL</div>
          </div>
        </div>

        <div className="hud-lp rival">LP: {rivalLp.toLocaleString()}</div>

        <div className="arena-top-actions">
          <button type="button" className="btn-accent" onClick={triggerChain}>
            Cadena (+1)
          </button>
          <button type="button" className="btn-ghost" onClick={resolveChain}>
            Resolver
          </button>
          <button type="button" className="btn-ghost" onClick={onExitArena}>
            ← Volver al Lobby
          </button>
        </div>
      </header>

      {/* Centro: Tablero PixiJS + Dock Derecho */}
      <div className="arena-main">
        <div className="arena-board-wrap glass-panel">
          <div ref={boardRef} className="pixi-host" />

          {/* Diálogo flotante del compañero */}
          <div className="companion-overlay">
            <div className="companion-badge">{companion?.display_name ?? "ASISTENTE IA"} · COMPAÑERA</div>
            <div className="companion-speech">{dialogue}</div>
          </div>
        </div>

        <aside className="arena-dock">
          {(
            [
              ["emotes", "💬", "EMOTES"],
              ["hint", "💡", "PISTAS IA"],
              ["concede", "⚑", "CONCEDE"],
              ["settings", "⚙", "SETTINGS"],
              ["logs", "☰", "LOGS"],
            ] as Array<[DockPanel, string, string]>
          ).map(([id, icon, label]) => (
            <button
              key={id}
              type="button"
              className={`dock-btn ${activeDock === id ? "is-active" : ""}`}
              onClick={() => setActiveDock(activeDock === id ? "none" : id)}
            >
              <span className="dock-icon">{icon}</span>
              <span>{label}</span>
            </button>
          ))}
        </aside>
      </div>

      {/* Panel flotante del Dock */}
      {activeDock !== "none" && (
        <div className="glass-panel dock-drawer">
          {activeDock === "emotes" && (
            <div className="drawer-row">
              {["¡Buen movimiento!", "¡Aún no termino!", "¡Turno decisivo!"].map((e) => (
                <button
                  key={e}
                  type="button"
                  className="btn-ghost"
                  onClick={() => {
                    setDialogue(`Emote enviado: "${e}"`);
                    pushLog(`[EMOTE] ${e}`);
                  }}
                >
                  {e}
                </button>
              ))}
            </div>
          )}
          {activeDock === "hint" && (
            <div className="drawer-text">
              <strong>Pista IA ({theme.label}):</strong> Activa tu carta insignia{" "}
              <em>{companion?.signature_card_name ?? "principal"}</em> antes de cerrar la cadena para maximizar daño.
            </div>
          )}
          {activeDock === "concede" && (
            <div style={{ maxWidth: 320 }}>
              <SlideToConfirm
                label="DESLIZA PARA RENDIRTE →"
                onConfirm={() => {
                  pushLog("[DUELO] Rendición confirmada.");
                  onExitArena();
                }}
              />
            </div>
          )}
          {activeDock === "settings" && (
            <div className="drawer-row">
              <button type="button" className="btn-ghost" onClick={() => setPlayerLp((v) => Math.max(0, v - 1000))}>
                Simular Daño (-1000 LP)
              </button>
              <button type="button" className="btn-ghost" onClick={() => { setPlayerLp(8000); setRivalLp(8000); }}>
                Reiniciar LP
              </button>
            </div>
          )}
          {activeDock === "logs" && (
            <div className="logs-list">
              {logs.map((l, idx) => (
                <div key={idx}>{l}</div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* HUD Inferior Jugador */}
      <footer className="glass-panel arena-bottombar">
        <div className="hud-fighter">
          <div className="hud-avatar player">P</div>
          <div>
            <div className="hud-name">
              {userId.toUpperCase()} [NV.{progress?.current_level ?? 0}]
            </div>
            <div className="hud-rank">{progress?.current_rank_name ?? "DUELISTA NOVATO"}</div>
          </div>
        </div>
        <div className="hud-lp player">LP: {playerLp.toLocaleString()}</div>
        <div className="hud-summary">{theme.zonesSummary}</div>
      </footer>
    </div>
  );
}