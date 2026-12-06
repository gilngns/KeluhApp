import { Composition } from "remotion";
import { LogoMorph } from "./LogoMorph";

export const RemotionRoot = () => (
  <Composition id="LogoMorph" component={LogoMorph} durationInFrames={195} fps={30} width={1080} height={1080} />
);
