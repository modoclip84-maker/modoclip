// Formato de un proyecto horizontal de Pato Clip (lo genera herramientas/a_remotion.py).
// Todas las rutas son relativas a estudio/public (se cargan con staticFile).

export type Pose =
  | "stand" | "press" | "thumbs" | "float" | "cling"
  | "sit" | "flat" | "run" | "point" | "jump";
export type Gesto = "neutral" | "habla" | "enojado" | "triste";
export type Entrada = "corte" | "flash" | "fundido" | "deslizar" | "golpe";

export type PatoEnEscena = {
  pose: Pose;
  gesto?: Gesto;
  x?: number; // 0..1 del ancho (posicion de la cadera)
  y?: number; // 0..1 del alto (cadera; 0.62 deja los pies sobre los subtitulos)
  escala?: number; // 1 = 820 px de alto (PNG completo)
  espejo?: boolean;
  hablaConVoz?: boolean; // alterna boca abierta/cerrada mientras hay palabras
};

export type EscenaPato = {
  duracion: number; // segundos (= frase de la voz)
  texto: string; // subtitulo; *palabras* entre asteriscos salen en amarillo
  palabras?: [number, number][] | null; // tiempos por palabra, relativos a la escena
  color?: [string, string]; // degradado de fondo (arriba, abajo)
  fondo?: string | null; // imagen de fondo (png/jpg)
  video?: string | null; // clip de video (motor Python, Blender, generado, etc.)
  pato?: PatoEnEscena | null;
  zoom?: [number, number]; // zoom lento: inicio -> fin
  temblor?: number; // 0..1 sacudida de camara
  entrada?: Entrada;
  sfx?: string | null; // archivo en public/sfx
  silencio?: boolean; // escena de giro: baja la musica
  // Solo para el planificador de pausas publicitarias (motor/pausas.py); el render los ignora.
  momento?: "gancho" | "chiste" | "remate" | "dialogo" | "giro" | "climax" | "tension" | "respiro";
  bloque?: string; // escenas seguidas con el mismo bloque nunca se separan con un anuncio
  capitulo?: string; // abre un acto nuevo: lugar natural para una pausa
  corte_publicitario?: "preferido" | "prohibido";
};

export type ProyectoPato = {
  titulo: string;
  voz?: string | null;
  voz_origen?: string; // clave de la voz en docs/licencias.json (control de derechos)
  musica?: string | null;
  volumenMusica?: number; // 0..1 (por defecto 0.12, se agacha bajo la voz)
  subtitulos?: boolean;
  escenas: EscenaPato[];
};
