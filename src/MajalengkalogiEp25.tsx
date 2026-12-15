import React from 'react';
import {
  AbsoluteFill,
  Audio,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import './fonts';
import episode from '../data/ep25_seni_sampyong_majalengka.json';
import timeline from './ep25_timeline.json';
import captionsRaw from './ep25_captions.json';
import geoData from './ep25_geo_data.json';
import { MajalengkaMap } from './components/MajalengkaMap';
import {
  MinimalVerticalSubtitle,
  TelemetryOverlay,
  TopBrandHeader,
  type SubtitleItem,
  type TelemetryContent,
} from './components/MajalengkaHUD';
import {
  diveValue,
  easeOut,
  FloatingInfoCardList,
  ZoomFocusCue,
  type InfoRowItem,
} from './components/MajalengkaDocHelpers';

type TimelineScene = (typeof timeline.scenes)[number];

const INFO_ROWS: InfoRowItem[] = [
  { tag: "SAM + PYONG", label: "'Sam' = tiga, 'Pyong' = pukulan (batas 3 kali)", pct: 0.14, color: "#F08A4B" },
  { tag: "ROTAN 60 CM", label: "Sasaran khusus betis belakang · dipimpin Malandang", pct: 0.44, color: "#7DD3FC" },
  { tag: "DOA BUMI", label: "Tradisi syukur panen & ikhtiar meminta hujan", pct: 0.72, color: "#34D399" },
];

export const MajalengkalogiEp25: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const curSec = frame / fps;

  const scenes: TimelineScene[] = timeline.scenes;
  const activeIdx = Math.max(0, scenes.findIndex((s, i) => curSec >= s.startSec && (curSec < s.endSec || i === scenes.length - 1)));
  const activeScene = scenes[activeIdx] || scenes[0];
  const sceneStartFrame = Math.round(activeScene.startSec * fps);
  const sceneEndFrame = Math.round(activeScene.endSec * fps);
  const sceneDurFrames = Math.max(1, sceneEndFrame - sceneStartFrame);
  const sceneFrame = Math.max(0, frame - sceneStartFrame);
  const sp = Math.max(0, Math.min(1, sceneFrame / sceneDurFrames));

  const widePlate = geoData.plates.wide;
  const corrPlate = geoData.plates.corridor;
  const microPlate = geoData.plates.micro;
  const regionPlate = geoData.plates.region;
  const subtitles = captionsRaw as SubtitleItem[];
  const plateCutFade = activeScene.id !== 'beat01_hook' ? interpolate(sceneFrame, [0, 7], [0.42, 0], { extrapolateRight: 'clamp' }) : 0;

  let telemetry: TelemetryContent = { kind: 'statement', eyebrow: "WARISAN BUDAYA TAKBENDA INDONESIA", headline: "Seni Sampyong · Duel Rotan!", headlineColor: "#F08A4B" };
  let pillText: string | undefined = episode.pillTag;
  let hideChrome = false;
  let activeInfoRows: InfoRowItem[] | null = null;
  let mapNode: React.ReactNode = null;
  let zoomCue: { zoomMultiplier: number; lockStrength: number; targetLabel?: string; accentColor?: string; anchorY?: number } | null = null;

  switch (activeScene.id) {
    case 'beat01_hook': {
      const kota = widePlate.points.kota_majalengka;
      const target = widePlate.points.target;
      const focusX = diveValue(sp, 0.14, 0.80, (kota[0] + target[0]) * 0.5, target[0] + (-18), -6);
      const focusY = diveValue(sp, 0.14, 0.80, (kota[1] + target[1]) * 0.5, target[1] - 10, -6);
      const scale = diveValue(sp, 0.14, 0.80, 1.34, 2.18, 0.14);
      const tiltX = diveValue(sp, 0.14, 0.80, 16, 28, 1.2);
      const lockP = interpolate(sp, [0.28, 0.82], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

      telemetry = {
        kind: 'statement',
        eyebrow: "WARISAN BUDAYA TAKBENDA INDONESIA",
        headline: "Seni Sampyong · Duel Rotan!",
        headlineColor: "#F08A4B",
        subEyebrow: "TRADISI KHAS MAJALENGKA",
        subHeadline: "Nama Unik dari 'Sam' (3) + 'Pyong' (Pukulan)",
        subColor: "#7DD3FC",
        subAppearFrame: Math.round(sceneDurFrames * 0.50),
      };
      zoomCue = { zoomMultiplier: scale / 1.24, lockStrength: lockP, targetLabel: "CIBODAS · KEC. MAJALENGKA", accentColor: "#F08A4B" };

      mapNode = (
        <MajalengkaMap
          image={widePlate.image}
          plateWidth={widePlate.width}
          plateHeight={widePlate.height}
          focusX={focusX}
          focusY={focusY}
          anchorX={0.5}
          anchorY={0.60}
          scale={scale}
          tiltX={tiltX}
          topScrimOpacity={0.78}
          polygons={[{ id: 'p1-mjl', paths: widePlate.polygons.kab_majalengka, mode: 'outline', fillColor: '#7DD3FC', fillOpacity: 0.10, strokeColor: '#7DD3FC', strokeWidth: 2.2, opacity: 0.84 }]}
          routes={[{ id: 'r1-main', points: widePlate.routes.main, progress: interpolate(sp, [0.20, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut }), color: "#F08A4B", glowColor: "#F08A4B", width: 4.5, dashed: true, headType: 'none', opacity: 0.88 }]}
          rings={[{ id: 'rg1-target', cx: target[0], cy: target[1], radius: widePlate.radiusTargetPx * 0.84, progress: interpolate(sp, [0.30, 0.84], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#F08A4B", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 }]}
          dots={[
            { id: 'd1-kota', x: kota[0], y: kota[1], appearFrame: 8, pulse: false, size: 9, color: '#FAF7F2' },
            { id: 'd1-target', x: target[0], y: target[1], appearFrame: Math.round(sceneDurFrames * 0.30), pulse: true, size: 12, color: "#F08A4B" },
          ]}
          labels={[
            { id: 'lb1-target', x: target[0] + (-18), y: target[1] - 28, text: "CIBODAS · MAJALENGKA", subtext: "AKAR SENI SAMPYONG", variant: 'landmark', align: "right", appearFrame: Math.round(sceneDurFrames * 0.34) },
          ]}
          sceneFrame={sceneFrame}
        />
      );
      break;
    }

    case 'beat02_lokasi': {
      const kota = corrPlate.points.kota_majalengka;
      const target = corrPlate.points.target;
      const midX = (kota[0] + target[0]) * 0.5;
      const midY = (kota[1] + target[1]) * 0.5;
      const focusX = diveValue(sp, 0.08, 0.78, kota[0], midX, 8);
      const focusY = diveValue(sp, 0.08, 0.78, kota[1] + 14, midY + 10, 6);
      const scale = diveValue(sp, 0.08, 0.78, 1.72, 1.40, 0.08);
      const tiltX = diveValue(sp, 0.08, 0.78, 20, 27, 1.0);
      const lockP = interpolate(sp, [0.18, 0.76], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
      const routeP = interpolate(sp, [0.16, 0.80], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut });

      telemetry = {
        kind: 'stat',
        eyebrow: "BERAKAR DARI TRADISI UJUNGAN",
        bigValue: "1960-AN",
        unit: "CIBODAS · MAJALENGKA",
        subtext: "Berawal dari permainan ketangkasan rakyat lalu ditata jadi seni tradisi",
        valueColor: "#7DD3FC",
        secondary: {
          eyebrow: "ATURAN BAKU PERTUNJUKAN",
          bigValue: "60 CM",
          unit: "ROTAN · MAKS 3 PUKULAN",
          subtext: "Sasaran dibatasi ketat hanya pada bagian betis belakang",
          valueColor: "#F08A4B",
          appearFrame: Math.round(sceneDurFrames * 0.46),
        },
      };
      zoomCue = { zoomMultiplier: scale / 1.15, lockStrength: lockP, targetLabel: "KOTA → CIBODAS MAJALENGKA", accentColor: "#7DD3FC", anchorY: 0.64 };

      mapNode = (
        <MajalengkaMap
          image={corrPlate.image}
          plateWidth={corrPlate.width}
          plateHeight={corrPlate.height}
          focusX={focusX}
          focusY={focusY}
          anchorX={0.5}
          anchorY={0.64}
          scale={scale}
          tiltX={tiltX}
          topScrimOpacity={0.80}
          routes={[{ id: 'r2-main', points: corrPlate.routes.main, progress: routeP, color: "#7DD3FC", glowColor: "#7DD3FC", width: 5.8, headType: 'spark', opacity: 0.96 }]}
          rings={[
            { id: 'rg2-kota', cx: kota[0], cy: kota[1], radius: corrPlate.radiusKotaPx * 0.72, progress: interpolate(sp, [0.06, 0.34], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: '#FAF7F2', fillOpacity: 0.12, pulseWave: false, opacity: 0.86 },
            { id: 'rg2-target', cx: target[0], cy: target[1], radius: corrPlate.radiusTargetPx * 0.84, progress: interpolate(sp, [0.54, 0.90], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#F08A4B", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 },
          ]}
          dots={[
            { id: 'd2-kota', x: kota[0], y: kota[1], appearFrame: 6, pulse: false, size: 10, color: '#FAF7F2' },
            { id: 'd2-target', x: target[0], y: target[1], appearFrame: Math.round(sceneDurFrames * 0.50), pulse: true, size: 12, color: "#F08A4B" },
          ]}
          labels={[
            { id: 'lb2-kota', x: kota[0] + (18), y: kota[1] - 24, text: 'KOTA MAJALENGKA', variant: 'city', align: "left", appearFrame: 8 },
            { id: 'lb2-target', x: target[0] + (-18), y: target[1] + 34, text: "CIBODAS · MAJALENGKA", subtext: "AKAR SENI SAMPYONG", variant: 'landmark', align: "right", appearFrame: Math.round(sceneDurFrames * 0.52) },
          ]}
          sceneFrame={sceneFrame}
        />
      );
      break;
    }

    case 'beat03_fakta': {
      activeInfoRows = INFO_ROWS;
      const target = microPlate.points.target;
      const focusX = interpolate(sp, [0, 1], [target[0] - 26, target[0] + 26], { easing: easeOut });
      const focusY = interpolate(sp, [0, 1], [target[1] + 18, target[1] - 18], { easing: easeOut });
      const scale = interpolate(sp, [0, 1], [1.96, 1.72], { easing: easeOut });
      const lockP = interpolate(sp, [0.16, 0.72], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

      telemetry = { kind: 'statement', eyebrow: "FILOSOFI & ATURAN MAIN SAMPYONG", headline: "Tiga Pukulan di Iringan Kendang", headlineColor: "#F08A4B" };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "WBTB INDONESIA · MAJALENGKA", accentColor: "#F08A4B", anchorY: 0.70 };

      mapNode = (
        <MajalengkaMap
          image={microPlate.image}
          plateWidth={microPlate.width}
          plateHeight={microPlate.height}
          focusX={focusX}
          focusY={focusY}
          anchorX={0.5}
          anchorY={0.70}
          scale={scale}
          tiltX={26}
          topScrimOpacity={0.83}
          rings={[{ id: 'rg3-micro', cx: target[0], cy: target[1], radius: microPlate.radiusMicroPx * 0.94, progress: interpolate(sp, [0.14, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#F08A4B", fillOpacity: 0.16, pulseWave: true, opacity: 0.94 }]}
          dots={[{ id: 'd3-target', x: target[0], y: target[1], appearFrame: 8, pulse: true, size: 12, color: "#F08A4B" }]}
          labels={[{ id: 'lb3-target', x: target[0], y: target[1] + 58, text: "CIBODAS · MAJALENGKA", variant: 'landmark', align: 'center', appearFrame: 10 }]}
          sceneFrame={sceneFrame}
        />
      );
      break;
    }

    case 'beat04_detail': {
      const target = microPlate.points.target;
      const focusX = diveValue(sp, 0.08, 0.76, target[0] + 42, target[0], -10);
      const focusY = diveValue(sp, 0.08, 0.76, target[1] - 36, target[1], 10);
      const scale = diveValue(sp, 0.08, 0.76, 1.54, 2.26, 0.14);
      const tiltX = diveValue(sp, 0.08, 0.76, 18, 30, 1.2);
      const lockP = interpolate(sp, [0.18, 0.74], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

      telemetry = {
        kind: 'stat',
        eyebrow: "ETIMOLOGI NAMA UNIK",
        bigValue: "3×",
        unit: "PUKULAN (SAM-PYONG)",
        subtext: "Lahir spontan dari penonton Tionghoa saat melihat aturan baru",
        valueColor: "#7DD3FC",
        secondary: {
          eyebrow: "ELEMEN PERTUNJUKAN TRADISI",
          bigValue: "MALANDANG",
          unit: "WASIT & KENDANG PENCAK",
          subtext: "Berpadu gerak pencak silat & gamelan Sunda penuh sportivitas",
          valueColor: "#34D399",
          appearFrame: Math.round(sceneDurFrames * 0.46),
        },
      };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "SENI PERTUNJUKAN MAJALENGKA", accentColor: "#7DD3FC", anchorY: 0.64 };

      mapNode = (
        <MajalengkaMap
          image={microPlate.image}
          plateWidth={microPlate.width}
          plateHeight={microPlate.height}
          focusX={focusX}
          focusY={focusY}
          anchorX={0.5}
          anchorY={0.64}
          scale={scale}
          tiltX={tiltX}
          topScrimOpacity={0.80}
          rings={[{ id: 'rg4-micro', cx: target[0], cy: target[1], radius: microPlate.radiusMicroPx * 0.90, progress: interpolate(sp, [0.16, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#7DD3FC", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 }]}
          dots={[{ id: 'd4-target', x: target[0], y: target[1], appearFrame: 8, pulse: true, size: 12, color: "#7DD3FC" }]}
          labels={[{ id: 'lb4-target', x: target[0], y: target[1] + 58, text: "CIBODAS · MAJALENGKA", subtext: "AKAR SENI SAMPYONG", variant: 'landmark', align: 'center', appearFrame: 10 }]}
          sceneFrame={sceneFrame}
        />
      );
      break;
    }

    case 'beat05_konteks': {
      const target = regionPlate.points.target;
      const focusX = interpolate(sp, [0, 1], [target[0] - 36, target[0] + 22], { easing: easeOut });
      const focusY = interpolate(sp, [0, 1], [target[1] + 18, target[1] - 18], { easing: easeOut });
      const scale = interpolate(sp, [0, 1], [1.60, 1.92], { easing: easeOut });
      const lockP = interpolate(sp, [0.16, 0.72], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

      telemetry = {
        kind: 'statement',
        eyebrow: "AKAR TRADISI AGRARIS SUNDA",
        headline: "Syukur Panen & Ritual Minta Hujan",
        headlineColor: "#34D399",
        subEyebrow: "WARISAN BUDAYA TAKBENDA (WBTB)",
        subHeadline: "Dijaga Pegiat Seni Lokal Majalengka",
        subColor: "#F08A4B",
        subAppearFrame: Math.round(sceneDurFrames * 0.46),
      };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "CIBODAS · MAJALENGKA", accentColor: "#34D399", anchorY: 0.64 };

      mapNode = (
        <MajalengkaMap
          image={regionPlate.image}
          plateWidth={regionPlate.width}
          plateHeight={regionPlate.height}
          focusX={focusX}
          focusY={focusY}
          anchorX={0.5}
          anchorY={0.64}
          scale={scale}
          tiltX={24}
          topScrimOpacity={0.80}
          routes={[{ id: 'r5-main', points: regionPlate.routes.main, progress: 1, color: "#34D399", glowColor: "#34D399", width: 4.8, dashed: true, headType: 'none', opacity: 0.88 }]}
          rings={[{ id: 'rg5-region', cx: target[0], cy: target[1], radius: regionPlate.radiusRegionPx * 0.86, progress: interpolate(sp, [0.16, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#34D399", fillOpacity: 0.16, pulseWave: true, opacity: 0.94 }]}
          dots={[{ id: 'd5-target', x: target[0], y: target[1], appearFrame: 6, pulse: true, size: 12, color: "#34D399" }]}
          labels={[{ id: 'lb5-target', x: target[0], y: target[1] + 56, text: "CIBODAS · MAJALENGKA", subtext: "AKAR SENI SAMPYONG", variant: 'landmark', align: 'center', appearFrame: 8 }]}
          sceneFrame={sceneFrame}
        />
      );
      break;
    }

    case 'beat06_penutup': {
      const kota = widePlate.points.kota_majalengka;
      const target = widePlate.points.target;
      const midX = (kota[0] + target[0]) * 0.5;
      const midY = (kota[1] + target[1]) * 0.5;
      const focusX = interpolate(sp, [0, 1], [target[0], midX], { easing: easeOut });
      const focusY = interpolate(sp, [0, 1], [target[1], midY], { easing: easeOut });
      const scale = interpolate(sp, [0, 1], [1.90, 1.40], { easing: easeOut });

      telemetry = {
        kind: 'finale',
        eyebrow: "SPORTIVITAS & KEARIFAN LOKAL",
        line1: "Rotan 60 Cm, Maks 3 Pukulan,",
        line2: "Iringan Kendang Pencak & Doa Bumi.",
        line3: "Seni Sampyong · Majalengka.",
        ctaEyebrow: "AKANG DAN TETEH PERNAH NONTON?",
        ctaText: "Masih sering ada di hajatan? Komen ya!",
        line2Frame: Math.round(sceneDurFrames * 0.22),
        line3Frame: Math.round(sceneDurFrames * 0.44),
        ctaFrame: Math.round(sceneDurFrames * 0.66),
      };

      mapNode = (
        <MajalengkaMap
          image={widePlate.image}
          plateWidth={widePlate.width}
          plateHeight={widePlate.height}
          focusX={focusX}
          focusY={focusY}
          anchorX={0.5}
          anchorY={0.60}
          scale={scale}
          tiltX={22}
          topScrimOpacity={0.82}
          polygons={[{ id: 'pf-mjl', paths: widePlate.polygons.kab_majalengka, mode: 'outline', fillColor: '#7DD3FC', fillOpacity: 0.12, strokeColor: '#7DD3FC', strokeWidth: 2.2, opacity: 0.88 }]}
          routes={[{ id: 'rf-main', points: widePlate.routes.main, progress: 1, color: "#F08A4B", glowColor: "#F08A4B", width: 5.0, headType: 'none', opacity: 0.92 }]}
          dots={[
            { id: 'df-kota', x: kota[0], y: kota[1], appearFrame: 4, pulse: false, size: 9, color: '#FAF7F2' },
            { id: 'df-target', x: target[0], y: target[1], appearFrame: 6, pulse: true, size: 12, color: "#F08A4B" },
          ]}
          labels={[
            { id: 'lbf-kota', x: kota[0] + (18), y: kota[1] - 18, text: 'KOTA MAJALENGKA', variant: 'city', align: "left", appearFrame: 6 },
            { id: 'lbf-target', x: target[0] + (-18), y: target[1] + 24, text: "CIBODAS · MAJALENGKA", variant: 'landmark', align: "right", appearFrame: 8 },
          ]}
          sceneFrame={sceneFrame}
        />
      );
      break;
    }

    default: {
      hideChrome = true;
      pillText = undefined;
      const target = widePlate.points.target;
      const focusX = interpolate(sp, [0, 1], [target[0] - 24, target[0] + 12], { easing: easeOut });
      const focusY = interpolate(sp, [0, 1], [target[1], target[1] - 18], { easing: easeOut });
      const scale = interpolate(sp, [0, 1], [1.62, 1.44], { easing: easeOut });
      telemetry = { kind: 'outro', pill: episode.pillOutro, brand: episode.brand, tagline: episode.tagline, question: episode.ctaQuestion, sources: episode.sourcesText };
      mapNode = <MajalengkaMap image={widePlate.image} plateWidth={widePlate.width} plateHeight={widePlate.height} focusX={focusX} focusY={focusY} anchorX={0.5} anchorY={0.56} scale={scale} tiltX={22} topScrimOpacity={0.86} sceneFrame={sceneFrame} />;
      break;
    }
  }

  const audioBase = 'audio/ep25';
  return (
    <AbsoluteFill style={{ backgroundColor: '#0B151E', overflow: 'hidden' }}>
      {mapNode}
      {plateCutFade > 0.01 && <AbsoluteFill style={{ backgroundColor: '#070F16', opacity: plateCutFade, pointerEvents: 'none', zIndex: 35 }} />}
      {!hideChrome && zoomCue && <ZoomFocusCue zoomMultiplier={zoomCue.zoomMultiplier} lockStrength={zoomCue.lockStrength} targetLabel={zoomCue.targetLabel} accentColor={zoomCue.accentColor} anchorY={zoomCue.anchorY ?? 0.60} />}
      <TopBrandHeader brand={episode.brand} attr1={episode.attributionLine1} attr2={episode.attributionLine2} pillText={pillText} hideChrome={hideChrome} />
      <TelemetryOverlay content={telemetry} sceneFrame={sceneFrame} topOffset={hideChrome ? 0 : 298} />
      {!hideChrome && activeInfoRows && <FloatingInfoCardList rows={activeInfoRows} sceneFrame={sceneFrame} sceneDurFrames={sceneDurFrames} />}
      {!hideChrome && <MinimalVerticalSubtitle subtitles={subtitles} curSec={curSec} />}
      <Audio src={staticFile(`${audioBase}/vo_master.mp3`)} volume={1.0} />
      <Audio src={staticFile(`${audioBase}/bgm_chill.mp3`)} volume={0.24} />
      <Audio src={staticFile(`${audioBase}/sfx_master.mp3`)} volume={0.56} />
    </AbsoluteFill>
  );
};
