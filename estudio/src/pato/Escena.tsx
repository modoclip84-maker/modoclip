import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import type { EscenaPato } from "./tipos";

// Cadera del pato dentro del PNG exportado (duck_layer: 600x900, cadera en 300,620)
const CADERA_Y = 620 / 900;
const ALTO_PATO = 820; // px a escala 1: pies justo arriba de la banda de subtitulos

const Pato: React.FC<{ e: NonNullable<EscenaPato["pato"]>; palabras?: [number, number][] | null }> = ({ e, palabras }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  let gesto = e.gesto ?? "neutral";
  if (e.hablaConVoz && palabras?.length) {
    const hablando = palabras.some(([a, b]) => t >= a && t <= b);
    gesto = hablando && Math.floor(t * 8) % 2 === 0 ? "habla" : (e.gesto ?? "neutral");
  }
  const escala = e.escala ?? 1;
  const alto = ALTO_PATO * escala;
  const ancho = alto * (600 / 900);
  const respira = Math.sin(t * 2.2) * 6 * escala; // leve balanceo idle
  const x = (e.x ?? 0.5) * width - ancho / 2;
  const y = (e.y ?? 0.62) * height - alto * CADERA_Y + respira;
  return (
    <Img
      src={staticFile(`personaje/pato_${e.pose}_${gesto}.png`)}
      style={{ position: "absolute", left: x, top: y, width: ancho, height: alto, transform: e.espejo ? "scaleX(-1)" : undefined }}
    />
  );
};

export const Escena: React.FC<{ e: EscenaPato }> = ({ e }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const t = frame / fps;
  const [z0, z1] = e.zoom ?? [1.0, 1.06];
  const zoom = interpolate(frame, [0, durationInFrames], [z0, z1], { extrapolateRight: "clamp" });
  const amp = (e.temblor ?? 0) * 18;
  const sx = amp ? Math.sin(t * 47) * amp : 0;
  const sy = amp ? Math.cos(t * 39) * amp : 0;

  // entradas (no acortan la escena: la voz queda siempre en sincronia)
  const ent = e.entrada ?? "flash";
  const k = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: "clamp" });
  let extra = "";
  let opacidad = 1;
  if (ent === "deslizar") extra = `translateX(${(1 - k) * 220}px)`;
  if (ent === "golpe") extra = `scale(${1 + (1 - k) * 0.18})`;
  if (ent === "fundido") opacidad = k;

  const [c1, c2] = e.color ?? ["#9fd3f0", "#e8f4fa"];
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <AbsoluteFill style={{ opacity: opacidad, transform: `translate(${sx}px, ${sy}px) scale(${zoom}) ${extra}` }}>
        <AbsoluteFill style={{ background: `linear-gradient(${c1}, ${c2})` }} />
        {e.fondo ? (<AbsoluteFill><Img src={staticFile(e.fondo)} style={{ width: "100%", height: "100%", objectFit: "cover" }} /></AbsoluteFill>) : null}
        {e.video ? (<AbsoluteFill><Video src={staticFile(e.video)} muted style={{ width: "100%", height: "100%", objectFit: "cover" }} /></AbsoluteFill>) : null}
        {e.pato ? <Pato e={e.pato} palabras={e.palabras} /> : null}
      </AbsoluteFill>
      {ent === "flash" ? (
        <AbsoluteFill style={{ backgroundColor: "white", opacity: interpolate(frame, [0, 6], [0.85, 0], { extrapolateRight: "clamp" }) }} />
      ) : null}
    </AbsoluteFill>
  );
};
