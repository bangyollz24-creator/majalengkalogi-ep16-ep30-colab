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
import episode from '../data/ep22_gunung_karang_pancurendang.json';
import timeline from './ep22_timeline.json';
import captionsRaw from './ep22_captions.json';
import geoData from './ep22_geo_data.json';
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
  { tag: "SERIBU GOA", label: "Celah batu purba bekas tempat sembunyi pejuang", pct: 0.14, color: "#F08A4B" },
  { tag: "GEOLOGI & MITOS", label: "Vulkanis purba & kisah rakyat legenda Sangkuriang", pct: 0.44, color: "#FAF7F2" },
  { tag: "VIEW CILUTUNG", label: "Spot sunrise & sunset dekat pusat Kota Majalengka", pct: 0.72, color: "#34D399" },
];

export const MajalengkalogiEp22: React.FC = () => {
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

  let telemetry: TelemetryContent = { kind: 'statement', eyebrow: "20 MENIT DARI PUSAT KOTA", headline: "Bukit Batu 'Seribu Goa'!", headlineColor: "#F08A4B" };
  let pillText: string | undefined = episode.pillTag;
  let hideChrome = false;
  let activeInfoRows: InfoRowItem[] | null = null;
  let mapNode: React.ReactNode = null;
  let zoomCue: { zoomMultiplier: number; lockStrength: number; targetLabel?: string; accentColor?: string; anchorY?: number } | null = null;

  switch (activeScene.id) {
    case 'beat01_hook': {
      const kota = widePlate.points.kota_majalengka;
      const target = widePlate.points.target;
      const focusX = diveValue(sp, 0.14, 0.80, (kota[0] + target[0]) * 0.5, target[0] + (18), -6);
      const focusY = diveValue(sp, 0.14, 0.80, (kota[1] + target[1]) * 0.5, target[1] - 10, -6);
      const scale = diveValue(sp, 0.14, 0.80, 1.34, 2.18, 0.14);
      const tiltX = diveValue(sp, 0.14, 0.80, 16, 28, 1.2);
      const lockP = interpolate(sp, [0.28, 0.82], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

      telemetry = {
        kind: 'statement',
        eyebrow: "20 MENIT DARI PUSAT KOTA",
        headline: "Bukit Batu 'Seribu Goa'!",
        headlineColor: "#F08A4B",
        subEyebrow: "BLOK PANCURENDANG · BABAKAN JAWA",
        subHeadline: "Taman Batu Gunung Karang · Majalengka",
        subColor: "#34D399",
        subAppearFrame: Math.round(sceneDurFrames * 0.50),
      };
      zoomCue = { zoomMultiplier: scale / 1.24, lockStrength: lockP, targetLabel: "GUNUNG KARANG · BABAKAN JAWA", accentColor: "#F08A4B" };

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
            { id: 'lb1-target', x: target[0] + (18), y: target[1] - 28, text: "GN. KARANG PANCURENDANG", subtext: "BABAKAN JAWA · MAJALENGKA", variant: 'landmark', align: "left", appearFrame: Math.round(sceneDurFrames * 0.34) },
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
        eyebrow: "KEL. BABAKAN JAWA · KEC. MAJALENGKA",
        bigValue: `${geoData.stats.kotaToTargetKm.toFixed(1).replace('.', ',')}`,
        unit: "KM DARI PUSAT KOTA",
        subtext: "Hanya sekitar 20 menit berkendara menuju area hutan pinus Perhutani",
        valueColor: "#34D399",
        secondary: {
          eyebrow: "JULUKAN FORMASI BATU RAKSASA",
          bigValue: "SERIBU GOA",
          unit: "RONGGA BATU ALAMI",
          subtext: "Celah tumpukan batu besar yang eksotis bagai Grand Canyon mini",
          valueColor: "#F08A4B",
          appearFrame: Math.round(sceneDurFrames * 0.46),
        },
      };
      zoomCue = { zoomMultiplier: scale / 1.15, lockStrength: lockP, targetLabel: "KOTA → PANCURENDANG", accentColor: "#34D399", anchorY: 0.64 };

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
          routes={[{ id: 'r2-main', points: corrPlate.routes.main, progress: routeP, color: "#34D399", glowColor: "#34D399", width: 5.8, headType: 'spark', opacity: 0.96 }]}
          rings={[
            { id: 'rg2-kota', cx: kota[0], cy: kota[1], radius: corrPlate.radiusKotaPx * 0.72, progress: interpolate(sp, [0.06, 0.34], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: '#FAF7F2', fillOpacity: 0.12, pulseWave: false, opacity: 0.86 },
            { id: 'rg2-target', cx: target[0], cy: target[1], radius: corrPlate.radiusTargetPx * 0.84, progress: interpolate(sp, [0.54, 0.90], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#F08A4B", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 },
          ]}
          dots={[
            { id: 'd2-kota', x: kota[0], y: kota[1], appearFrame: 6, pulse: false, size: 10, color: '#FAF7F2' },
            { id: 'd2-target', x: target[0], y: target[1], appearFrame: Math.round(sceneDurFrames * 0.50), pulse: true, size: 12, color: "#F08A4B" },
          ]}
          labels={[
            { id: 'lb2-kota', x: kota[0] + (-18), y: kota[1] - 24, text: 'KOTA MAJALENGKA', variant: 'city', align: "right", appearFrame: 8 },
            { id: 'lb2-target', x: target[0] + (18), y: target[1] + 34, text: "GN. KARANG PANCURENDANG", subtext: "BABAKAN JAWA · MAJALENGKA", variant: 'landmark', align: "left", appearFrame: Math.round(sceneDurFrames * 0.52) },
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

      telemetry = { kind: 'statement', eyebrow: "GEOLOGI PURBA & CERITA RAKYAT", headline: "Tumpukan Batu & Hutan Pinus", headlineColor: "#F08A4B" };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "TAMAN BATU PANCURENDANG", accentColor: "#F08A4B", anchorY: 0.70 };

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
          labels={[{ id: 'lb3-target', x: target[0], y: target[1] + 58, text: "GN. KARANG PANCURENDANG", variant: 'landmark', align: 'center', appearFrame: 10 }]}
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
        eyebrow: "BENTANG ALAM EKSOTIS",
        bigValue: "20 MNT",
        unit: "AKSES DEKAT KOTA",
        subtext: "Perpaduan tebing batu megah & teduhnya hutan pinus Perhutani",
        valueColor: "#34D399",
        secondary: {
          eyebrow: "PANORAMA DARI PUNCAK TEBING",
          bigValue: "CILUTUNG",
          unit: "LEMBAH HIJAU ALAMI",
          subtext: "Sudut pandang tinggi favorit pemburu matahari terbit & terbenam",
          valueColor: "#7DD3FC",
          appearFrame: Math.round(sceneDurFrames * 0.46),
        },
      };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "TEBING BATU GUNUNG KARANG", accentColor: "#34D399", anchorY: 0.64 };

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
          rings={[{ id: 'rg4-micro', cx: target[0], cy: target[1], radius: microPlate.radiusMicroPx * 0.90, progress: interpolate(sp, [0.16, 0.78], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), color: "#34D399", fillOpacity: 0.18, pulseWave: true, opacity: 0.96 }]}
          dots={[{ id: 'd4-target', x: target[0], y: target[1], appearFrame: 8, pulse: true, size: 12, color: "#34D399" }]}
          labels={[{ id: 'lb4-target', x: target[0], y: target[1] + 58, text: "GN. KARANG PANCURENDANG", subtext: "BABAKAN JAWA · MAJALENGKA", variant: 'landmark', align: 'center', appearFrame: 10 }]}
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
        eyebrow: "SPOT SUNRISE & SUNSET DEKAT KOTA",
        headline: "Lembah Sungai Cilutung dari Atas",
        headlineColor: "#7DD3FC",
        subEyebrow: "PERHUTANAN SOSIAL BABAKAN JAWA",
        subHeadline: "Sejuk, Eksotis & Ramah Dikunjungi",
        subColor: "#F08A4B",
        subAppearFrame: Math.round(sceneDurFrames * 0.46),
      };
      zoomCue = { zoomMultiplier: scale / 1.20, lockStrength: lockP, targetLabel: "LEMBAH PANCURENDANG", accentColor: "#7DD3FC", anchorY: 0.64 };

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
          labels={[{ id: 'lb5-target', x: target[0], y: target[1] + 56, text: "GN. KARANG PANCURENDANG", subtext: "BABAKAN JAWA · MAJALENGKA", variant: 'landmark', align: 'center', appearFrame: 8 }]}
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
        eyebrow: "FORMASI BATU PURBA MAJALENGKA",
        line1: "Cuma 20 Menit dari Kota,",
        line2: "Bukit Batu 'Seribu Goa' & Pinus.",
        line3: "Gunung Karang · Pancurendang.",
        ctaEyebrow: "AKANG DAN TETEH PERNAH KE SINI?",
        ctaText: "Lebih suka sunrise atau sunsetnya? Komen!",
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
            { id: 'lbf-kota', x: kota[0] + (-18), y: kota[1] - 18, text: 'KOTA MAJALENGKA', variant: 'city', align: "right", appearFrame: 6 },
            { id: 'lbf-target', x: target[0] + (18), y: target[1] + 24, text: "GN. KARANG PANCURENDANG", variant: 'landmark', align: "left", appearFrame: 8 },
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

  const audioBase = 'audio/ep22';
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
