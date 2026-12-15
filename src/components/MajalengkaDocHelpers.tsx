import React from 'react';
import { Easing, interpolate, spring, useVideoConfig } from 'remotion';
import { FONT_BODY, FONT_MONO } from '../fonts';

export const easeOut = Easing.out(Easing.cubic);
export const easeDive = Easing.bezier(0.22, 0.85, 0.28, 1.0);

export function diveValue(
  sp: number,
  tStart: number,
  tEnd: number,
  from: number,
  to: number,
  creepDelta = 0,
): number {
  if (sp <= tStart) return from;
  if (sp < tEnd) {
    const p = (sp - tStart) / Math.max(1e-4, tEnd - tStart);
    return from + (to - from) * easeDive(p);
  }
  const tail = (sp - tEnd) / Math.max(1e-4, 1 - tEnd);
  return to + creepDelta * easeOut(Math.min(1, Math.max(0, tail)));
}

export const ZoomFocusCue: React.FC<{
  zoomMultiplier: number;
  lockStrength: number;
  targetLabel?: string;
  anchorY?: number;
  accentColor?: string;
}> = ({ zoomMultiplier, lockStrength, targetLabel, anchorY = 0.60, accentColor = '#F08A4B' }) => {
  const s = Math.max(0, Math.min(1, lockStrength));
  const boxW = interpolate(s, [0, 1], [610, 400], { easing: easeOut });
  const boxH = interpolate(s, [0, 1], [530, 350], { easing: easeOut });
  const bracketOp = interpolate(s, [0, 0.25, 0.85, 1], [0, 0.50, 0.42, 0.32]);
  const badgeOp = interpolate(s, [0, 0.18], [0, 1], { extrapolateRight: 'clamp' });
  const cornerLen = 28;
  const strokeW = 2.4;
  return (
    <>
      {badgeOp > 0.02 && (
        <div
          style={{
            position: 'absolute',
            top: 84,
            right: 56,
            zIndex: 46,
            opacity: badgeOp,
            pointerEvents: 'none',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-end',
            gap: 5,
          }}
        >
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 8,
              padding: '5px 12px',
              borderRadius: 999,
              backgroundColor: 'rgba(11, 21, 30, 0.76)',
              border: `1px solid ${accentColor}88`,
              boxShadow: '0 4px 16px rgba(0,0,0,0.45)',
            }}
          >
            <span
              style={{
                width: 7,
                height: 7,
                borderRadius: '50%',
                backgroundColor: accentColor,
                boxShadow: `0 0 8px ${accentColor}`,
              }}
            />
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 15,
                fontWeight: 700,
                letterSpacing: '0.14em',
                color: '#FAF7F2',
              }}
            >
              ZOOM {zoomMultiplier.toFixed(1)}×
            </span>
          </div>
          {targetLabel && (
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 12.5,
                fontWeight: 700,
                letterSpacing: '0.14em',
                color: accentColor,
                textShadow: '0 2px 8px rgba(0,0,0,0.9)',
                textTransform: 'uppercase',
              }}
            >
              {targetLabel}
            </span>
          )}
        </div>
      )}
      {bracketOp > 0.02 && (
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: `${anchorY * 100}%`,
            width: boxW,
            height: boxH,
            transform: 'translate(-50%, -50%)',
            zIndex: 38,
            opacity: bracketOp,
            pointerEvents: 'none',
          }}
        >
          <div style={{ position: 'absolute', top: 0, left: 0, width: cornerLen, height: cornerLen, borderTop: `${strokeW}px solid ${accentColor}`, borderLeft: `${strokeW}px solid ${accentColor}` }} />
          <div style={{ position: 'absolute', top: 0, right: 0, width: cornerLen, height: cornerLen, borderTop: `${strokeW}px solid ${accentColor}`, borderRight: `${strokeW}px solid ${accentColor}` }} />
          <div style={{ position: 'absolute', bottom: 0, left: 0, width: cornerLen, height: cornerLen, borderBottom: `${strokeW}px solid ${accentColor}`, borderLeft: `${strokeW}px solid ${accentColor}` }} />
          <div style={{ position: 'absolute', bottom: 0, right: 0, width: cornerLen, height: cornerLen, borderBottom: `${strokeW}px solid ${accentColor}`, borderRight: `${strokeW}px solid ${accentColor}` }} />
        </div>
      )}
    </>
  );
};

export interface InfoRowItem {
  tag: string;
  label: string;
  pct: number;
  color: string;
}

export const FloatingInfoCardList: React.FC<{
  rows: InfoRowItem[];
  sceneFrame: number;
  sceneDurFrames: number;
  top?: number;
}> = ({ rows, sceneFrame, sceneDurFrames, top = 478 }) => {
  const { fps } = useVideoConfig();
  return (
    <div
      style={{
        position: 'absolute',
        top,
        left: 56,
        width: 750,
        zIndex: 45,
        pointerEvents: 'none',
        display: 'flex',
        flexDirection: 'column',
        gap: 12,
      }}
    >
      {rows.map((r) => {
        const startF = Math.round(sceneDurFrames * r.pct);
        if (sceneFrame < startF) return null;
        const localF = sceneFrame - startF;
        const enter = spring({ frame: localF, fps, config: { damping: 18, stiffness: 170 } });
        const op = interpolate(localF, [0, 8], [0, 1], { extrapolateRight: 'clamp' });
        const tx = interpolate(enter, [0, 1], [-18, 0]);
        return (
          <div
            key={r.tag}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 16,
              padding: '11px 18px',
              borderRadius: 12,
              backgroundColor: 'rgba(11, 21, 30, 0.84)',
              borderLeft: `4px solid ${r.color}`,
              boxShadow: '0 6px 20px rgba(0,0,0,0.45)',
              opacity: op,
              transform: `translateX(${tx}px)`,
            }}
          >
            <span
              style={{
                fontFamily: FONT_MONO,
                fontSize: 16.5,
                fontWeight: 700,
                color: r.color,
                minWidth: 168,
                letterSpacing: '0.06em',
                textTransform: 'uppercase',
              }}
            >
              {r.tag}
            </span>
            <span
              style={{
                fontFamily: FONT_BODY,
                fontSize: 20.5,
                fontWeight: 700,
                color: '#FAF7F2',
                lineHeight: 1.25,
              }}
            >
              {r.label}
            </span>
          </div>
        );
      })}
    </div>
  );
};
