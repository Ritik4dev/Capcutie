import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';

/**
 * PART 3 — 16-STATE ANIMATED MICRO-ICONS & TACTILE CONTROLS
 * Exact replication of `16_state_micro_icons.mp4` (`most imp.mp4`),
 * `frosted_perforated_toggle.jpg`, and `chromatic_prism_ring_button.jpg`
 */

export type AIActivityState =
  | 'Thinking'
  | 'Searching'
  | 'Reading'
  | 'Planning'
  | 'Calculating'
  | 'Listening'
  | 'Uploading'
  | 'Summarizing'
  | 'Coding'
  | 'Checking';

export const AIActivityMicroIcon: React.FC<{ state: AIActivityState; compact?: boolean }> = ({
  state,
  compact = false,
}) => {
  return (
    <div
      className={`inline-flex flex-col items-center justify-center rounded-2xl bg-[#161719] border border-white/10 select-none ${
        compact ? 'w-14 h-14 p-2' : 'w-24 h-24 p-3'
      }`}
    >
      <div className="flex-1 flex items-center justify-center w-full">
        {/* 1. Thinking: Pulsing concentric target ring (most imp.mp4 27.5s) */}
        {state === 'Thinking' && (
          <div className="relative flex items-center justify-center w-8 h-8">
            <motion.div
              animate={{ scale: [0.92, 1.08, 0.92], opacity: [0.7, 1, 0.7] }}
              transition={{ duration: 1.6, repeat: Infinity, ease: 'easeInOut' }}
              className="w-7 h-7 rounded-full border-[2.5px] border-white"
            />
            <motion.div
              animate={{ scale: [0.8, 1.25, 0.8] }}
              transition={{ duration: 1.6, repeat: Infinity, ease: 'easeInOut' }}
              className="absolute w-2.5 h-2.5 rounded-full bg-white"
            />
          </div>
        )}

        {/* 2. Coding / Processing: 3-dot wave bounce (most imp.mp4 0.0s) */}
        {state === 'Coding' && (
          <div className="flex items-center gap-1.5">
            {[0, 1, 2].map((i) => (
              <motion.span
                key={i}
                animate={{ y: [0, -4, 0], opacity: [0.35, 1, 0.35] }}
                transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.16, ease: 'easeInOut' }}
                className="w-2 h-2 rounded-full bg-white"
              />
            ))}
          </div>
        )}

        {/* 3. Searching: 4x4 dot matrix with scanning radar ring (most imp.mp4 1.5s) */}
        {state === 'Searching' && (
          <div className="relative grid grid-cols-4 gap-1.5">
            {Array.from({ length: 16 }).map((_, idx) => (
              <motion.span
                key={idx}
                animate={{ opacity: [0.2, 0.95, 0.2], scale: [0.85, 1.15, 0.85] }}
                transition={{
                  duration: 1.8,
                  repeat: Infinity,
                  delay: (idx % 4) * 0.15 + Math.floor(idx / 4) * 0.1,
                }}
                className="w-1 h-1 rounded-full bg-white"
              />
            ))}
          </div>
        )}

        {/* 4. Listening / Beat-Sync: 5-bar symmetric audio equalizer (most imp.mp4 17.0s) */}
        {state === 'Listening' && (
          <div className="flex items-center gap-1 h-6">
            {[0.45, 0.85, 1.0, 0.75, 0.45].map((peak, i) => (
              <motion.span
                key={i}
                animate={{ height: ['6px', `${Math.round(peak * 22)}px`, '6px'] }}
                transition={{ duration: 0.75, repeat: Infinity, delay: i * 0.11, ease: 'easeInOut' }}
                className="w-[2.5px] rounded-full bg-white"
              />
            ))}
          </div>
        )}

        {/* 5. Uploading / Exporting: Rotating progress arc + center dot (most imp.mp4 22.5s) */}
        {state === 'Uploading' && (
          <div className="relative flex items-center justify-center w-8 h-8">
            <motion.svg
              viewBox="0 0 32 32"
              className="w-8 h-8"
              animate={{ rotate: 360 }}
              transition={{ duration: 1.4, repeat: Infinity, ease: 'linear' }}
            >
              <circle cx="16" cy="16" r="12" stroke="rgba(255,255,255,0.2)" strokeWidth="2.5" fill="none" />
              <circle
                cx="16"
                cy="16"
                r="12"
                stroke="#FFFFFF"
                strokeWidth="2.5"
                strokeDasharray="48 75"
                strokeLinecap="round"
                fill="none"
              />
            </motion.svg>
            <span className="absolute w-2 h-2 rounded-full bg-white" />
          </div>
        )}

        {/* 6. Planning / Steps: 3 checklist rows sequentially checking off (most imp.mp4 4.5s) */}
        {state === 'Planning' && (
          <div className="flex flex-col gap-1.5 w-11">
            {[0, 1, 2].map((row) => (
              <div key={row} className="flex items-center gap-1.5">
                <motion.span
                  animate={{ opacity: [0.3, 1, 1] }}
                  transition={{ duration: 1.8, repeat: Infinity, delay: row * 0.45 }}
                  className="w-2 h-2 rounded-full border border-white flex items-center justify-center"
                >
                  <span className="w-1 h-1 rounded-full bg-white" />
                </motion.span>
                <motion.span
                  animate={{ scaleX: [0.4, 1, 0.7] }}
                  transition={{ duration: 1.8, repeat: Infinity, delay: row * 0.45 }}
                  className="h-[2px] flex-1 origin-left rounded-full bg-white/80"
                />
              </div>
            ))}
          </div>
        )}

        {/* 7. Reading / Parsing Captions: Scanning dot gliding over text lines (most imp.mp4 3.0s) */}
        {state === 'Reading' && (
          <div className="relative flex flex-col gap-1.5 w-11">
            <motion.span
              animate={{ x: [0, 34, 0] }}
              transition={{ duration: 1.6, repeat: Infinity, ease: 'easeInOut' }}
              className="w-1.5 h-1.5 rounded-full bg-white"
            />
            <div className="h-[2px] w-full rounded-full bg-white/70" />
            <div className="h-[2px] w-4/5 rounded-full bg-white/40" />
          </div>
        )}

        {/* 8. Calculating / BPM Counter: Ring with rolling integer (most imp.mp4 8.0s) */}
        {state === 'Calculating' && (
          <div className="w-8 h-8 rounded-full border-[2px] border-white flex items-center justify-center font-mono text-[10px] font-bold text-white">
            128
          </div>
        )}

        {/* 9. Summarizing / Compressing Cuts: Lines collapsing into single bar (most imp.mp4 24.5s) */}
        {state === 'Summarizing' && (
          <div className="flex flex-col items-center gap-1 w-11">
            <motion.div
              animate={{ opacity: [0.7, 0], y: [0, 4] }}
              transition={{ duration: 1.6, repeat: Infinity }}
              className="h-[2px] w-9 rounded-full bg-white/50"
            />
            <div className="h-[2.5px] w-11 rounded-full bg-white" />
            <motion.div
              animate={{ opacity: [0.7, 0], y: [0, -4] }}
              transition={{ duration: 1.6, repeat: Infinity }}
              className="h-[2px] w-8 rounded-full bg-white/50"
            />
          </div>
        )}

        {/* 10. Checking / Complete: Circle arc drawing into checkmark (most imp.mp4 29.0s) */}
        {state === 'Checking' && (
          <div className="w-8 h-8 rounded-full border-[2.5px] border-white flex items-center justify-center">
            <motion.svg viewBox="0 0 20 20" className="w-4 h-4">
              <motion.path
                d="M4 10.5 L8 14.5 L16 6"
                fill="none"
                stroke="#FFFFFF"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 0.5, ease: 'easeOut' }}
              />
            </motion.svg>
          </div>
        )}
      </div>

      {!compact && <span className="text-[10px] font-medium text-neutral-400 mt-1">{state}</span>}
    </div>
  );
};

/**
 * Tactile Frosted Perforated Toggle Switch (`frosted_perforated_toggle.jpg`)
 * Neutral/theme-adaptive glass cap with 3x5 micro-dimpled grip dots and spring displacement.
 */
export const FrostedPerforatedToggle: React.FC<{
  checked: boolean;
  onChange: (val: boolean) => void;
}> = ({ checked, onChange }) => {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className="relative inline-flex items-center w-[84px] h-[34px] rounded-full p-1 bg-neutral-900 border border-white/15 overflow-hidden cursor-pointer select-none"
    >
      {/* Internal Active Glow (inherits --accent-primary or warm/emerald glow) */}
      <motion.div
        animate={{ opacity: checked ? 1 : 0 }}
        transition={{ duration: 0.25 }}
        className="absolute inset-0 bg-gradient-to-r from-emerald-500/40 via-amber-500/50 to-transparent"
      />
      <span
        className={`relative z-10 text-[10px] font-bold tracking-wider pl-2 transition-opacity ${
          checked ? 'opacity-100 text-white' : 'opacity-0'
        }`}
      >
        ON
      </span>

      {/* Frosted Glass Thumb Cap with 3x5 Micro-Dimpled Grip Array */}
      <motion.div
        animate={{ x: checked ? 34 : 0 }}
        transition={{ type: 'spring', stiffness: 450, damping: 28, mass: 0.85 }}
        className="absolute left-1 w-[42px] h-[26px] rounded-full bg-white/25 backdrop-blur-md border border-white/40 shadow-md flex items-center justify-center"
      >
        <div className="grid grid-cols-5 gap-[2.5px]">
          {Array.from({ length: 15 }).map((_, idx) => (
            <span key={idx} className="w-[2px] h-[2px] rounded-full bg-white/75 shadow-inner" />
          ))}
        </div>
      </motion.div>
    </button>
  );
};

/**
 * Chromatic Prism Ring Pill Button (`chromatic_prism_ring_button.jpg` + `chromatic_prism_ring_motion.mp4`)
 * Dark smoked-glass pill with a 360-degree rotating chromatic dispersion ring around the icon orb.
 */
export const ChromaticPrismPillButton: React.FC<{
  label: string;
  icon?: React.ReactNode;
  onClick?: () => void;
}> = ({ label, icon, onClick }) => {
  return (
    <motion.button
      type="button"
      onClick={onClick}
      whileHover="hover"
      whileTap={{ scale: 0.97 }}
      className="group relative inline-flex items-center gap-3 pr-5 pl-1.5 py-1.5 rounded-full bg-neutral-950/90 border border-white/15 text-white shadow-lg cursor-pointer select-none"
    >
      {/* Circular Orb with Rotating Chromatic Prism Ring */}
      <div className="relative flex items-center justify-center w-9 h-9 rounded-full">
        <motion.div
          variants={{
            hover: { rotate: 360, scale: 1.06 },
          }}
          transition={{ duration: 2.2, repeat: Infinity, ease: 'linear' }}
          className="absolute inset-0 rounded-full p-[2px] bg-[conic-gradient(from_0deg,#38BDF8,#A855F7,#F59E0B,#10B981,#38BDF8)] blur-[0.5px]"
        />
        <div className="relative z-10 flex items-center justify-center w-full h-full rounded-full bg-neutral-900 border border-white/20">
          {icon ?? <span className="w-2.5 h-2.5 rounded-sm bg-white" />}
        </div>
      </div>

      <span className="text-xs font-medium tracking-wide">{label}</span>
    </motion.button>
  );
};
