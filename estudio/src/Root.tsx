import { Composition } from "remotion";
import { PatoHorizontal, calcularMetadata, FPS } from "./pato/PatoHorizontal";
import type { ProyectoPato } from "./pato/tipos";

// Demo sin voz ni assets pagos: sirve para probar el render 1920x1080.
// Un proyecto real se pasa con --props=public/proyectos/<nombre>/proyecto.json
const demo: ProyectoPato = {
  titulo: "Demo Pato Clip 1080p",
  subtitulos: true,
  escenas: [
    { duracion: 2.5, texto: "¿Y si *mañana* nadie puede mentir?", entrada: "fundido", color: ["#9fd3f0", "#e8f4fa"], pato: { pose: "point", gesto: "habla", x: 0.3 } },
    { duracion: 2.5, texto: "Yo, obviamente, *ningún* problema.", entrada: "flash", color: ["#f5d6a8", "#fff3e0"], pato: { pose: "thumbs", gesto: "neutral", x: 0.5 }, zoom: [1.05, 1.15] },
    { duracion: 2.5, texto: "Hasta que llega *mi jefe*...", entrada: "golpe", color: ["#3b3f6b", "#7d82b8"], pato: { pose: "cling", gesto: "triste", x: 0.7 }, temblor: 0.6, silencio: true },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="PatoHorizontal"
        component={PatoHorizontal}
        fps={FPS}
        width={1920}
        height={1080}
        durationInFrames={1}
        defaultProps={demo}
        calculateMetadata={calcularMetadata}
      />
    </>
  );
};
