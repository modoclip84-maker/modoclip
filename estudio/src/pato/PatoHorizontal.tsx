import React from "react";
import { AbsoluteFill, Sequence, staticFile, useVideoConfig, type CalculateMetadataFunction } from "remotion";
import { Audio } from "@remotion/media";
import { Escena } from "./Escena";
import { Subtitulos } from "./Subtitulos";
import type { ProyectoPato } from "./tipos";

export const FPS = 30;

const inicios = (p: ProyectoPato, fps: number) => {
  let acc = 0;
  return p.escenas.map((e) => {
    const desde = acc;
    const dur = Math.max(1, Math.round(e.duracion * fps));
    acc += dur;
    return { desde, dur };
  });
};

// La duracion total sale de las escenas (= frases de la voz): nunca se desincroniza.
export const calcularMetadata: CalculateMetadataFunction<ProyectoPato> = ({ props }) => {
  const total = inicios(props, FPS).reduce((a, s) => a + s.dur, 0);
  return { durationInFrames: Math.max(1, total), fps: FPS, width: 1920, height: 1080 };
};

export const PatoHorizontal: React.FC<ProyectoPato> = (p) => {
  const { fps } = useVideoConfig();
  const tramos = inicios(p, fps);
  const base = p.volumenMusica ?? 0.12;

  // la musica se agacha mientras hay voz y casi desaparece en las escenas de giro (silencio)
  const volumenMusica = (f: number) => {
    const i = tramos.findIndex((s) => f >= s.desde && f < s.desde + s.dur);
    if (i < 0) return base;
    const e = p.escenas[i];
    if (e.silencio) return base * 0.15;
    const t = (f - tramos[i].desde) / fps;
    const habla = e.palabras?.some(([a, b]) => t >= a - 0.1 && t <= b + 0.1);
    return habla ? base * 0.55 : base;
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      {p.escenas.map((e, i) => (
        <Sequence key={i} name={`Escena ${i + 1}`} from={tramos[i].desde} durationInFrames={tramos[i].dur}>
          <Escena e={e} />
          {p.subtitulos !== false ? <Subtitulos texto={e.texto} palabras={e.palabras} duracion={e.duracion} /> : null}
          {e.sfx ? <Audio src={staticFile(e.sfx)} volume={0.6} /> : null}
        </Sequence>
      ))}
      {p.voz ? <Audio src={staticFile(p.voz)} /> : null}
      {p.musica ? <Audio src={staticFile(p.musica)} volume={volumenMusica} loop /> : null}
    </AbsoluteFill>
  );
};
