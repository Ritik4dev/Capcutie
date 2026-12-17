import React, { useState } from 'react';
import { motion } from 'framer-motion';

interface PresetItem {
  id: string;
  title: string;
  subtitle: string;
  thumbnail: string;
}

const PRESETS: PresetItem[] = [
  { id: 'cinematic-teal', title: 'Cinematic Teal', subtitle: 'Dark typography', thumbnail: '/assets/teal.jpg' },
  { id: 'deep-ocean', title: 'DEEP OCEAN', subtitle: 'ACTIVE • AI MATCHED', thumbnail: '/assets/ocean.jpg' },
  { id: 'golden-horizon', title: 'Golden Horizon', subtitle: 'Warm LUT grade', thumbnail: '/assets/horizon.jpg' },
  { id: 'liquid-drift', title: 'Liquid Drift', subtitle: 'Smooth motion ramp', thumbnail: '/assets/drift.jpg' },
];

export const LiquidPresetGrid: React.FC<{ onApply: (id: string) => void }> = ({ onApply }) => {
  const [activeId, setActiveId] = useState<string>('deep-ocean');

  return (
    <div className="relative p-3 rounded-xl bg-gradient-to-br from-[#2B201B] via-[#121722] to-[#0D1117] border border-white/10">
      {/* SVG Gooey Filter Definition for Viscous Edge Blending */}
      <svg className="hidden">
        <defs>
          <filter id="liquid-color-swap">
            <feGaussianBlur in="SourceGraphic" stdDeviation="10" result="blur" />
            <feColorMatrix
              in="blur"
              mode="matrix"
              values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 24 -9"
              result="goo"
            />
            <feComposite in="SourceGraphic" in2="goo" operator="atop" />
          </filter>
        </defs>
      </svg>

      <div className="grid grid-cols-2 gap-3 relative">
        {PRESETS.map((preset) => {
          const isActive = preset.id === activeId;
          return (
            <motion.div
              key={preset.id}
              onClick={() => setActiveId(preset.id)}
              whileTap={{ scale: 0.97 }}
              transition={{ type: 'spring', stiffness: 420, damping: 28, mass: 0.8 }}
              className={`relative cursor-pointer rounded-xl p-2.5 overflow-hidden select-none ${
                isActive
                  ? 'text-white border border-sky-400/80 shadow-[0_0_24px_rgba(56,189,248,0.28)]'
                  : 'bg-[#EEF2F6] text-slate-900 border border-transparent hover:bg-white'
              }`}
            >
              {/* Liquid Color-Inversion Shared Layout Backdrop */}
              {isActive && (
                <motion.div
                  layoutId="liquid-inversion-pool"
                  transition={{ type: 'spring', stiffness: 420, damping: 28, mass: 0.8 }}
                  className="absolute inset-0 -z-0 bg-gradient-to-br from-[#1A3B5C] via-[#0F172A] to-[#3B1E2A]"
                />
              )}

              <div className="relative z-10">
                <img
                  src={preset.thumbnail}
                  alt={preset.title}
                  className="w-full h-20 object-cover rounded-lg mb-2"
                />
                <div className="font-semibold text-sm tracking-tight">
                  {isActive ? `★ ${preset.title}` : preset.title}
                </div>
                <div className={`text-[11px] mb-2.5 ${isActive ? 'text-sky-300' : 'text-slate-500'}`}>
                  {preset.subtitle}
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onApply(preset.id);
                  }}
                  className={`w-full py-1.5 rounded-lg text-xs font-medium transition ${
                    isActive
                      ? 'bg-white/90 text-slate-950 hover:bg-white'
                      : 'bg-white text-slate-900 shadow-sm hover:bg-slate-50'
                  }`}
                >
                  Apply
                </button>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};
