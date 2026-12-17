import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

/**
 * PART 2 — PRECISION RULERS, SLIDERS & SMOOTH PANEL TRANSITIONS
 * References: acoustic_tick_ruler_slider.mp4, control_sliders_kit.jpg, smooth_panel_transitions.mp4
 */

export const AcousticTickRulerSlider: React.FC<{
  min?: number;
  max?: number;
  value: number;
  onChange: (val: number) => void;
}> = ({ min = 1, max = 30, value, onChange }) => {
  const ticks = Array.from({ length: max - min + 1 }, (_, i) => min + i);

  return (
    <div className="relative flex flex-col items-center select-none py-3 px-4 rounded-2xl bg-neutral-900/80 border border-white/10">
      <div className="relative flex flex-col items-center z-10 pointer-events-none">
        <div className="px-3.5 py-1 rounded-full bg-black text-white border border-white/15 shadow-lg overflow-hidden h-7 flex items-center justify-center">
          <AnimatePresence mode="popLayout">
            <motion.span
              key={value}
              initial={{ y: 12, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              exit={{ y: -12, opacity: 0 }}
              transition={{ type: 'spring', stiffness: 500, damping: 32 }}
              className="font-mono text-xs font-semibold tabular-nums"
            >
              {String(value).padStart(2, '0')}
            </motion.span>
          </AnimatePresence>
        </div>
        <div className="w-[2.5px] h-11 bg-white rounded-full -mt-0.5 shadow" />
      </div>

      <div
        className="relative flex items-center justify-center gap-[5px] -mt-8 h-10 cursor-ew-resize"
        onPointerMove={(e) => {
          if (e.buttons !== 1) return;
          const rect = e.currentTarget.getBoundingClientRect();
          const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
          onChange(Math.round(min + ratio * (max - min)));
        }}
        onClick={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
          onChange(Math.round(min + ratio * (max - min)));
        }}
      >
        {ticks.map((tick) => {
          const dist = Math.abs(tick - value);
          const influence = Math.exp(-(dist * dist) / 18);
          const heightPx = Math.round(8 + influence * 14);
          const opacity = 0.22 + influence * 0.78;
          return (
            <motion.div
              key={tick}
              animate={{ height: heightPx, opacity }}
              transition={{ type: 'spring', stiffness: 450, damping: 30 }}
              className="w-[2px] rounded-full bg-white"
            />
          );
        })}
      </div>
    </div>
  );
};

export const NLEControlSlidersKit: React.FC = () => {
  const [val, setVal] = useState(42);
  const [colorPos, setColorPos] = useState(68);
  const [wbPos, setWbPos] = useState(50);
  const [aspect, setAspect] = useState<'1:1' | '16:9' | '9:16'>('9:16');
  const [bgErase, setBgErase] = useState<'hidden' | 'visible'>('visible');
  const [exportFmt, setExportFmt] = useState<'mp4' | 'mov' | 'gif'>('mp4');

  return (
    <div className="grid grid-cols-1 gap-3 text-xs text-neutral-200">
      <div className="p-3 rounded-xl bg-neutral-900/90 border border-white/10">
        <div className="flex justify-between mb-2 text-[11px] text-neutral-400">
          <span>Blend Intensity</span>
          <span className="font-mono text-white">{val}%</span>
        </div>
        <input
          type="range"
          min={0}
          max={100}
          value={val}
          onChange={(e) => setVal(Number(e.target.value))}
          className="w-full accent-white cursor-pointer"
        />
      </div>

      <div className="p-3 rounded-xl bg-neutral-900/90 border border-white/10">
        <div className="flex justify-between mb-2 text-[11px] text-neutral-400">
          <span>LUT Hue Shift</span>
          <span className="font-mono text-white">{colorPos}°</span>
        </div>
        <div className="relative h-7 rounded-full p-1 bg-gradient-to-r from-cyan-400 via-sky-500 to-indigo-500 flex items-center">
          <input
            type="range"
            min={0}
            max={100}
            value={colorPos}
            onChange={(e) => setColorPos(Number(e.target.value))}
            className="w-full opacity-0 cursor-pointer z-10"
          />
          <motion.div
            animate={{ left: `calc(${colorPos}% - 12px)` }}
            transition={{ type: 'spring', stiffness: 500, damping: 35 }}
            className="pointer-events-none absolute w-5 h-5 rounded-full border-2 border-white bg-black/30 backdrop-blur-sm shadow"
          />
        </div>
      </div>

      <div className="p-3 rounded-xl bg-neutral-900/90 border border-white/10">
        <div className="flex justify-between mb-2 text-[11px] text-neutral-400">
          <span>White Balance</span>
          <span className="font-mono text-white">{wbPos > 50 ? `+${wbPos - 50}K` : `${wbPos - 50}K`}</span>
        </div>
        <div className="relative h-7 rounded-full p-1 bg-gradient-to-r from-blue-400 via-slate-200 to-amber-300 flex items-center">
          <input
            type="range"
            min={0}
            max={100}
            value={wbPos}
            onChange={(e) => setWbPos(Number(e.target.value))}
            className="w-full opacity-0 cursor-pointer z-10"
          />
          <motion.div
            animate={{ left: `calc(${wbPos}% - 12px)` }}
            transition={{ type: 'spring', stiffness: 500, damping: 35 }}
            className="pointer-events-none absolute w-5 h-5 rounded-full border-2 border-white bg-neutral-900/40 shadow"
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div className="flex items-center justify-between p-1.5 rounded-xl bg-neutral-900/90 border border-white/10">
          {(['1:1', '16:9', '9:16'] as const).map((r) => (
            <button
              key={r}
              onClick={() => setAspect(r)}
              className={`px-2 py-1 rounded-lg text-[11px] font-mono transition ${
                aspect === r ? 'bg-white text-black font-semibold' : 'text-neutral-400 hover:text-white'
              }`}
            >
              {r}
            </button>
          ))}
        </div>

        <div className="relative flex items-center p-1 rounded-xl bg-neutral-900/90 border border-white/10">
          {(['hidden', 'visible'] as const).map((state) => (
            <button
              key={state}
              onClick={() => setBgErase(state)}
              className={`relative z-10 flex-1 py-1 text-[11px] capitalize transition-colors ${
                bgErase === state ? 'text-white font-medium' : 'text-neutral-400'
              }`}
            >
              {bgErase === state && (
                <motion.div
                  layoutId="bg-erase-pill"
                  transition={{ type: 'spring', stiffness: 450, damping: 30 }}
                  className="absolute inset-0 -z-10 rounded-lg bg-white/15"
                />
              )}
              {state}
            </button>
          ))}
        </div>
      </div>

      <div className="relative flex items-center p-1 rounded-xl bg-neutral-900/90 border border-white/10">
        {(['mp4', 'mov', 'gif'] as const).map((fmt) => (
          <button
            key={fmt}
            onClick={() => setExportFmt(fmt)}
            className={`relative z-10 flex-1 py-1.5 text-[11px] uppercase font-mono transition-colors ${
              exportFmt === fmt ? 'text-white font-semibold' : 'text-neutral-400'
            }`}
          >
            {exportFmt === fmt && (
              <motion.div
                layoutId="export-fmt-pill"
                transition={{ type: 'spring', stiffness: 450, damping: 30 }}
                className="absolute inset-0 -z-10 rounded-lg bg-white/15 border border-white/15"
              />
            )}
            {fmt}
          </button>
        ))}
      </div>
    </div>
  );
};

export const SmoothPanelTransitionWrapper: React.FC<{
  panelKey: string;
  children: React.ReactNode;
}> = ({ panelKey, children }) => {
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={panelKey}
        initial={{ opacity: 0, y: 8, scale: 0.99 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: -8, scale: 0.99 }}
        transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
      >
        {children}
      </motion.div>
    </AnimatePresence>
  );
};
