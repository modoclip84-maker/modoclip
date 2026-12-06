import React from "react";
import { AbsoluteFill, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/fonts";

// Fuente local (public/fuentes): el render no depende de internet.
const fontFamily = "Anton";
loadFont({ family: fontFamily, url: staticFile("fuentes/Anton-Regular.ttf"), weight: "400" });

const AMARILLO = "#FFD21F";
const POR_GRUPO = 3; // 1 a 3 palabras en pantalla, como en los Shorts

type Palabra = { texto: string; clave: boolean; ini: number; fin: number };

const separar = (texto: string, tiempos: [number, number][] | null | undefined, duracion: number): Palabra[] => {
  const crudas = texto.split(/\s+/).filter(Boolean);
  return crudas.map((w, i) => {
    const clave = w.includes("*");
    const limpio = w.replace(/\*/g, "");
    const t = tiempos?.[i];
    // sin tiempos de Whisper: reparte la frase de forma pareja
    const ini = t ? t[0] : (i / crudas.length) * duracion;
    const fin = t ? t[1] : ((i + 1) / crudas.length) * duracion;
    return { texto: limpio, clave, ini, fin };
  });
};

export const Subtitulos: React.FC<{
  texto: string;
  palabras?: [number, number][] | null;
  duracion: number;
}> = ({ texto, palabras, duracion }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const t = frame / fps;
  const lista = separar(texto, palabras, duracion);
  if (lista.length === 0) return null;

  // grupo actual: el de la ultima palabra que ya empezo
  let idx = 0;
  lista.forEach((p, i) => { if (t >= p.ini - 0.05) idx = i; });
  const g = Math.floor(idx / POR_GRUPO);
  const grupo = lista.slice(g * POR_GRUPO, g * POR_GRUPO + POR_GRUPO);
  const inicioGrupo = Math.round(grupo[0].ini * fps);
  const pop = spring({ frame: frame - inicioGrupo, fps, config: { damping: 12, stiffness: 220 } });
  const escala = interpolate(pop, [0, 1], [0.82, 1]);

  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: height * 0.06 }}>
      <div
        style={{
          fontFamily,
          fontSize: 104,
          lineHeight: 1.05,
          letterSpacing: 1,
          textTransform: "uppercase",
          textAlign: "center",
          maxWidth: "80%",
          transform: `scale(${escala})`,
          WebkitTextStroke: "14px #141418",
          paintOrder: "stroke fill",
          textShadow: "0 8px 0 rgba(0,0,0,0.35)",
        }}
      >
        {grupo.map((p, i) => (
          <span key={i} style={{ color: p.clave ? AMARILLO : "#FAFAF8", opacity: t >= p.ini - 0.05 ? 1 : 0.0 }}>
            {p.texto}
            {i < grupo.length - 1 ? " " : ""}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};
