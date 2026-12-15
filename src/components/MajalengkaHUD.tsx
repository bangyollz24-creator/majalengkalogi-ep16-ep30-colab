import React from 'react';
import { Easing, interpolate, spring, useVideoConfig } from 'remotion';
import { FONT_BODY, FONT_DISPLAY, FONT_MONO } from '../fonts';

export interface SubtitleItem {
  sceneId: string;
  text: string;
  startSec: number;
  endSec: number;
}

export interface StatReadout {
  kind: 'stat';
  eyebrow?: string;
  bigValue: string;
  unit?: string;
  subtext?: string;
  valueColor?: string;
  secondary?: {
    eyebrow?: string;
    bigValue: string;
    unit?: string;
    subtext?: string;
    valueColor?: string;
    appearFrame?: number;
  };
}

export interface StatementReadout {
  kind: 'statement';
  eyebrow?: string;
  headline: string;
  headlineColor?: string;
  subEyebrow?: string;
  subHeadline?: string;
  subColor?: string;
  subAppearFrame?: number;
}

export interface FinaleReadout {
  kind: 'finale';
  eyebrow: string;
  line1: string;
  line2: string;
  line3: string;
  ctaEyebrow: string;
  ctaText: string;
  line2Frame: number;
  line3Frame: number;
  ctaFrame: number;
}

export interface OutroReadout {
  kind: 'outro';
  pill: string;
  brand: string;
  tagline: string;
  question: string;
  sources: string;
}

export type TelemetryContent = StatReadout | StatementReadout | FinaleReadout | OutroReadout;

/* ============================================================================
 * 1. TOP-LEFT BRANDING & ATTRIBUTION HEADER (Clean Majalengkalogi Style)
 * ============================================================================ */
export const TopBrandHeader: React.FC<{
  brand: string;
  attr1: string;
  attr2: string;
  pillText?: string;
  hideChrome?: boolean;
}> = ({ brand, attr1, attr2, pillText, hideChrome = false }) => {
  if (hideChrome) return null;

  return (
    <div
      style={{
        position: 'absolute',
        top: 84,
        left: 56,
        right: 56,
        zIndex: 45,
        pointerEvents: 'none',
      }}
    >
      {/* — MAJALENGKALOGI */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <div style={{ width: 22, height: 3, borderRadius: 2, backgroundColor: '#F08A4B' }} />
        <span
          style={{
            fontFamily: FONT_MONO,
            fontSize: 20,
            fontWeight: 700,
            letterSpacing: '0.20em',
            color: '#FAF7F2',
            textShadow: '0 2px 10px rgba(0,0,0,0.8)',
          }}
        >
          {brand}
        </span>
      </div>

      {/* Tiny 2-line map attribution */}
      <div
        style={{
          marginTop: 7,
          fontFamily: FONT_BODY,
          fontSize: 13.5,
          fontWeight: 500,
          lineHeight: 1.4,
          color: 'rgba(250, 247, 242, 0.70)',
          textShadow: '0 1px 6px rgba(0,0,0,0.85)',
        }}
      >
        <div>{attr1}</div>
        <div>{attr2}</div>
      </div>

      {/* Terracotta-Apricot Pill Badge: DI MAJALENGKA, */}
      {pillText && (
        <div style={{ marginTop: 18 }}>
          <div
            style={{
              display: 'inline-block',
              backgroundColor: '#F08A4B',
              color: '#0B131A',
              fontFamily: FONT_DISPLAY,
              fontSize: 28,
              fontWeight: 800,
              letterSpacing: '0.02em',
              padding: '9px 24px',
              borderRadius: 999,
              boxShadow: '0 8px 24px rgba(0,0,0,0.45)',
            }}
          >
            {pillText}
          </div>
        </div>
      )}
    </div>
  );
};

/* ============================================================================
 * 2. FLOATING TELEMETRY TYPOGRAPHY (NO HEAVY BOX, PURE EDITORIAL DATA)
 * ============================================================================ */
export const TelemetryOverlay: React.FC<{
  content: TelemetryContent;
  sceneFrame: number;
  topOffset?: number;
}> = ({ content, sceneFrame, topOffset = 295 }) => {
  const { fps } = useVideoConfig();

  const enter = spring({
    frame: sceneFrame,
    fps,
    config: { damping: 18, stiffness: 150, mass: 0.75 },
  });
  const op = interpolate(sceneFrame, [0, 9], [0, 1], { extrapolateRight: 'clamp' });
  const slideY = interpolate(enter, [0, 1], [16, 0]);

  if (content.kind === 'outro') {
    const outroIn = spring({ frame: sceneFrame, fps, config: { damping: 18, stiffness: 120 } });
    return (
      <div
        style={{
          position: 'absolute',
          left: 64,
          right: 64,
          top: '36%',
          zIndex: 55,
          opacity: interpolate(sceneFrame, [0, 16], [0, 1], { extrapolateRight: 'clamp' }),
          transform: `translateY(${interpolate(outroIn, [0, 1], [24, 0])}px)`,
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            display: 'inline-block',
            backgroundColor: '#F08A4B',
            color: '#0B131A',
            fontFamily: FONT_DISPLAY,
            fontSize: 28,
            fontWeight: 800,
            padding: '9px 24px',
            borderRadius: 999,
            marginBottom: 24,
            boxShadow: '0 8px 24px rgba(0,0,0,0.45)',
          }}
        >
          {content.pill}
        </div>
        <div
          style={{
            fontFamily: FONT_DISPLAY,
            fontSize: 68,
            fontWeight: 800,
            letterSpacing: '0.06em',
            color: '#FAF7F2',
            lineHeight: 1.0,
            whiteSpace: 'nowrap',
            textShadow: '0 6px 28px rgba(0,0,0,0.85)',
          }}
        >
          {content.brand}
        </div>
        <div
          style={{
            fontFamily: FONT_DISPLAY,
            fontSize: 34,
            fontWeight: 700,
            color: '#FAF7F2',
            marginTop: 18,
            textShadow: '0 2px 14px rgba(0,0,0,0.85)',
          }}
        >
          {content.tagline}
        </div>
        <div
          style={{
            fontFamily: FONT_BODY,
            fontSize: 27,
            fontWeight: 500,
            color: 'rgba(250, 247, 242, 0.86)',
            marginTop: 8,
            lineHeight: 1.32,
            textShadow: '0 2px 12px rgba(0,0,0,0.85)',
          }}
        >
          {content.question}
        </div>
        <div
          style={{
            fontFamily: FONT_BODY,
            fontSize: 16,
            fontWeight: 500,
            color: 'rgba(203, 213, 225, 0.64)',
            marginTop: 28,
            lineHeight: 1.45,
          }}
        >
          {content.sources}
        </div>
      </div>
    );
  }

  if (content.kind === 'finale') {
    const show2 = sceneFrame >= content.line2Frame;
    const show3 = sceneFrame >= content.line3Frame;
    const showCta = sceneFrame >= content.ctaFrame;
    const op2 = show2 ? interpolate(sceneFrame - content.line2Frame, [0, 8], [0, 1], { extrapolateRight: 'clamp' }) : 0;
    const op3 = show3 ? interpolate(sceneFrame - content.line3Frame, [0, 10], [0, 1], { extrapolateRight: 'clamp' }) : 0;
    const opCta = showCta ? interpolate(sceneFrame - content.ctaFrame, [0, 10], [0, 1], { extrapolateRight: 'clamp' }) : 0;

    return (
      <div
        style={{
          position: 'absolute',
          top: topOffset,
          left: 56,
          right: 56,
          zIndex: 44,
          opacity: op,
          transform: `translateY(${slideY}px)`,
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 21,
            fontWeight: 700,
            letterSpacing: '0.14em',
            color: 'rgba(250,247,242,0.70)',
            textTransform: 'uppercase',
            marginBottom: 8,
          }}
        >
          {content.eyebrow}
        </div>
        <div
          style={{
            fontFamily: FONT_DISPLAY,
            fontSize: 48,
            fontWeight: 800,
            color: '#FAF7F2',
            lineHeight: 1.14,
            textShadow: '0 4px 20px rgba(0,0,0,0.85)',
          }}
        >
          {content.line1}
        </div>
        {show2 && (
          <div
            style={{
              marginTop: 26,
              opacity: op2,
              fontFamily: FONT_DISPLAY,
              fontSize: 72,
              fontWeight: 800,
              color: '#FAF7F2',
              lineHeight: 1.06,
              textShadow: '0 4px 24px rgba(0,0,0,0.9)',
            }}
          >
            {content.line2}
          </div>
        )}
        {show3 && (
          <div
            style={{
              marginTop: 8,
              opacity: op3,
              fontFamily: FONT_DISPLAY,
              fontSize: 76,
              fontWeight: 800,
              color: '#F08A4B',
              lineHeight: 1.06,
              textShadow: '0 4px 28px rgba(0,0,0,0.9), 0 0 28px rgba(240,138,75,0.28)',
            }}
          >
            {content.line3}
          </div>
        )}
        {showCta && (
          <div style={{ marginTop: 34, opacity: opCta }}>
            <div
              style={{
                fontFamily: FONT_MONO,
                fontSize: 19,
                fontWeight: 700,
                letterSpacing: '0.16em',
                color: 'rgba(250,247,242,0.68)',
                textTransform: 'uppercase',
                marginBottom: 6,
              }}
            >
              {content.ctaEyebrow}
            </div>
            <div
              style={{
                fontFamily: FONT_DISPLAY,
                fontSize: 38,
                fontWeight: 800,
                color: '#FAF7F2',
                textShadow: '0 3px 16px rgba(0,0,0,0.85)',
              }}
            >
              {content.ctaText}
            </div>
          </div>
        )}
      </div>
    );
  }

  if (content.kind === 'statement') {
    const subStart = content.subAppearFrame ?? 42;
    const showSub = Boolean(content.subHeadline) && sceneFrame >= subStart;
    const subOp = showSub ? interpolate(sceneFrame - subStart, [0, 10], [0, 1], { extrapolateRight: 'clamp' }) : 0;

    return (
      <div
        style={{
          position: 'absolute',
          top: topOffset,
          left: 56,
          right: 56,
          zIndex: 44,
          opacity: op,
          transform: `translateY(${slideY}px)`,
          pointerEvents: 'none',
        }}
      >
        {content.eyebrow && (
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 21,
              fontWeight: 700,
              letterSpacing: '0.14em',
              color: 'rgba(250,247,242,0.70)',
              textTransform: 'uppercase',
              marginBottom: 8,
              textShadow: '0 2px 10px rgba(0,0,0,0.8)',
            }}
          >
            {content.eyebrow}
          </div>
        )}
        <div
          style={{
            fontFamily: FONT_DISPLAY,
            fontSize: 58,
            fontWeight: 800,
            color: content.headlineColor ?? '#FAF7F2',
            lineHeight: 1.12,
            textShadow: '0 4px 22px rgba(0,0,0,0.9)',
          }}
        >
          {content.headline}
        </div>

        {showSub && (
          <div style={{ marginTop: 26, opacity: subOp }}>
            {content.subEyebrow && (
              <div
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 21,
                  fontWeight: 700,
                  letterSpacing: '0.14em',
                  color: 'rgba(250,247,242,0.70)',
                  textTransform: 'uppercase',
                  marginBottom: 6,
                }}
              >
                {content.subEyebrow}
              </div>
            )}
            <div
              style={{
                fontFamily: FONT_DISPLAY,
                fontSize: 54,
                fontWeight: 800,
                color: content.subColor ?? '#F08A4B',
                lineHeight: 1.12,
                textShadow: '0 4px 22px rgba(0,0,0,0.9)',
              }}
            >
              {content.subHeadline}
            </div>
          </div>
        )}
      </div>
    );
  }

  // Stat mode
  const secStart = content.secondary?.appearFrame ?? 45;
  const showSec = Boolean(content.secondary) && sceneFrame >= secStart;
  const secOp = showSec ? interpolate(sceneFrame - secStart, [0, 10], [0, 1], { extrapolateRight: 'clamp' }) : 0;

  return (
    <div
      style={{
        position: 'absolute',
        top: topOffset,
        left: 56,
        right: 56,
        zIndex: 44,
        opacity: op,
        transform: `translateY(${slideY}px)`,
        pointerEvents: 'none',
      }}
    >
      {content.eyebrow && (
        <div
          style={{
            fontFamily: FONT_MONO,
            fontSize: 20,
            fontWeight: 700,
            letterSpacing: '0.14em',
            color: 'rgba(250,247,242,0.72)',
            textTransform: 'uppercase',
            marginBottom: 6,
            textShadow: '0 2px 10px rgba(0,0,0,0.85)',
          }}
        >
          {content.eyebrow}
        </div>
      )}
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 16, flexWrap: 'wrap' }}>
        <span
          style={{
            fontFamily: FONT_DISPLAY,
            fontSize: 94,
            fontWeight: 800,
            color: content.valueColor ?? '#FAF7F2',
            lineHeight: 0.96,
            letterSpacing: '-0.02em',
            textShadow: '0 4px 24px rgba(0,0,0,0.9)',
          }}
        >
          {content.bigValue}
        </span>
        {content.unit && (
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 30,
              fontWeight: 700,
              color: 'rgba(250,247,242,0.72)',
              letterSpacing: '0.08em',
              textTransform: 'uppercase',
              textShadow: '0 2px 12px rgba(0,0,0,0.85)',
            }}
          >
            {content.unit}
          </span>
        )}
      </div>
      {content.subtext && (
        <div
          style={{
            fontFamily: FONT_BODY,
            fontSize: 22,
            fontWeight: 500,
            color: 'rgba(241, 245, 249, 0.78)',
            marginTop: 8,
            textShadow: '0 2px 12px rgba(0,0,0,0.9)',
          }}
        >
          {content.subtext}
        </div>
      )}

      {/* Secondary Comparison Row */}
      {showSec && content.secondary && (
        <div
          style={{
            marginTop: 28,
            paddingTop: 18,
            borderTop: '1px solid rgba(250,247,242,0.18)',
            opacity: secOp,
            maxWidth: 660,
          }}
        >
          {content.secondary.eyebrow && (
            <div
              style={{
                fontFamily: FONT_MONO,
                fontSize: 18,
                fontWeight: 700,
                letterSpacing: '0.12em',
                color: 'rgba(250,247,242,0.62)',
                textTransform: 'uppercase',
                marginBottom: 4,
              }}
            >
              {content.secondary.eyebrow}
            </div>
          )}
          <div style={{ display: 'flex', alignItems: 'baseline', gap: 14 }}>
            <span
              style={{
                fontFamily: FONT_DISPLAY,
                fontSize: 64,
                fontWeight: 800,
                color: content.secondary.valueColor ?? '#7DD3FC',
                lineHeight: 1.0,
                textShadow: '0 3px 18px rgba(0,0,0,0.85)',
              }}
            >
              {content.secondary.bigValue}
            </span>
            {content.secondary.unit && (
              <span
                style={{
                  fontFamily: FONT_MONO,
                  fontSize: 24,
                  fontWeight: 700,
                  color: 'rgba(250,247,242,0.64)',
                  letterSpacing: '0.08em',
                  textTransform: 'uppercase',
                }}
              >
                {content.secondary.unit}
              </span>
            )}
          </div>
          {content.secondary.subtext && (
            <div
              style={{
                fontFamily: FONT_BODY,
                fontSize: 20,
                fontWeight: 500,
                color: 'rgba(226, 232, 240, 0.72)',
                marginTop: 5,
                textShadow: '0 2px 10px rgba(0,0,0,0.85)',
              }}
            >
              {content.secondary.subtext}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

/* ============================================================================
 * 3. BOTTOM-LEFT VERTICAL-BAR SUBTITLE (Clean Outfit Typography)
 * ============================================================================ */
export const MinimalVerticalSubtitle: React.FC<{
  subtitles: SubtitleItem[];
  curSec: number;
}> = ({ subtitles, curSec }) => {
  const active = subtitles.find((s) => curSec >= s.startSec - 0.04 && curSec <= s.endSec);
  if (!active) return null;

  const elapsed = Math.max(0, curSec - active.startSec);
  const op = interpolate(elapsed, [0, 0.12], [0.2, 1], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  const slideY = interpolate(elapsed, [0, 0.14], [8, 0], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });

  return (
    <div
      style={{
        position: 'absolute',
        left: 56,
        right: 160,
        bottom: 245,
        zIndex: 52,
        opacity: op,
        transform: `translateY(${slideY}px)`,
        display: 'flex',
        alignItems: 'stretch',
        gap: 18,
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          width: 5,
          borderRadius: 2.5,
          background: 'linear-gradient(180deg, #F08A4B 0%, #FAF7F2 100%)',
          boxShadow: '0 0 12px rgba(240, 138, 75, 0.45)',
          flexShrink: 0,
        }}
      />
      <div
        style={{
          fontFamily: FONT_DISPLAY,
          fontSize: 36,
          fontWeight: 700,
          lineHeight: 1.28,
          color: '#FAF7F2',
          textShadow: '0 2px 14px rgba(0,0,0,0.95), 0 0 24px rgba(0,0,0,0.72)',
        }}
      >
        {active.text}
      </div>
    </div>
  );
};
