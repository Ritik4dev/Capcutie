import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';

/**
 * PART 1 — CORE SECTION & STATUS TRANSITIONS
 * References: switiching_sections.jpg, thinking_status_capsule.mp4, liquid_color_inversion_swap.mp4
 * Neutral/transparent styling inherits your CSS theme variables without altering layout geometry.
 */

export const SmoothSectionSwitcher: React.FC<{
  sections?: string[];
  activeSection: string;
  onSelect: (sec: string) => void;
}> = ({
  sections = ['Presets', 'Reel Ripper', 'Captions', 'SFX', 'Clip Cutting', 'Refresh Style'],
  activeSection,
  onSelect,
}) => {
  return (
    <div className="relative flex items-center gap-1 p-1 rounded-full bg-black/40 border border-white/10 overflow-x-auto">
      {sections.map((sec) => {
        const isActive = activeSection === sec;
        return (
          <button
            key={sec}
            onClick={() => onSelect(sec)}
            className={`relative z-10 px-3.5 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-colors ${
              isActive ? 'text-white' : 'text-neutral-400 hover:text-neutral-200'
            }`}
          >
            {isActive && (
              <motion.div
                layoutId="nle-active-section-pill"
                transition={{ type: 'spring', stiffness: 420, damping: 32, mass: 0.8 }}
                className="absolute inset-0 -z-10 rounded-full bg-white/12 border border-white/20"
              />
            )}
            <span className="flex items-center gap-1.5">
              {isActive && <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />}
              {sec}
            </span>
          </button>
        );
      })}
    </div>
  );
};

export const PrismaticAIStatusCapsule: React.FC<{ label: string }> = ({ label }) => {
  return (
    <div className="relative inline-flex items-center justify-center px-6 py-2 rounded-full bg-neutral-950 border border-white/15 overflow-hidden">
      <motion.div
        animate={{ x: ['-30%', '30%', '-30%'], scale: [1, 1.12, 1] }}
        transition={{ duration: 3.8, repeat: Infinity, ease: 'easeInOut' }}
        className="pointer-events-none absolute inset-0 opacity-60 blur-xl bg-gradient-to-r from-cyan-400 via-fuchsia-500 to-amber-400"
      />
      <AnimatePresence mode="wait">
        <motion.span
          key={label}
          initial={{ opacity: 0, y: 5, filter: 'blur(3px)' }}
          animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
          exit={{ opacity: 0, y: -5, filter: 'blur(3px)' }}
          transition={{ duration: 0.22 }}
          className="relative z-10 text-xs font-medium tracking-wide text-white"
        >
          {label}
        </motion.span>
      </AnimatePresence>
    </div>
  );
};
