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
import episode from '../data/ep23_bukit_sanghyang_dora_leuwimunding.json';
import timeline from './ep23_timeline.json';
import captionsRaw from './ep23_captions.json';
import geoData from './ep23_geo_data.json';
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
  { tag: "385 MDPL", label: "Trekking ringan 1–1,5 jam ramah pendaki pemula", pct: 0.14, color: "#34D399" },
  { tag: "GUGUSAN BUKIT", label: "Sering dijuluki 'Raja Ampat' versi daratan hijau", pct: 0.44, color: "#F08A4B" },
  { tag: "CITY LIGHT", label: "Spot tenda, lautan kabut & sunrise berlatar Ciremai", pct: 0.72, color: "#7DD3FC" },
];

export const MajalengkalogiEp23: React.FC = () => {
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

  let telemetry: TelemetryContent = { kind: 'statement', eyebrow: "'RAJA AMPAT' VERSI DARATAN HIJAU", headline: "Bukit Sanghyang Dora · 385 Mdpl!", headlineColor: "#34D399" };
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
        eyebrow: "'RAJA AMPAT' VERSI DARATAN HIJAU",
        headline: "Bukit Sanghyang Dora · 385 Mdpl!",
        headlineColor: "#34D399",
        subEyebrow: "DESA LEUWIKUJANG · LEUWIMUNDING",
        subHeadline: "Spot Camping Pemula Paling Viral",
        subColor: "#F08A4B",
        subAppearFrame: Math.round(sceneDurFrames * 0.50),
      };
      zoomCue = { zoomMultiplier: scale / 1.24, lockStrength: lockP, targetLabel: "BUKIT SANGHYANG DORA · 385 MDPL", accentColor: "#34D399" };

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
          routes={[{ id: 'r1-main', points: widePlate.routes.main, progress: interpolate(sp, [0.20, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut }), color: "#34D399", glowColor: "#34D399", width: 4.5, dashed: true, headType: 'none', opacity: 0.88 }]}
          rings={[{ id: 'rg1-target', cx: target[0], cy: target[1], radius: widePlate.radiusTargetPx * 0.84, progress: interpolate(sp, [0.30, 0.84], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#34D399", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 }]}
          dots={[
            { id: 'd1-kota', x: kota[0], y: kota[1], appearFrame: 8, pulse: false, size: 9, color: '#FAF7F2' },
            { id: 'd1-target', x: target[0], y: target[1], appearFrame: Math.round(sceneDurFrames * 0.30), pulse: true, size: 12, color: "#34D399" },
          ]}
          labels={[
            { id: 'lb1-target', x: target[0] + (-18), y: target[1] - 28, text: "SANGHYANG DORA", subtext: "LEUWIKUJANG · LEUWIMUNDING", variant: 'landmark', align: "right", appearFrame: Math.round(sceneDurFrames * 0.34) },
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
        eyebrow: "DESA LEUWIKUJANG · KEC. LEUWIMUNDING",
        bigValue: "385 M",
        unit: "ELEVASI PUNCAK",
        subtext: `Berjarak ${geoData.stats.kotaToTargetKm.toFixed(1).replace('.', ',')} km ke timur laut dari pusat Kota Majalengka`,
        valueColor: "#F08A4B",
        secondary: {
          eyebrow: "TREKKING RAMAH PEMULA",
          bigValue: "1–1,5 JAM",
          unit: "DARI BASECAMP",
          subtext: "Jalur bersahabat menuju hamparan gugusan bukit hijau 360°",
          valueColor: "#34D399",
          appearFrame: Math.round(sceneDurFrames * 0.46),
        },
      };
      zoomCue = { zoomMultiplier: scale / 1.15, lockStrength: lockP, targetLabel: "KOTA → LEUWIMUNDING", accentColor: "#F08A4B", anchorY: 0.64 };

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
          routes={[{ id: 'r2-main', points: corrPlate.routes.main, progress: routeP, color: "#F08A4B", glowColor: "#F08A4B", width: 5.8, headType: 'spark', opacity: 0.96 }]}
          rings={[
            { id: 'rg2-kota', cx: kota[0], cy: kota[1], radius: corrPlate.radiusKotaPx * 0.72, progress: interpolate(sp, [0.06, 0.34], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: '#FAF7F2', fillOpacity: 0.12, pulseWave: false, opacity: 0.86 },
            { id: 'rg2-target', cx: target[0], cy: target[1], radius: corrPlate.radiusTargetPx * 0.84, progress: interpolate(sp, [0.54, 0.90], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#34D399", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 },
          ]}
          dots={[
            { id: 'd2-kota', x: kota[0], y: kota[1], appearFrame: 6, pulse: false, size: 10, color: '#FAF7F2' },
            { id: 'd2-target', x: target[0], y: target[1], appearFrame: Math.round(sceneDurFrames * 0.50), pulse: true, size: 12, color: "#34D399" },
          ]}
          labels={[
            { id: 'lb2-kota', x: kota[0] + (18), y: kota[1] - 24, text: 'KOTA MAJALENGKA', variant: 'city', align: "left", appearFrame: 8 },
            { id: 'lb2-target', x: target[0] + (-18), y: target[1] + 34, text: "SANGHYANG DORA", subtext: "LEUWIKUJANG · LEUWIMUNDING", variant: 'landmark', align: "right", appearFrame: Math.round(sceneDurFrames * 0.52) },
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

      telemetry = { kind: 'statement', eyebrow: "DAYA TARIK SANGHYANG DORA", headline: "Gugusan Bukit & View Ciremai", headlineColor: "#34D399" };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "PUNCAK SANGHYANG DORA", accentColor: "#34D399", anchorY: 0.70 };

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
          rings={[{ id: 'rg3-micro', cx: target[0], cy: target[1], radius: microPlate.radiusMicroPx * 0.94, progress: interpolate(sp, [0.14, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#34D399", fillOpacity: 0.16, pulseWave: true, opacity: 0.94 }]}
          dots={[{ id: 'd3-target', x: target[0], y: target[1], appearFrame: 8, pulse: true, size: 12, color: "#34D399" }]}
          labels={[{ id: 'lb3-target', x: target[0], y: target[1] + 58, text: "SANGHYANG DORA", variant: 'landmark', align: 'center', appearFrame: 10 }]}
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
        eyebrow: "FAVORIT CAMPING CERIA",
        bigValue: "360°",
        unit: "PANORAMA BUKIT HIJAU",
        subtext: "Berlatar langsung megahnya puncak Gunung Ciremai di sebelah timur",
        valueColor: "#F08A4B",
        secondary: {
          eyebrow: "MOMEN TERBAIK BERKEMAH",
          bigValue: "SUNRISE",
          unit: "& GEMERLAP CITY LIGHT",
          subtext: "Malam penuh cahaya kota, pagi disambut kabut tipis perbukitan",
          valueColor: "#7DD3FC",
          appearFrame: Math.round(sceneDurFrames * 0.46),
        },
      };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "CAMPING GROUND LEUWIKUJANG", accentColor: "#F08A4B", anchorY: 0.64 };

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
          rings={[{ id: 'rg4-micro', cx: target[0], cy: target[1], radius: microPlate.radiusMicroPx * 0.90, progress: interpolate(sp, [0.16, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#F08A4B", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 }]}
          dots={[{ id: 'd4-target', x: target[0], y: target[1], appearFrame: 8, pulse: true, size: 12, color: "#F08A4B" }]}
          labels={[{ id: 'lb4-target', x: target[0], y: target[1] + 58, text: "SANGHYANG DORA", subtext: "LEUWIKUJANG · LEUWIMUNDING", variant: 'landmark', align: 'center', appearFrame: 10 }]}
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
        eyebrow: "PERBUKITAN TIMUR LAUT MAJALENGKA",
        headline: "City Light Malam & Kabut Pagi",
        headlineColor: "#7DD3FC",
        subEyebrow: "ALAM ASRI LEUWIMUNDING",
        subHeadline: "Destinasi Healing Akhir Pekan!",
        subColor: "#34D399",
        subAppearFrame: Math.round(sceneDurFrames * 0.46),
      };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "PERBUKITAN LEUWIKUJANG", accentColor: "#7DD3FC", anchorY: 0.64 };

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
          routes={[{ id: 'r5-main', points: regionPlate.routes.main, progress: 1, color: "#7DD3FC", glowColor: "#7DD3FC", width: 4.8, dashed: true, headType: 'none', opacity: 0.88 }]}
          rings={[{ id: 'rg5-region', cx: target[0], cy: target[1], radius: regionPlate.radiusRegionPx * 0.86, progress: interpolate(sp, [0.16, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#7DD3FC", fillOpacity: 0.16, pulseWave: true, opacity: 0.94 }]}
          dots={[{ id: 'd5-target', x: target[0], y: target[1], appearFrame: 6, pulse: true, size: 12, color: "#7DD3FC" }]}
          labels={[{ id: 'lb5-target', x: target[0], y: target[1] + 56, text: "SANGHYANG DORA", subtext: "LEUWIKUJANG · LEUWIMUNDING", variant: 'landmark', align: 'center', appearFrame: 8 }]}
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
        eyebrow: "NEGERI DI ATAS BUKIT LEUWIMUNDING",
        line1: "385 Mdpl Ramah Pemula,",
        line2: "Gugusan Bukit & View Ciremai.",
        line3: "Bukit Sanghyang Dora · Majalengka.",
        ctaEyebrow: "AKANG DAN TETEH PERNAH CAMPING?",
        ctaText: "Ajak siapa nih ke sini? Komen ya!",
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
          routes={[{ id: 'rf-main', points: widePlate.routes.main, progress: 1, color: "#34D399", glowColor: "#34D399", width: 5.0, headType: 'none', opacity: 0.92 }]}
          dots={[
            { id: 'df-kota', x: kota[0], y: kota[1], appearFrame: 4, pulse: false, size: 9, color: '#FAF7F2' },
            { id: 'df-target', x: target[0], y: target[1], appearFrame: 6, pulse: true, size: 12, color: "#34D399" },
          ]}
          labels={[
            { id: 'lbf-kota', x: kota[0] + (18), y: kota[1] - 18, text: 'KOTA MAJALENGKA', variant: 'city', align: "left", appearFrame: 6 },
            { id: 'lbf-target', x: target[0] + (-18), y: target[1] + 24, text: "SANGHYANG DORA", variant: 'landmark', align: "right", appearFrame: 8 },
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

  const audioBase = 'audio/ep23';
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
