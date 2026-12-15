import { continueRender, delayRender, staticFile } from 'remotion';

const loadFonts = () => {
  if (typeof document === 'undefined' || typeof FontFace === 'undefined') return;
  const handle = delayRender('Loading Majalengkalogi fonts');
  const specs = [
    { family: 'Lora', src: staticFile('fonts/Lora-Bold.ttf'), weight: '700' },
    { family: 'Outfit', src: staticFile('fonts/Outfit-SemiBold.ttf'), weight: '600' },
    { family: 'Outfit', src: staticFile('fonts/Outfit-Bold.ttf'), weight: '700' },
    { family: 'Outfit', src: staticFile('fonts/Outfit-ExtraBold.ttf'), weight: '800' },
    { family: 'DMSans', src: staticFile('fonts/DMSans-Medium.ttf'), weight: '500' },
    { family: 'DMSans', src: staticFile('fonts/DMSans-Bold.ttf'), weight: '700' },
    { family: 'JetBrainsMono', src: staticFile('fonts/JetBrainsMono-Bold.ttf'), weight: '700' },
  ];

  Promise.all(
    specs.map(async (f) => {
      try {
        const face = new FontFace(f.family, `url(${f.src})`, { weight: f.weight });
        const loaded = await face.load();
        (document.fonts as unknown as { add: (f: FontFace) => void }).add(loaded);
      } catch {
        // Fallback to system font
      }
    }),
  ).finally(() => continueRender(handle));
};

loadFonts();

export const FONT_BRAND = "'Lora', Georgia, 'Times New Roman', serif";
export const FONT_SERIF = FONT_BRAND;
export const FONT_DISPLAY = "'Outfit', system-ui, sans-serif";
export const FONT_BODY = "'DMSans', 'Outfit', system-ui, sans-serif";
export const FONT_MONO = "'JetBrainsMono', 'Consolas', monospace";
