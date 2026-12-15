import React from 'react';
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_DISPLAY, FONT_MONO } from '../fonts';

export interface MapPolygon {
  id: string;
  paths: string[];
  mode: 'outline' | 'amber-footprint' | 'dashed-border';
  strokeColor?: string;
  fillColor?: string;
  fillOpacity?: number;
  strokeWidth?: number;
  opacity?: number;
  transform?: string;
}

export interface MapRoute {
  id: string;
  points: number[][];
  progress: number;
  color: string;
  glowColor?: string;
  coreColor?: string;
  width?: number;
  headType?: 'spark' | 'plane' | 'shuttle' | 'none';
  dashed?: boolean;
  opacity?: number;
}

export interface MapTerrainLabel {
  id: string;
  x: number;
  y: number;
  text: string;
  subtext?: string;
  variant?: 'terrain' | 'city' | 'landmark' | 'border-note';
  appearFrame?: number;
  fadeOutFrame?: number;
  align?: 'left' | 'center' | 'right';
}

export interface MapNodeDot {
  id: string;
  x: number;
  y: number;
  appearFrame: number;
  color?: string;
  size?: number;
  pulse?: boolean;
}

export interface MapRing {
  id: string;
  cx: number;
  cy: number;
  radius: number;
  progress: number; // 0..1 expansion
  color?: string;
  fillOpacity?: number;
  dashed?: boolean;
  pulseWave?: boolean;
  radiusLabel?: string;
  opacity?: number;
}

export interface MajalengkaMapProps {
  image: string;
  plateWidth: number;
  plateHeight: number;
  focusX: number;
  focusY: number;
  anchorX?: number;
  anchorY?: number;
  scale: number;
  tiltX?: number;
  rotateZ?: number;
  polygons?: MapPolygon[];
  rings?: MapRing[];
  routes?: MapRoute[];
  labels?: MapTerrainLabel[];
  dots?: MapNodeDot[];
  runwayPlane?: {
    a: [number, number];
    b: [number, number];
    progress: number; // 0..1
    opacity: number;
  };
  sceneFrame: number;
  topScrimOpacity?: number;
}

function polylineMetrics(points: number[][]): { totalLen: number; cumLens: number[]; d: string } {
  if (points.length === 0) return { totalLen: 0, cumLens: [], d: '' };
  const cumLens = [0];
  let total = 0;
  for (let i = 1; i < points.length; i++) {
    total += Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    cumLens.push(total);
  }
  const d = points.map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  return { totalLen: Math.max(1, total), cumLens, d };
}

function samplePolyline(points: number[][], cumLens: number[], totalLen: number, progress: number): { pos: [number, number]; angleDeg: number } {
  if (points.length === 0) return { pos: [0, 0], angleDeg: 0 };
  if (points.length === 1) return { pos: [points[0][0], points[0][1]], angleDeg: 0 };
  const p = Math.max(0, Math.min(1, progress));
  const target = totalLen * p;
  for (let i = 1; i < cumLens.length; i++) {
    if (cumLens[i] >= target || i === cumLens.length - 1) {
      const segLen = Math.max(1e-5, cumLens[i] - cumLens[i - 1]);
      const t = Math.max(0, Math.min(1, (target - cumLens[i - 1]) / segLen));
      const dx = points[i][0] - points[i - 1][0];
      const dy = points[i][1] - points[i - 1][1];
      const angleDeg = (Math.atan2(dy, dx) * 180) / Math.PI;
      return {
        pos: [points[i - 1][0] + dx * t, points[i - 1][1] + dy * t],
        angleDeg,
      };
    }
  }
  return { pos: [points[0][0], points[0][1]], angleDeg: 0 };
}

export const MajalengkaMap: React.FC<MajalengkaMapProps> = ({
  image,
  plateWidth,
  plateHeight,
  focusX,
  focusY,
  anchorX = 0.5,
  anchorY = 0.5,
  scale,
  tiltX = 20,
  rotateZ = 0,
  polygons = [],
  rings = [],
  routes = [],
  labels = [],
  dots = [],
  runwayPlane,
  sceneFrame,
  topScrimOpacity = 0.72,
}) => {
  const frame = useCurrentFrame();
  const { width, fps } = useVideoConfig();

  const screenAnchorX = width * anchorX;
  const screenAnchorY = 1920 * anchorY;
  const invScale = 1 / Math.max(0.45, scale);

  const tx = screenAnchorX - focusX * scale;
  const ty = screenAnchorY - focusY * scale;

  return (
    <AbsoluteFill style={{ backgroundColor: '#0B151E', overflow: 'hidden' }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          perspective: '1750px',
          perspectiveOrigin: `${anchorX * 100}% ${anchorY * 100}%`,
        }}
      >
        <div
          style={{
            position: 'absolute',
            inset: 0,
            transformStyle: 'preserve-3d',
            transform: `rotateX(${tiltX}deg) rotateZ(${rotateZ}deg)`,
            transformOrigin: `${anchorX * 100}% ${anchorY * 100}%`,
          }}
        >
          <div
            style={{
              position: 'absolute',
              left: 0,
              top: 0,
              width: plateWidth,
              height: plateHeight,
              transformOrigin: '0 0',
              transform: `translate3d(${tx}px, ${ty}px, 0) scale(${scale})`,
            }}
          >
            {/* Real Esri Satellite Imagery */}
            <Img
              src={staticFile(image)}
              style={{
                width: plateWidth,
                height: plateHeight,
                display: 'block',
                objectFit: 'cover',
              }}
            />

            {/* Vector Map Overlays */}
            <svg
              width={plateWidth}
              height={plateHeight}
              viewBox={`0 0 ${plateWidth} ${plateHeight}`}
              style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'visible' }}
            >
              <defs>
                <filter id="mjGlowSoft" x="-40%" y="-40%" width="180%" height="180%">
                  <feGaussianBlur stdDeviation={10 * invScale} result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
                <filter id="mjGlowSharp" x="-30%" y="-30%" width="160%" height="160%">
                  <feGaussianBlur stdDeviation={3.5 * invScale} result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
              </defs>

              {/* 1. Administrative Boundaries & Territory Polygons */}
              {polygons.map((poly) => {
                const op = poly.opacity ?? 1;
                if (op <= 0.01) return null;
                const isAccent = poly.mode === 'amber-footprint';
                const isDashed = poly.mode === 'dashed-border';
                const strokeCol = poly.strokeColor ?? (isAccent ? '#FDBA74' : '#FAF7F2');
                const fillCol = poly.fillColor ?? (isAccent ? '#F08A4B' : '#FAF7F2');
                const fillOp = poly.fillOpacity ?? (isAccent ? 0.48 : 0.06);
                const sw = (poly.strokeWidth ?? (isAccent ? 2.6 : 2.1)) * invScale;

                return (
                  <g key={poly.id} opacity={op} transform={poly.transform}>
                    {poly.paths.map((d, i) => (
                      <path
                        key={i}
                        d={d}
                        fill={isDashed ? 'none' : fillCol}
                        fillOpacity={isDashed ? 0 : fillOp}
                        stroke={strokeCol}
                        strokeWidth={sw}
                        strokeOpacity={isAccent ? 0.95 : 0.82}
                        strokeDasharray={isDashed ? `${8 * invScale} ${6 * invScale}` : undefined}
                        strokeLinejoin="round"
                        strokeLinecap="round"
                        filter={isAccent ? 'url(#mjGlowSharp)' : undefined}
                      />
                    ))}
                  </g>
                );
              })}

              {/* 1b. Glowing Radius / Radar Rings */}
              {rings.map((rg) => {
                const p = Math.max(0, Math.min(1, rg.progress));
                const op = rg.opacity ?? 1;
                if (p <= 0.01 || op <= 0.01) return null;
                const col = rg.color ?? '#F08A4B';
                const r = rg.radius * p;
                const wave = (frame % 54) / 54;
                const sw = 2.6 * invScale;
                return (
                  <g key={rg.id} opacity={op}>
                    <circle
                      cx={rg.cx}
                      cy={rg.cy}
                      r={r}
                      fill={col}
                      fillOpacity={(rg.fillOpacity ?? 0.14) * p}
                      stroke="none"
                    />
                    {rg.pulseWave && p > 0.7 && (
                      <circle
                        cx={rg.cx}
                        cy={rg.cy}
                        r={r * (0.35 + wave * 0.85)}
                        fill="none"
                        stroke={col}
                        strokeWidth={2.0 * invScale}
                        strokeOpacity={(1 - wave) * 0.55}
                      />
                    )}
                    <circle
                      cx={rg.cx}
                      cy={rg.cy}
                      r={r}
                      fill="none"
                      stroke={col}
                      strokeWidth={sw * 3.6}
                      strokeOpacity={0.20}
                    />
                    <circle
                      cx={rg.cx}
                      cy={rg.cy}
                      r={r}
                      fill="none"
                      stroke="#FDBA74"
                      strokeWidth={sw}
                      strokeDasharray={rg.dashed !== false ? `${10 * invScale} ${7 * invScale}` : undefined}
                      strokeOpacity={0.95}
                    />
                    {rg.radiusLabel && p > 0.55 && (
                      <g opacity={interpolate(p, [0.55, 0.95], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })}>
                        <line
                          x1={rg.cx}
                          y1={rg.cy}
                          x2={rg.cx + r * 0.707}
                          y2={rg.cy - r * 0.707}
                          stroke="#FAF7F2"
                          strokeWidth={2.0 * invScale}
                          strokeDasharray={`${6 * invScale} ${5 * invScale}`}
                          strokeOpacity={0.85}
                        />
                        <circle cx={rg.cx} cy={rg.cy} r={4.5 * invScale} fill="#FAF7F2" />
                        <text
                          x={rg.cx + r * 0.38}
                          y={rg.cy - r * 0.44}
                          fill="#FDBA74"
                          fontSize={16 * invScale}
                          fontWeight={700}
                          fontFamily={FONT_MONO}
                          letterSpacing={`${1.8 * invScale}px`}
                          textAnchor="middle"
                          style={{ textShadow: '0 2px 10px rgba(0,0,0,0.95)' }}
                        >
                          {rg.radiusLabel}
                        </text>
                      </g>
                    )}
                  </g>
                );
              })}

              {/* 2. Glowing Luminous Routes */}
              {routes.map((rt) => {
                const p = Math.max(0, Math.min(1, rt.progress));
                const op = rt.opacity ?? 1;
                if (p <= 0.002 || op <= 0.01 || rt.points.length < 2) return null;
                const { totalLen, cumLens, d } = polylineMetrics(rt.points);
                const { pos: head, angleDeg } = samplePolyline(rt.points, cumLens, totalLen, p);
                const w = (rt.width ?? 5.5) * invScale;
                const glowCol = rt.glowColor ?? rt.color;
                const coreCol = rt.coreColor ?? '#FAF7F2';

                return (
                  <g key={rt.id} opacity={op}>
                    <path
                      d={d}
                      fill="none"
                      stroke={glowCol}
                      strokeWidth={w * 3.0}
                      strokeOpacity={0.34}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeDasharray={totalLen}
                      strokeDashoffset={totalLen * (1 - p)}
                      filter="url(#mjGlowSoft)"
                    />
                    <path
                      d={d}
                      fill="none"
                      stroke={rt.color}
                      strokeWidth={w}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeDasharray={rt.dashed ? `${10 * invScale} ${7 * invScale}` : `${totalLen}`}
                      strokeDashoffset={rt.dashed ? 0 : totalLen * (1 - p)}
                      filter="url(#mjGlowSharp)"
                    />
                    {!rt.dashed && (
                      <path
                        d={d}
                        fill="none"
                        stroke={coreCol}
                        strokeOpacity={0.78}
                        strokeWidth={w * 0.38}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeDasharray={totalLen}
                        strokeDashoffset={totalLen * (1 - p)}
                      />
                    )}
                    {rt.headType === 'plane' && (
                      <g transform={`translate(${head[0]}, ${head[1]}) rotate(${angleDeg}) scale(${invScale * 1.15})`}>
                        <circle r={16} fill="#F08A4B" fillOpacity={0.28} />
                        <path
                          d="M 14,0 L 3,-3 L -5,-14 L -9,-14 L -4,-3 L -12,-2 L -16,-6 L -19,-6 L -16,0 L -19,6 L -16,6 L -12,2 L -4,3 L -9,14 L -5,14 L 3,3 Z"
                          fill="#FAF7F2"
                          stroke="#0B151E"
                          strokeWidth={1.1}
                        />
                      </g>
                    )}
                    {rt.headType === 'shuttle' && (
                      <g transform={`translate(${head[0]}, ${head[1]}) rotate(${angleDeg}) scale(${invScale})`}>
                        <circle r={15} fill="#FAF7F2" fillOpacity={0.25} />
                        <rect x={-11} y={-5.5} width={22} height={11} rx={4} fill="#FAF7F2" stroke="#0F172A" strokeWidth={1.4} />
                      </g>
                    )}
                    {(rt.headType === 'spark' || !rt.headType) && (
                      <g transform={`translate(${head[0]}, ${head[1]})`}>
                        <circle r={13 * invScale} fill={glowCol} fillOpacity={0.38} />
                        <circle r={5.5 * invScale} fill="#FAF7F2" />
                      </g>
                    )}
                  </g>
                );
              })}

              {/* 3. Signature Runway Plane Animation */}
              {runwayPlane && runwayPlane.opacity > 0.01 && (
                (() => {
                  const p = Math.max(0, Math.min(1, runwayPlane.progress));
                  const ax = runwayPlane.a[0];
                  const ay = runwayPlane.a[1];
                  const bx = runwayPlane.b[0];
                  const by = runwayPlane.b[1];
                  const px = ax + (bx - ax) * p;
                  const py = ay + (by - ay) * p;
                  const ang = (Math.atan2(by - ay, bx - ax) * 180) / Math.PI;
                  return (
                    <g opacity={runwayPlane.opacity}>
                      <line
                        x1={ax}
                        y1={ay}
                        x2={bx}
                        y2={by}
                        stroke="#FAF7F2"
                        strokeWidth={3.2 * invScale}
                        strokeDasharray={`${9 * invScale} ${6 * invScale}`}
                        strokeOpacity={0.85}
                      />
                      <g transform={`translate(${px}, ${py}) rotate(${ang}) scale(${invScale * 1.15})`}>
                        <circle r={18} fill="#FDBA74" fillOpacity={0.25} />
                        <path
                          d="M 14,0 L 3,-3 L -5,-14 L -9,-14 L -4,-3 L -12,-2 L -16,-6 L -19,-6 L -16,0 L -19,6 L -16,6 L -12,2 L -4,3 L -9,14 L -5,14 L 3,3 Z"
                          fill="#FAF7F2"
                          stroke="#0B151E"
                          strokeWidth={1.1}
                        />
                      </g>
                    </g>
                  );
                })()
              )}

              {/* 4. Regional Nodes / Dots */}
              {dots.map((d) => {
                if (sceneFrame < d.appearFrame) return null;
                const age = sceneFrame - d.appearFrame;
                const pop = spring({ frame: age, fps, config: { damping: 14, stiffness: 200 } });
                const col = d.color ?? '#F08A4B';
                const r = (d.size ?? 7) * invScale * pop;
                const pulseCycle = ((age + frame) % 48) / 48;
                return (
                  <g key={d.id} transform={`translate(${d.x}, ${d.y})`}>
                    {d.pulse && (
                      <circle
                        r={r * (1.2 + pulseCycle * 2.2)}
                        fill="none"
                        stroke={col}
                        strokeWidth={1.8 * invScale}
                        strokeOpacity={(1 - pulseCycle) * 0.7}
                      />
                    )}
                    <circle r={r * 1.6} fill={col} fillOpacity={0.28} />
                    <circle r={r} fill={col} />
                    <circle r={r * 0.42} fill="#FAF7F2" />
                  </g>
                );
              })}
            </svg>

            {/* 5. Clean Minimalist Map Labels (Outfit + JetBrains Mono) */}
            {labels.map((lb) => {
              const start = lb.appearFrame ?? 0;
              if (sceneFrame < start) return null;
              if (lb.fadeOutFrame !== undefined && sceneFrame > lb.fadeOutFrame + 10) return null;
              const fadeIn = interpolate(sceneFrame - start, [0, 10], [0, 1], { extrapolateRight: 'clamp' });
              const fadeOut =
                lb.fadeOutFrame !== undefined
                  ? interpolate(sceneFrame, [lb.fadeOutFrame, lb.fadeOutFrame + 10], [1, 0], {
                      extrapolateLeft: 'clamp',
                      extrapolateRight: 'clamp',
                    })
                  : 1;
              const op = fadeIn * fadeOut;
              const variant = lb.variant ?? 'city';

              return (
                <div
                  key={lb.id}
                  style={{
                    position: 'absolute',
                    left: lb.x,
                    top: lb.y,
                    transform: `translate(${lb.align === 'left' ? '0%' : lb.align === 'right' ? '-100%' : '-50%'}, -50%) scale(${invScale})`,
                    transformOrigin: 'center center',
                    pointerEvents: 'none',
                    opacity: op,
                    zIndex: 12,
                    whiteSpace: 'nowrap',
                    textAlign: lb.align ?? 'center',
                  }}
                >
                  {variant === 'terrain' && (
                    <div
                      style={{
                        fontFamily: FONT_MONO,
                        fontSize: 18,
                        fontWeight: 700,
                        letterSpacing: '0.22em',
                        color: 'rgba(250, 247, 242, 0.56)',
                        textTransform: 'uppercase',
                        textShadow: '0 2px 8px rgba(0,0,0,0.7)',
                      }}
                    >
                      {lb.text}
                    </div>
                  )}

                  {variant === 'border-note' && (
                    <div>
                      <div
                        style={{
                          fontFamily: FONT_DISPLAY,
                          fontSize: 21,
                          fontWeight: 800,
                          letterSpacing: '0.14em',
                          color: 'rgba(250, 247, 242, 0.80)',
                          textTransform: 'uppercase',
                          textShadow: '0 2px 10px rgba(0,0,0,0.85)',
                        }}
                      >
                        {lb.text}
                      </div>
                      {lb.subtext && (
                        <div
                          style={{
                            fontFamily: FONT_MONO,
                            fontSize: 15,
                            color: 'rgba(250, 247, 242, 0.64)',
                            marginTop: 2,
                            textShadow: '0 2px 8px rgba(0,0,0,0.85)',
                          }}
                        >
                          {lb.subtext}
                        </div>
                      )}
                    </div>
                  )}

                  {variant === 'city' && (
                    <div
                      style={{
                        fontFamily: FONT_DISPLAY,
                        fontSize: 22,
                        fontWeight: 800,
                        letterSpacing: '0.12em',
                        color: '#FAF7F2',
                        textTransform: 'uppercase',
                        textShadow: '0 2px 12px rgba(0,0,0,0.95), 0 0 18px rgba(0,0,0,0.75)',
                      }}
                    >
                      {lb.text}
                    </div>
                  )}

                  {variant === 'landmark' && (
                    <div style={{ display: 'inline-flex', flexDirection: 'column', alignItems: lb.align === 'left' ? 'flex-start' : lb.align === 'right' ? 'flex-end' : 'center' }}>
                      <div style={{ display: 'inline-flex', alignItems: 'center', gap: 7 }}>
                        <span
                          style={{
                            width: 9,
                            height: 9,
                            borderRadius: '50%',
                            backgroundColor: '#FAF7F2',
                            boxShadow: '0 0 10px rgba(250,247,242,0.9)',
                          }}
                        />
                        <span
                          style={{
                            fontFamily: FONT_DISPLAY,
                            fontSize: 19,
                            fontWeight: 800,
                            letterSpacing: '0.10em',
                            color: '#FAF7F2',
                            textTransform: 'uppercase',
                            textShadow: '0 2px 10px rgba(0,0,0,0.95)',
                          }}
                        >
                          {lb.text}
                        </span>
                      </div>
                      {lb.subtext && (
                        <span
                          style={{
                            marginTop: 2,
                            fontFamily: FONT_MONO,
                            fontSize: 13.5,
                            fontWeight: 700,
                            letterSpacing: '0.12em',
                            color: '#FDBA74',
                            textShadow: '0 2px 8px rgba(0,0,0,0.95)',
                          }}
                        >
                          {lb.subtext}
                        </span>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Subtle Editorial Vignette & Top/Bottom Scrims */}
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          background: `linear-gradient(180deg, rgba(11,21,30,${topScrimOpacity}) 0%, rgba(11,21,30,0.22) 28%, rgba(11,21,30,0.0) 52%, rgba(11,21,30,0.28) 76%, rgba(11,21,30,0.82) 100%)`,
        }}
      />
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          background: 'radial-gradient(ellipse at 52% 48%, rgba(0,0,0,0) 45%, rgba(6,13,20,0.48) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
